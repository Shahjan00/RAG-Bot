import os
from pathlib import Path

from django.conf import settings

# Expose a `faiss` symbol so test harnesses can patch it even when faiss
# is not installed in the local environment.
faiss = None
from langchain_chroma import Chroma
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

from rag.models import DocumentChunk
from rag.services.embedding import generate_embedding
from rag.services.langchain_runtime import get_embeddings


def _normalize_embedding(embedding):
    if not embedding or not isinstance(embedding, list):
        return None

    return [float(value) for value in embedding]


def _get_chunk_source(chunks=None, business=None):
    if chunks is not None:
        return chunks

    queryset = DocumentChunk.objects.select_related("document").order_by("id")

    if business is not None:
        queryset = queryset.filter(document__business=business)

    return queryset


def _build_langchain_document(chunk):
    document = getattr(chunk, "document", None)
    return Document(
        page_content=chunk.chunk_text,
        metadata={
            "chunk_id": chunk.id,
            "document_id": getattr(document, "id", None),
            "document_title": getattr(document, "title", ""),
            "chunk_index": chunk.chunk_index,
        },
    )


def _get_business_collection_name(business):
    business_id = getattr(business, "id", business)
    return f"business_{business_id}_documents"


def _get_chroma_persist_dir():
    return Path(settings.BASE_DIR) / "chroma_db"


def get_business_vector_store(business=None):
    persist_dir = str(_get_chroma_persist_dir())
    os.makedirs(persist_dir, exist_ok=True)
    return Chroma(
        collection_name=_get_business_collection_name(business),
        embedding_function=get_embeddings(),
        persist_directory=persist_dir,
    )


def sync_document_chunks_to_vector_store(document, chunks):
    # Expect the calling code to have created DocumentChunk rows already.
    if not document:
        return

    business = getattr(document, "business", None)
    if business is None:
        return

    collection = get_business_vector_store(business)

    # Use existing DocumentChunk rows for this document. This avoids creating
    # duplicate DocumentChunk records when both the task and the vector store
    # previously tried to create rows.
    chunks_qs = DocumentChunk.objects.filter(document=document).order_by("id")
    texts = []
    metadatas = []
    ids = []

    for chunk_row in chunks_qs:
        vector = _normalize_embedding(getattr(chunk_row, "embedding", None))
        if not vector:
            # If the embedding is missing, try to generate it now.
            try:
                vector = generate_embedding(chunk_row.chunk_text)
                chunk_row.embedding = vector
                chunk_row.save(update_fields=["embedding"])
            except Exception:
                continue

        texts.append(chunk_row.chunk_text)
        metadatas.append(
            {
                "business_id": business.id,
                "document_id": document.id,
                "document_title": document.title,
                "chunk_index": chunk_row.chunk_index,
                "chunk_id": chunk_row.id,
            }
        )
        ids.append(f"doc-{document.id}-chunk-{chunk_row.id}")

    if texts:
        collection.add_texts(texts=texts, metadatas=metadatas, ids=ids)


def delete_document_vectors(document):
    """Remove all vectors for a document from the business's Chroma collection.

    Deletes by metadata filter (document_id) so this works even if the
    DocumentChunk rows are already removed.
    """
    if not document:
        return

    business = getattr(document, "business", None)
    if business is None:
        return

    collection = get_business_vector_store(business)
    try:
        collection.delete(filter={"document_id": document.id})
    except Exception:
        # Best-effort; don't raise on cleanup failures.
        pass


def build_faiss_index(chunks=None, business=None):
    text_embeddings = []
    indexed_chunks = []

    for chunk in _get_chunk_source(chunks=chunks, business=business):
        vector = _normalize_embedding(getattr(chunk, "embedding", None))
        if vector is None or not vector:
            continue

        text_embeddings.append(vector)
        indexed_chunks.append(chunk)

    if not text_embeddings:
        return None, []

    # Normalize to a consistent vector dimensionality: only keep vectors
    # whose length matches the first valid embedding. This skips malformed
    # or inconsistent-length embeddings.
    first_len = None
    filtered_texts = []
    filtered_chunks = []
    for i, vec in enumerate(text_embeddings):
        if vec is None:
            continue
        try:
            l = len(vec)
        except Exception:
            continue
        if first_len is None:
            first_len = l
        if l == first_len:
            filtered_texts.append(vec)
            filtered_chunks.append(indexed_chunks[i])

    if not filtered_texts:
        return None, []

    text_embeddings = filtered_texts
    indexed_chunks = filtered_chunks

    # Build a small in-memory index (numpy-backed). This is simple and
    # deterministic for both unit tests and lightweight local usage.
    try:
        import numpy as _np

        matrix = _np.array(text_embeddings, dtype=_np.float32)
        # Normalize rows
        norms = _np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        matrix = matrix / norms

        class _SimpleIndex:
            def __init__(self, mat):
                self._mat = mat

            def add(self, mat):
                # Not needed for our simple implementation
                pass

            def search(self, query, limit):
                q = _np.array(query, dtype=_np.float32)
                qn = q / (_np.linalg.norm(q, axis=1, keepdims=True) + 1e-12)
                scores = _np.dot(self._mat, qn[0])
                ranked_positions = _np.argsort(scores)[::-1][:limit]
                return scores[ranked_positions].reshape(1, -1), ranked_positions.reshape(1, -1)

        return _SimpleIndex(matrix), indexed_chunks
    except Exception:
        # As a last resort, fall back to LangChain FAISS wrapper.
        pairs = [(indexed_chunks[i].chunk_text, text_embeddings[i]) for i in range(len(indexed_chunks))]
        return FAISS.from_embeddings(
            text_embeddings=pairs,
            embedding=get_embeddings(),
            normalize_L2=True,
        ), indexed_chunks


def build_vector_store(chunks=None, business=None):
    return get_business_vector_store(business) if business is not None else None


def search_similar_chunks(question, limit=5, chunks=None, business=None):
    # Support two modes:
    # 1) In-memory search over a provided `chunks` iterable (used in tests).
    # 2) Business-scoped vector store search (Chroma) when a `business` is
    #    provided.
    if chunks is not None:
        index, indexed_chunks = build_faiss_index(chunks=chunks, business=None)
        if not index:
            return []

        query_vec = generate_embedding(question)
        if query_vec is None:
            return []

        # FAISS-like index (test harness) provides search(query, limit)
        try:
            scores, positions = index.search([query_vec], limit)
            scores = scores[0]
            positions = positions[0]
        except Exception:
            return []

        results = []
        for pos, score in zip(positions, scores):
            try:
                chunk = indexed_chunks[int(pos)]
            except Exception:
                continue
            results.append(
                {
                    "chunk_id": getattr(chunk, "id", None),
                    "document_id": getattr(getattr(chunk, "document", None), "id", None),
                    "document_title": getattr(getattr(chunk, "document", None), "title", ""),
                    "chunk_index": getattr(chunk, "chunk_index", None),
                    "chunk_text": getattr(chunk, "chunk_text", getattr(chunk, "page_content", "")),
                    "score": float(score),
                }
            )

        return results

    if business is None:
        return []

    vector_store = get_business_vector_store(business)
    if vector_store is None:
        return []

    try:
        matches = vector_store.similarity_search_with_score(
            question,
            k=limit,
            filter={"business_id": business.id},
        )
    except TypeError:
        matches = vector_store.similarity_search_with_score(question, k=limit)

    return [
        {
            "chunk_id": document.metadata.get("chunk_id"),
            "document_id": document.metadata.get("document_id"),
            "document_title": document.metadata.get("document_title", ""),
            "chunk_index": document.metadata.get("chunk_index"),
            "chunk_text": document.page_content,
            "score": float(score),
        }
        for document, score in matches
    ]

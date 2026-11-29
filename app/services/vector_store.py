import json

import faiss
import numpy as np

from app.config import settings


def get_index_path(business_id):
    return settings.get_faiss_path() / f"business_{business_id}.faiss"


def get_meta_path(business_id):
    return settings.get_faiss_path() / f"business_{business_id}.json"


def load_store(business_id):
    index_path = get_index_path(business_id)
    meta_path = get_meta_path(business_id)
    if not index_path.exists() or not meta_path.exists():
        return None, []
    index = faiss.read_index(str(index_path))
    metas = json.loads(meta_path.read_text())
    return index, metas


def save_store(business_id, index, metas):
    settings.get_faiss_path().mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(get_index_path(business_id)))
    get_meta_path(business_id).write_text(json.dumps(metas))


def add_chunks(business_id, chunks):
    if not chunks:
        return 0
    index, metas = load_store(business_id)
    dim = len(chunks[0]["embedding"])
    if index is None:
        index = faiss.IndexFlatIP(dim)
    vectors = np.array([c["embedding"] for c in chunks], dtype="float32")
    index.add(vectors)
    for c in chunks:
        metas.append({
            "chunk_text": c["chunk_text"],
            "embedding": c["embedding"],
            "document_id": c["document_id"],
            "document_title": c["document_title"],
            "chunk_index": c["chunk_index"],
        })
    save_store(business_id, index, metas)
    return len(metas)


def search(business_id, query_embedding, top_k=5):
    index, metas = load_store(business_id)
    if index is None or not metas:
        return []
    query = np.array([query_embedding], dtype="float32")
    scores, positions = index.search(query, min(top_k, len(metas)))
    results = []
    for score, pos in zip(scores[0], positions[0]):
        if pos < 0:
            continue
        meta = metas[int(pos)]
        results.append({
            "chunk_text": meta["chunk_text"],
            "document_id": meta["document_id"],
            "document_title": meta["document_title"],
            "chunk_index": meta["chunk_index"],
            "score": float(score),
        })
    return results


def delete_document_vectors(business_id, document_id):
    index, metas = load_store(business_id)
    if index is None:
        return
    kept = [m for m in metas if m["document_id"] != document_id]
    if not kept:
        get_index_path(business_id).unlink(missing_ok=True)
        get_meta_path(business_id).unlink(missing_ok=True)
        return
    dim = len(kept[0]["embedding"])
    new_index = faiss.IndexFlatIP(dim)
    vectors = np.array([m["embedding"] for m in kept], dtype="float32")
    new_index.add(vectors)
    save_store(business_id, new_index, kept)
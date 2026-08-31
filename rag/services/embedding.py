from rag.services.langchain_runtime import get_embeddings


def generate_embedding(text):
    return get_embeddings().embed_query(text)


def generate_document_embeddings(texts):
    if not texts:
        return []

    return get_embeddings().embed_documents(texts)

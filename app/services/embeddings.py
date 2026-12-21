from app.config import settings


_model = None


def get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer

        _model = SentenceTransformer(settings.embedding_model)
    return _model


def embed_text(text):
    model = get_model()
    return model.encode(text, normalize_embeddings=True).tolist()


def embed_texts(texts):
    if not texts:
        return []
    model = get_model()
    return model.encode(texts, normalize_embeddings=True).tolist()
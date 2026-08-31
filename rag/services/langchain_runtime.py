from django.conf import settings


def get_text_splitter(chunk_size=500, chunk_overlap=50):
    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
    except Exception as exc:
        raise ImportError("langchain-text-splitters is required for document chunking") from exc

    return RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )


def get_embeddings():
    try:
        from langchain_huggingface import HuggingFaceEmbeddings
    except Exception as exc:
        raise ImportError(
            "langchain-huggingface is required for free Hugging Face embeddings"
        ) from exc

    model_name = getattr(
        settings,
        "HF_EMBEDDING_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2",
    )
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def get_chat_model(model=None, temperature=0.0, max_output_tokens=1000):
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
    except Exception as exc:
        raise ImportError("langchain-google-genai is required for Gemini chat generation") from exc

    return ChatGoogleGenerativeAI(
        model=model or settings.GEMINI_CHAT_MODEL,
        google_api_key=settings.GEMINI_API_KEY,
        temperature=temperature,
        max_output_tokens=max_output_tokens,
    )

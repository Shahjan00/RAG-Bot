from pathlib import Path

from rag.services.document_processing import read_plain_text_file

# Import heavy langchain_community loaders lazily inside functions to avoid
# requiring them at module import time (useful for tests and lightweight dev).


SUPPORTED_EXTENSIONS = {
    ".txt",
    ".pdf",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
    ".csv",
    ".xls",
    ".xlsx",
}


def is_supported_file(file_name):
    return Path(file_name).suffix.lower() in SUPPORTED_EXTENSIONS


def get_allowed_extensions_text():
    return ", ".join(sorted(SUPPORTED_EXTENSIONS))


def get_loader_for_file(file_path):
    extension = Path(file_path).suffix.lower()

    if extension == ".txt":
        return None

    # import loaders lazily
    try:
        from langchain_community.document_loaders import (
            CSVLoader,
            PyPDFLoader,
            UnstructuredExcelLoader,
            UnstructuredPowerPointLoader,
            UnstructuredWordDocumentLoader,
        )
    except Exception as exc:
        raise ImportError("langchain_community is required for file loading") from exc

    if extension == ".pdf":
        return PyPDFLoader(file_path)

    if extension == ".csv":
        return CSVLoader(file_path)

    if extension in {".doc", ".docx"}:
        return UnstructuredWordDocumentLoader(file_path)

    if extension in {".ppt", ".pptx"}:
        return UnstructuredPowerPointLoader(file_path)

    if extension in {".xls", ".xlsx"}:
        return UnstructuredExcelLoader(file_path)

    raise ValueError(f"Unsupported file type: {extension}")


def extract_text_from_file(file_path):
    extension = Path(file_path).suffix.lower()
    if extension == ".txt":
        return read_plain_text_file(file_path)

    loader = get_loader_for_file(file_path)
    documents = loader.load()
    extracted_chunks = []

    for document in documents:
        page_content = document.page_content.strip()
        if page_content:
            extracted_chunks.append(page_content)

    return "\n\n".join(extracted_chunks)


def chunk_text(text, chunk_size=500, overlap=50):
    """Split `text` into chunks of approximately `chunk_size` characters
    with `overlap` characters overlapping between consecutive chunks.

    Returns a list of string chunks. This is a simple, deterministic
    implementation used by the task processing and unit tests.
    """
    if text is None:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be > 0")

    if overlap < 0:
        raise ValueError("overlap must be >= 0")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    text = text.strip()
    if not text:
        return []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        if end >= text_length:
            break
        start = end - overlap

    return chunks

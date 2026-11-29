from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import settings


def get_splitter(chunk_size=None, overlap=None):
    size = chunk_size or settings.chunk_size
    over = overlap or settings.chunk_overlap
    return RecursiveCharacterTextSplitter(
        chunk_size=size,
        chunk_overlap=over
    )


def split_text(text, chunk_size=None, overlap=None):
    if not text:
        return []
    splitter = get_splitter(chunk_size, overlap)
    return splitter.split_text(text.strip())
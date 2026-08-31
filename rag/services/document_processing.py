from pathlib import Path

from langchain_core.documents import Document

from rag.services.langchain_runtime import get_text_splitter


def build_source_document(title, text, document_id=None):
    return Document(
        page_content=text,
        metadata={
            "document_title": title,
            "document_id": document_id,
        },
    )


def split_document_text(title, text, document_id=None, chunk_size=500, chunk_overlap=50):
    if not text:
        return []

    splitter = get_text_splitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    source_document = build_source_document(title=title, text=text, document_id=document_id)
    split_documents = splitter.split_documents([source_document])

    chunk_documents = []
    for index, chunk_document in enumerate(split_documents):
        chunk_documents.append(
            Document(
                page_content=chunk_document.page_content,
                metadata={
                    **chunk_document.metadata,
                    "chunk_index": index,
                },
            )
        )

    return chunk_documents


def read_plain_text_file(file_path):
    return Path(file_path).read_text(encoding="utf-8", errors="ignore")

import shutil
from uuid import uuid4
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth import get_current_business, get_current_user
from app.config import settings
from app.database import get_db
from app.models import Document, DocumentChunk, User
from app.schemas import DocumentOut
from app.services.chunking import split_text
from app.services.embeddings import embed_texts
from app.services.vector_store import add_chunks, delete_document_vectors


router = APIRouter(prefix="/documents", tags=["documents"])


def extract_text(path, suffix):
    if suffix == ".txt":
        return Path(path).read_text(encoding="utf-8", errors="ignore")
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        parts = []
        for page in reader.pages:
            text = page.extract_text() or ""
            parts.append(text)
        return "\n\n".join(parts)
    if suffix == ".docx":
        from docx import Document as DocxDocument
        doc = DocxDocument(str(path))
        parts = [p.text for p in doc.paragraphs]
        return "\n".join(parts)
    raise HTTPException(status_code=400, detail="Unsupported file type.")


@router.post("/upload", response_model=DocumentOut)
def upload_document(
    uploaded_file: UploadFile = File(...),
    title: str = Form(""),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    business_id = user.business_id
    if not business_id:
        raise HTTPException(status_code=400, detail="No business associated with user.")
    suffix = Path(uploaded_file.filename).suffix.lower()
    if suffix not in [".txt", ".pdf", ".docx"]:
        raise HTTPException(status_code=400, detail="Only txt, pdf, and docx are allowed.")
    folder = settings.get_upload_path() / str(business_id)
    folder.mkdir(parents=True, exist_ok=True)
    file_path = folder / f"{uuid4().hex}{suffix}"
    with open(file_path, "wb") as out:
        shutil.copyfileobj(uploaded_file.file, out)
    doc = Document(
        business_id=business_id,
        title=title or uploaded_file.filename,
        file_path=str(file_path),
        status="processing",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    try:
        text = extract_text(file_path, suffix)
        if not text.strip():
            raise ValueError("No text could be extracted from the document.")
        doc.extracted_text = text
        chunks = split_text(text)
        if not chunks:
            raise ValueError("No chunks were produced from the document.")
        vectors = embed_texts(chunks)
        rows = []
        for index, chunk_text in enumerate(chunks):
            row = DocumentChunk(
                document_id=doc.id,
                chunk_index=index,
                chunk_text=chunk_text,
                embedding=vectors[index],
            )
            db.add(row)
            rows.append(row)
        db.commit()
        for row in rows:
            db.refresh(row)
        faiss_chunks = []
        for row in rows:
            faiss_chunks.append({
                "chunk_text": row.chunk_text,
                "embedding": row.embedding,
                "document_id": doc.id,
                "document_title": doc.title,
                "chunk_index": row.chunk_index,
            })
        add_chunks(business_id, faiss_chunks)
        doc.status = "completed"
        db.commit()
        db.refresh(doc)
    except Exception as e:
        doc.status = "failed"
        doc.error = str(e)
        db.commit()
        db.refresh(doc)
    return doc


@router.get("/", response_model=list[DocumentOut])
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    docs = db.query(Document).filter(Document.business_id == user.business_id).order_by(Document.uploaded_at.desc()).all()
    return docs


@router.delete("/{document_id}")
def delete_document(document_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    doc = db.query(Document).filter(Document.id == document_id, Document.business_id == user.business_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    delete_document_vectors(user.business_id, doc.id)
    db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
    try:
        Path(doc.file_path).unlink(missing_ok=True)
    except Exception:
        pass
    db.delete(doc)
    db.commit()
    return {"detail": "Document deleted."}
import pytest
from fastapi import HTTPException

from app.database import Base, SessionLocal, create_tables
from app.models import Document
from app.routers.documents import extract_text


def test_extract_txt(tmp_path):
    path = tmp_path / "test.txt"
    path.write_text("Hello RAGBot. This is a test document.")
    text = extract_text(str(path), ".txt")
    assert "Hello RAGBot" in text


def test_extract_unsupported(tmp_path):
    path = tmp_path / "test.exe"
    path.write_text("not a document")
    with pytest.raises(HTTPException) as error:
        extract_text(str(path), ".exe")
    assert error.value.status_code == 400


def test_document_status_flow():
    create_tables()
    db = SessionLocal()
    doc = Document(business_id=1, title="test.txt", file_path="/tmp/test.txt", status="pending")
    db.add(doc)
    db.commit()
    db.refresh(doc)
    assert doc.status == "pending"
    doc.status = "completed"
    db.commit()
    db.refresh(doc)
    assert doc.status == "completed"
    db.delete(doc)
    db.commit()
    db.close()
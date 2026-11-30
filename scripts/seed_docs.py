import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.database import SessionLocal, create_tables
from app.models import Business, Document, DocumentChunk
from app.services.chunking import split_text
from app.services.embeddings import embed_texts
from app.services.vector_store import add_chunks


def main():
    create_tables()
    db = SessionLocal()
    business = db.query(Business).filter(Business.id == 1).first()
    if not business:
        business = Business(id=1, name="Test Business")
        db.add(business)
        db.commit()
        db.refresh(business)
    folder = Path(__file__).parent.parent / "seed_docs"
    for path in sorted(folder.glob("*.txt")):
        text = path.read_text()
        chunks = split_text(text)
        vectors = embed_texts(chunks)
        doc = Document(business_id=business.id, title=path.name, file_path=str(path), extracted_text=text, status="completed")
        db.add(doc)
        db.commit()
        db.refresh(doc)
        rows = []
        for index, chunk_text in enumerate(chunks):
            row = DocumentChunk(document_id=doc.id, chunk_index=index, chunk_text=chunk_text, embedding=vectors[index])
            db.add(row)
            rows.append(row)
        db.commit()
        faiss_chunks = []
        for row in rows:
            faiss_chunks.append({
                "chunk_text": row.chunk_text,
                "embedding": row.embedding,
                "document_id": doc.id,
                "document_title": doc.title,
                "chunk_index": row.chunk_index,
            })
        total = add_chunks(business.id, faiss_chunks)
        print(path.name + ": " + str(len(chunks)) + " chunks, total in FAISS: " + str(total))
    db.close()


if __name__ == "__main__":
    main()
import logging
from celery import shared_task
from django.conf import settings

from .models import Document, DocumentChunk
from .services.document_processing import split_document_text
from .services.embedding import generate_embedding
from .services.rag_pipeline import extract_text_from_file
from .services.vector_store import sync_document_chunks_to_vector_store

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3)
def process_document_upload(self, document_id):
    logger.info(f"Starting document processing for document_id: {document_id}")
    
    try:
        document = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        logger.error(f"Document with id {document_id} does not exist")
        return

    document.processing_status = Document.STATUS_PROCESSING
    document.processing_error = ""
    document.save(update_fields=["processing_status", "processing_error"])
    logger.info(f"Document {document_id} status set to PROCESSING")

    try:
        logger.info(f"Extracting text from file: {document.uploaded_file.path}")
        extracted_text = extract_text_from_file(document.uploaded_file.path)
        
        if not extracted_text:
            raise ValueError("No text could be extracted from the document")
        
        document.extracted_text = extracted_text
        document.save(update_fields=["extracted_text"])
        logger.info(f"Text extracted successfully for document {document_id}")

        document.chunks.all().delete()
        logger.info(f"Deleted existing chunks for document {document_id}")
        
        split_documents = split_document_text(
            document.title,
            extracted_text,
            document_id=document.id,
            chunk_size=500,
            chunk_overlap=50,
        )
        chunks = [item.page_content for item in split_documents]
        logger.info(f"Created {len(chunks)} chunks for document {document_id}")

        if not chunks:
            raise ValueError("No chunks were produced from the uploaded document")

        chunk_records = []
        for index, chunk in enumerate(chunks):
            try:
                embedding = generate_embedding(chunk)
                chunk_records.append({
                    "document": document,
                    "chunk_index": index,
                    "chunk_text": chunk,
                    "embedding": embedding,
                })
            except Exception as chunk_error:
                logger.error(f"Error embedding chunk {index} for document {document_id}: {chunk_error}")
                raise

        for record in chunk_records:
            DocumentChunk.objects.create(
                document=record["document"],
                chunk_index=record["chunk_index"],
                chunk_text=record["chunk_text"],
                embedding=record["embedding"],
            )

        sync_document_chunks_to_vector_store(document, [item["chunk_text"] for item in chunk_records])

        document.processing_status = Document.STATUS_COMPLETED
        document.save(update_fields=["processing_status"])
        logger.info(f"Document {document_id} processing completed successfully")
        
    except Exception as exc:
        logger.error(f"Error processing document {document_id}: {exc}", exc_info=True)
        document.processing_status = Document.STATUS_FAILED
        document.processing_error = str(exc)
        document.save(update_fields=["processing_status", "processing_error"])

        # Retry on transient errors only in real broker-backed Celery execution.
        # Local/eager execution should fail fast and stay visible for debugging.
        should_retry = (
            not getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False)
            and getattr(self.request, "retries", 0) < self.max_retries
        )
        if should_retry:
            logger.info(f"Retrying document {document_id} processing (attempt {self.request.retries + 1})")
            raise self.retry(exc=exc, countdown=60 * (self.request.retries + 1))

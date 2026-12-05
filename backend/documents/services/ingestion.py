import uuid
import logging

from django.utils import timezone

from documents.models import Document, DocumentChunk
from documents.services.extractor import extract_document
from documents.services.chunker import create_chunks
from documents.services.vector_store import (
    get_vector_backend,
    store_vectors,
    delete_document_vectors
)


logger = logging.getLogger(__name__)


def process_document(document_id):

    document = Document.objects.get(id=document_id)

    document.status = "processing"
    document.error_message = ""
    document.save(
        update_fields=["status", "error_message"]
    )
    vector_storage_attempted = False
    try:

        # Step 1: Extract text from the uploaded document
        extracted_pages = extract_document(
            document.file.path
        )

        # Step 2: Split extracted text into chunks
        chunks = create_chunks(
            extracted_pages,
            chunk_size=1000,
            overlap=150
        )

        if not chunks:
            raise ValueError(
                "Document did not produce any text chunks."
            )

        # Step 3: Create database chunk records
        chunk_objects = [
            DocumentChunk(
                document=document,
                chunk_index=index,
                content=chunk["content"],
                page_number=chunk["page_number"],
                vector_id=str(uuid.uuid4())
            )
            for index, chunk in enumerate(chunks)
        ]

        DocumentChunk.objects.bulk_create(chunk_objects)

        # Step 4: Get the database IDs of the created chunks
        created_chunks = list(
            DocumentChunk.objects.filter(
                document=document
            ).order_by("chunk_index")
        )

        chunk_ids = [
            chunk.id
            for chunk in created_chunks
        ]

        # Step 5: Store embeddings in ChromaDB
        # The user's ID is stored in ChromaDB metadata
                # Step 5: Store embeddings in ChromaDB
                # Step 5: Store embeddings using the active vector backend

        logger.info(
            "Processing document=%s using vector backend=%s",
            document.id,
            get_vector_backend()
        )
        vector_storage_attempted = True

        store_vectors(
            chunks,
            document.id,
            chunk_ids,
            document.title,
            document.owner_id
        )

        # Step 6: Mark document as successfully processed
        document.status = "completed"
        document.chunk_count = len(chunks)
        document.processed_at = timezone.now()
        document.error_message = ""

        document.save(
            update_fields=[
                "status",
                "chunk_count",
                "processed_at",
                "error_message"
            ]
        )

        return {
            "success": True,
            "document_id": str(document.id),
            "chunks_created": len(chunks)
        }

    except Exception:

        logger.exception(
            "Document processing failed: %s",
            document.title
        )

        # Clean incomplete ChromaDB vectors
        if vector_storage_attempted:

            try:

                cleanup_result = delete_document_vectors(
                    document_id=document.id,
                    user_id=document.owner_id
                )

                logger.info(
                    "Vector cleanup result: %s",
                    cleanup_result
                )

            except Exception:

                logger.exception(
                    "Vector cleanup failed for document %s",
                    document.id
                )

        # Remove incomplete PostgreSQL chunks
        try:

            document.chunks.all().delete()

        except Exception:

            logger.exception(
                "Database chunk cleanup failed for document %s",
                document.id
            )

        # Mark document as failed
        document.status = "failed"

        document.chunk_count = 0

        document.processed_at = None

        document.error_message = (
            "Document processing failed. "
            "Please ensure the file is valid "
            "and contains readable text."
        )

        document.save(
            update_fields=[
                "status",
                "chunk_count",
                "processed_at",
                "error_message"
            ]
        )

        raise
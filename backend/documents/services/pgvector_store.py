
import logging
import math

from django.conf import settings
from django.db import connection, transaction

from documents.models import DocumentChunk


logger = logging.getLogger(__name__)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSIONS = 384


# -------------------------------------------------
# 1. Ensure cloud database mode
# -------------------------------------------------

def ensure_cloud_mode():

    if getattr(settings, "DATABASE_MODE", None) != "cloud":

        raise RuntimeError(
            "pgvector operations require cloud database mode."
        )


# -------------------------------------------------
# 2. Validate embedding and convert to vector format
# -------------------------------------------------

def format_embedding(embedding):

    if len(embedding) != EMBEDDING_DIMENSIONS:

        raise ValueError(
            f"Embedding must contain "
            f"{EMBEDDING_DIMENSIONS} dimensions."
        )

    values = [float(value) for value in embedding]

    if not all(math.isfinite(value) for value in values):

        raise ValueError(
            "Embedding contains invalid numeric values."
        )

    if not any(value != 0 for value in values):

        raise ValueError(
            "Zero vectors cannot be used for cosine similarity."
        )

    return "[" + ",".join(str(value) for value in values) + "]"


# -------------------------------------------------
# 3. Store cloud embeddings
# -------------------------------------------------

def store_vectors(
    chunks,
    document_id,
    chunk_ids,
    source_name,
    user_id
):

    ensure_cloud_mode()

    if user_id is None or document_id is None:

        raise ValueError(
            "Document ID and user ID are required."
        )

    if len(chunks) != len(chunk_ids):

        raise ValueError(
            "Chunk and ID counts must match."
        )

    if not chunks:
        return 0

    if len(set(map(str, chunk_ids))) != len(chunk_ids):

        raise ValueError("Duplicate chunk IDs are not allowed.")

    # Verify chunk ownership

    owned_chunks = DocumentChunk.objects.filter(
        id__in=chunk_ids,
        document_id=document_id,
        document__owner_id=user_id
    )

    chunk_map = {
        str(chunk.id): chunk
        for chunk in owned_chunks
    }

    if len(chunk_map) != len(chunk_ids):

        raise ValueError(
            "One or more chunks are invalid "
            "or do not belong to this user."
        )

    texts = []

    for chunk_id, chunk in zip(chunk_ids, chunks):

        stored_chunk = chunk_map[str(chunk_id)]

        if stored_chunk.content != chunk["content"]:

            raise ValueError(
                "Chunk content does not match database content."
            )

        texts.append(stored_chunk.content)

    # Reuse the existing embedding generator

    from documents.services.vector_store import (
        generate_embeddings
    )

    embeddings = generate_embeddings(texts)

    if len(embeddings) != len(chunk_ids):

        raise RuntimeError(
            "Embedding generation returned an invalid count."
        )

    records = [
        (
            str(chunk_id),
            format_embedding(embedding),
            MODEL_NAME
        )
        for chunk_id, embedding in zip(
            chunk_ids,
            embeddings
        )
    ]

    # Store embeddings in PostgreSQL

    with transaction.atomic():

        with connection.cursor() as cursor:

            cursor.executemany(
                """
                INSERT INTO documents_chunkembedding
                    (chunk_id, embedding, model_name)

                VALUES (%s, %s::vector, %s)

                ON CONFLICT (chunk_id)
                DO UPDATE SET
                    embedding = EXCLUDED.embedding,
                    model_name = EXCLUDED.model_name
                """,
                records
            )

    logger.info(
        "Cloud vectors stored: document=%s count=%s",
        document_id,
        len(records)
    )

    return len(records)


# -------------------------------------------------
# 4. Count cloud embeddings for a user
# -------------------------------------------------

def count_vectors(user_id, document_id=None):

    ensure_cloud_mode()

    if user_id is None:

        raise ValueError(
            "Authenticated user ID is required."
        )

    sql = """
        SELECT COUNT(*)

        FROM documents_chunkembedding AS e

        INNER JOIN documents_documentchunk AS c
            ON e.chunk_id = c.id

        INNER JOIN documents_document AS d
            ON c.document_id = d.id

        WHERE d.owner_id = %s
          AND d.status = 'completed'
          AND e.model_name = %s
    """

    params = [user_id, MODEL_NAME]

    if document_id is not None:

        sql += " AND d.id = %s"

        params.append(str(document_id))

    with connection.cursor() as cursor:

        cursor.execute(sql, params)

        return cursor.fetchone()[0]


# -------------------------------------------------
# 5. Delete cloud embeddings for a document
# -------------------------------------------------

def delete_document_vectors(document_id, user_id):

    ensure_cloud_mode()

    if document_id is None or user_id is None:

        raise ValueError(
            "Document ID and user ID are required."
        )

    with transaction.atomic():

        with connection.cursor() as cursor:

            cursor.execute(
                """
                DELETE FROM documents_chunkembedding AS e

                USING documents_documentchunk AS c,
                      documents_document AS d

                WHERE e.chunk_id = c.id
                  AND c.document_id = d.id
                  AND d.id = %s
                  AND d.owner_id = %s
                """,
                [str(document_id), user_id]
            )

            deleted_count = cursor.rowcount

    logger.info(
        "Cloud vector cleanup: document=%s count=%s",
        document_id,
        deleted_count
    )

    return {
        "success": True,
        "vectors_deleted": deleted_count
    }

# -------------------------------------------------
# 6. Search cloud embeddings using cosine distance
# -------------------------------------------------

def search_vectors(
    query_embedding,
    user_id,
    top_k=5,
    document_id=None
):

    ensure_cloud_mode()

    # Validate authenticated user

    if user_id is None:

        raise ValueError(
            "Authenticated user ID is required."
        )

    # Validate candidate count

    if (
        isinstance(top_k, bool)
        or not isinstance(top_k, int)
        or not 1 <= top_k <= 30
    ):

        raise ValueError(
            "top_k must be an integer between 1 and 30."
        )

    # Validate and format the query embedding

    formatted_embedding = format_embedding(
        query_embedding
    )

    # Build similarity search query

    sql = """
        SELECT
            c.id,
            c.document_id,
            c.chunk_index,
            c.page_number,
            d.title,
            d.owner_id,

            e.embedding <=> %s::vector AS distance

        FROM documents_chunkembedding AS e

        INNER JOIN documents_documentchunk AS c
            ON e.chunk_id = c.id

        INNER JOIN documents_document AS d
            ON c.document_id = d.id

        WHERE d.owner_id = %s
          AND d.status = 'completed'
          AND e.model_name = %s
    """

    params = [
        formatted_embedding,
        user_id,
        MODEL_NAME
    ]

    # Optional document-specific retrieval

    if document_id is not None:

        sql += " AND d.id = %s"

        params.append(str(document_id))

    # Rank candidates by cosine distance

    sql += """
        ORDER BY distance ASC, c.id ASC
        LIMIT %s
    """

    params.append(top_k)

    # Execute parameterized query

    with connection.cursor() as cursor:

        cursor.execute(sql, params)

        rows = cursor.fetchall()

    ids = []
    metadatas = []
    distances = []

    # Convert results into the existing
    # ChromaDB-compatible response structure

    for row in rows:

        (
            chunk_id,
            document_id,
            chunk_index,
            page_number,
            source_name,
            owner_id,
            distance
        ) = row

        ids.append(str(chunk_id))

        metadatas.append({

            "chunk_id": str(chunk_id),

            "document_id": str(document_id),

            "chunk_index": chunk_index,

            "page_number": (
                page_number
                if page_number is not None
                else -1
            ),

            "source": source_name,

            "user_id": str(owner_id)

        })

        distances.append(float(distance))

    logger.info(
        "Cloud vector search completed: "
        "candidates=%s",
        len(ids)
    )

    return {

        "ids": [ids],

        "metadatas": [metadatas],

        "distances": [distances]

    }

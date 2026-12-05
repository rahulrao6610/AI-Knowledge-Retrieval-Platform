
import logging
from pathlib import Path

from django.conf import settings

logger = logging.getLogger(__name__)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_embedding_model = None
_chroma_client = None
_collection = None


# -------------------------------------------------
# 1. Identify vector storage backend
# -------------------------------------------------

def get_vector_backend():

    mode = getattr(settings, "DATABASE_MODE", None)

    if mode == "cloud":
        return "pgvector"

    if mode == "local":
        return "chromadb"

    raise RuntimeError("Invalid database mode.")


# -------------------------------------------------
# 2. Load embedding model
# -------------------------------------------------

def get_embedding_model():

    global _embedding_model

    if _embedding_model is None:

        from sentence_transformers import SentenceTransformer

        _embedding_model = SentenceTransformer(MODEL_NAME)

    return _embedding_model


# -------------------------------------------------
# 3. Get local ChromaDB collection
# -------------------------------------------------

def get_collection():

    global _chroma_client, _collection

    if get_vector_backend() != "chromadb":

        raise RuntimeError(
            "ChromaDB collection is unavailable in cloud mode."
        )

    if _collection is None:

        import chromadb

        vector_path = settings.VECTOR_STORE_PATH

        Path(vector_path).mkdir(
            parents=True,
            exist_ok=True
        )

        _chroma_client = chromadb.PersistentClient(
            path=str(vector_path)
        )

        _collection = _chroma_client.get_or_create_collection(
            name="knowledge_chunks_minilm_l6_v2",
            metadata={
                "description": "AI Knowledge Platform document chunks",
                "hnsw:space": "cosine"
            }
        )

    return _collection


# -------------------------------------------------
# 4. Generate embeddings
# -------------------------------------------------

def generate_embeddings(texts):

    if not texts:
        return []

    if get_vector_backend() == "pgvector":
        from documents.services.cloud_embeddings import generate_cloud_embeddings
        return generate_cloud_embeddings(texts)

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return embeddings.tolist()


# -------------------------------------------------
# 5. Store vectors automatically
# -------------------------------------------------

def store_vectors(
    chunks,
    document_id,
    chunk_ids,
    source_name,
    user_id
):

    if user_id is None or document_id is None:

        raise ValueError(
            "Document ID and user ID are required."
        )

    # Cloud vector storage

    if get_vector_backend() == "pgvector":

        from documents.services.pgvector_store import (
            store_vectors as cloud_store_vectors
        )

        return cloud_store_vectors(
            chunks=chunks,
            document_id=document_id,
            chunk_ids=chunk_ids,
            source_name=source_name,
            user_id=user_id
        )

    # Local ChromaDB storage

    if len(chunks) != len(chunk_ids):

        raise ValueError(
            "Chunk and ID counts must match."
        )

    texts = [
        chunk["content"]
        for chunk in chunks
    ]

    if not texts:
        return 0

    embeddings = generate_embeddings(texts)

    collection = get_collection()

    metadata = []

    for index, chunk in enumerate(chunks):

        metadata.append({

            "document_id": str(document_id),

            "user_id": str(user_id),

            "chunk_id": str(chunk_ids[index]),

            "chunk_index": index,

            "source": source_name,

            "page_number": (
                chunk["page_number"]
                if chunk["page_number"] is not None
                else -1
            )

        })

    collection.add(
        ids=[str(item) for item in chunk_ids],
        embeddings=embeddings,
        documents=texts,
        metadatas=metadata
    )

    return len(texts)


# -------------------------------------------------
# 6. Build local metadata filter
# -------------------------------------------------

def build_where_filter(user_id, document_id=None):

    if user_id is None:

        raise ValueError(
            "Authenticated user ID is required."
        )

    if document_id is None:

        return {
            "user_id": str(user_id)
        }

    return {
        "$and": [
            {"user_id": str(user_id)},
            {"document_id": str(document_id)}
        ]
    }


# -------------------------------------------------
# 7. Count vectors automatically
# -------------------------------------------------

def count_vectors(user_id, document_id=None):

    if get_vector_backend() == "pgvector":

        from documents.services.pgvector_store import (
            count_vectors as cloud_count_vectors
        )

        return cloud_count_vectors(
            user_id=user_id,
            document_id=document_id
        )

    collection = get_collection()

    where_filter = build_where_filter(
        user_id,
        document_id
    )

    results = collection.get(
        where=where_filter,
        include=[]
    )

    return len(results["ids"])


# -------------------------------------------------
# 8. Search vectors automatically
# -------------------------------------------------

def search_vectors(
    query_embedding,
    user_id,
    top_k=5,
    document_id=None
):

    if (
        isinstance(top_k, bool)
        or not isinstance(top_k, int)
        or not 1 <= top_k <= 30
    ):

        raise ValueError(
            "top_k must be an integer between 1 and 30."
        )

    if get_vector_backend() == "pgvector":

        from documents.services.pgvector_store import (
            search_vectors as cloud_search_vectors
        )

        return cloud_search_vectors(
            query_embedding=query_embedding,
            user_id=user_id,
            top_k=top_k,
            document_id=document_id
        )

    collection = get_collection()

    where_filter = build_where_filter(
        user_id,
        document_id
    )

    return collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=where_filter,
        include=[
            "metadatas",
            "distances"
        ]
    )


# -------------------------------------------------
# 9. Delete document vectors automatically
# -------------------------------------------------

def delete_document_vectors(document_id, user_id):

    if document_id is None or user_id is None:

        raise ValueError(
            "Document ID and user ID are required."
        )

    document_id = str(document_id).strip()
    user_id = str(user_id).strip()

    if not document_id or not user_id:

        raise ValueError(
            "Document ID and user ID cannot be empty."
        )

    # Cloud cleanup

    if get_vector_backend() == "pgvector":

        from documents.services.pgvector_store import (
            delete_document_vectors as cloud_delete_vectors
        )

        return cloud_delete_vectors(
            document_id=document_id,
            user_id=user_id
        )

    # Local ChromaDB cleanup

    collection = get_collection()

    where_filter = build_where_filter(
        user_id,
        document_id
    )

    existing_vectors = collection.get(
        where=where_filter,
        include=[]
    )

    vector_ids = existing_vectors.get("ids", [])

    if not vector_ids:

        return {
            "success": True,
            "vectors_deleted": 0
        }

    collection.delete(
        ids=vector_ids,
        where=where_filter
    )

    remaining_vectors = collection.get(
        ids=vector_ids,
        where=where_filter,
        include=[]
    )

    remaining_ids = remaining_vectors.get("ids", [])

    deleted_count = len(vector_ids) - len(remaining_ids)

    if remaining_ids:

        raise RuntimeError(
            "Some document vectors could not be deleted."
        )

    logger.info(
        "Vector cleanup completed: document=%s user=%s deleted=%s",
        document_id,
        user_id,
        deleted_count
    )

    return {
        "success": True,
        "vectors_deleted": deleted_count
    }

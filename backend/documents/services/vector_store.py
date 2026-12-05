import logging
from pathlib import Path

import chromadb
from django.conf import settings
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# Lazy loading: model is downloaded and loaded only when needed.
_embedding_model = None
_chroma_client = None
_collection = None


def get_embedding_model():

    global _embedding_model

    if _embedding_model is None:
        _embedding_model = SentenceTransformer(MODEL_NAME)

    return _embedding_model


def get_collection():

    global _chroma_client, _collection

    if _collection is None:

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


def generate_embeddings(texts):

    if not texts:
        return []

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return embeddings.tolist()


def store_vectors(
    chunks,
    document_id,
    chunk_ids,
    source_name,
    user_id
):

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
def delete_document_vectors(document_id, user_id):

    if document_id is None:
        raise ValueError("Document ID is required.")

    if user_id is None:
        raise ValueError("User ID is required.")

    document_id = str(document_id).strip()
    user_id = str(user_id).strip()

    if not document_id or not user_id:
        raise ValueError(
            "Document ID and user ID cannot be empty."
        )

    collection = get_collection()

    where_filter = {
        "$and": [
            {"document_id": document_id},
            {"user_id": user_id}
        ]
    }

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
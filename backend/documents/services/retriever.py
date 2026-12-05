
import logging
import math
from time import perf_counter
from uuid import UUID

from documents.services.vector_store import (
    get_collection,
    generate_embeddings
)

from documents.models import Document, DocumentChunk


logger = logging.getLogger(__name__)


class RetrievalAgent:

    def __init__(
        self,
        default_top_k=5,
        min_similarity=0.25
    ):

        self.default_top_k = default_top_k
        self.min_similarity = min_similarity

    # -------------------------------------------------
    # 1. Query preprocessing
    # -------------------------------------------------

    def normalize_query(self, query):

        return " ".join(
            query.lower().split()
        )

    # -------------------------------------------------
    # 2. Content normalization for deduplication
    # -------------------------------------------------

    def normalize_content(self, content):

        return " ".join(
            content.lower().split()
        )

    # -------------------------------------------------
    # 3. Main retrieval method
    # -------------------------------------------------

    def retrieve(
        self,
        query,
        top_k=None,
        min_similarity=None,
        user_id=None,
        document_id=None
    ):

        start_time = perf_counter()

        # Validate user

        if user_id is None:

            raise ValueError(
                "Authenticated user ID is required."
            )

        # Validate query

        if not isinstance(query, str):

            raise ValueError(
                "Query must be a string."
            )

        query = query.strip()

        if not query:

            raise ValueError(
                "Query cannot be empty."
            )

        normalized_query = self.normalize_query(
            query
        )

        # Validate selected document

        if document_id is not None:

            document_exists = Document.objects.filter(
                id=document_id,
                owner_id=user_id,
                status="completed"
            ).exists()

            if not document_exists:

                raise ValueError(
                    "Selected document was not found "
                    "or is not ready for retrieval."
                )

        # Validate top_k

        if top_k is None:

            top_k = self.default_top_k

        if (
            isinstance(top_k, bool)
            or not isinstance(top_k, int)
            or not 1 <= top_k <= 10
        ):

            raise ValueError(
                "top_k must be an integer between 1 and 10."
            )

        # Validate similarity threshold

        threshold = (
            self.min_similarity
            if min_similarity is None
            else min_similarity
        )

        try:

            threshold = float(threshold)

        except (ValueError, TypeError):

            raise ValueError(
                "Similarity threshold must be numeric."
            )

        if (
            not math.isfinite(threshold)
            or not 0 <= threshold <= 1
        ):

            raise ValueError(
                "Similarity threshold must be between 0 and 1."
            )

        # -------------------------------------------------
        # 4. Initialize retrieval diagnostics
        # -------------------------------------------------

        diagnostics = {

            "normalized_query": normalized_query,

            "similarity_threshold": threshold,

            "requested_top_k": top_k,

            "available_vectors": 0,

            "candidates_requested": 0,

            "candidates_retrieved": 0,

            "filtered_by_similarity": 0,

            "filtered_by_ownership": 0,

            "filtered_invalid_content": 0,

            "duplicates_removed": 0,

            "returned_results": 0,

            "retrieval_time_ms": 0

        }

        # -------------------------------------------------
        # 5. Build ChromaDB metadata filter
        # -------------------------------------------------

        where_filter = {
            "user_id": str(user_id)
        }

        if document_id is not None:

            where_filter = {

                "$and": [

                    {
                        "user_id": str(user_id)
                    },

                    {
                        "document_id": str(document_id)
                    }

                ]

            }

        # -------------------------------------------------
        # 6. Get collection and matching vectors
        # -------------------------------------------------

        collection = get_collection()

        user_vectors = collection.get(
            where=where_filter,
            include=[]
        )

        total_vectors = len(
            user_vectors["ids"]
        )

        diagnostics["available_vectors"] = total_vectors

        if total_vectors == 0:

            diagnostics["retrieval_time_ms"] = round(
                (perf_counter() - start_time) * 1000,
                2
            )

            return {

                "success": True,

                "query": query,

                "total_results": 0,

                "message": (
                    "No vectors found for the selected "
                    "knowledge source."
                ),

                "results": [],

                "diagnostics": diagnostics

            }

        # -------------------------------------------------
        # 7. Generate query embedding
        # -------------------------------------------------

        query_embedding = generate_embeddings(
            [normalized_query]
        )[0]

        # -------------------------------------------------
        # 8. Retrieve additional candidates
        # -------------------------------------------------

        candidate_count = min(
            top_k * 3,
            total_vectors
        )

        diagnostics[
            "candidates_requested"
        ] = candidate_count

        search_results = collection.query(

            query_embeddings=[query_embedding],

            n_results=candidate_count,

            where=where_filter,

            include=[
                "metadatas",
                "distances"
            ]

        )

        ids = search_results["ids"][0]

        metadatas = search_results["metadatas"][0]

        distances = search_results["distances"][0]

        diagnostics[
            "candidates_retrieved"
        ] = len(ids)

        # -------------------------------------------------
        # 9. Filter candidates by similarity
        # -------------------------------------------------

        candidates = []

        for vector_id, metadata, distance in zip(
            ids,
            metadatas,
            distances
        ):

            distance = float(distance)

            if not math.isfinite(distance):

                diagnostics[
                    "filtered_by_similarity"
                ] += 1

                continue

            similarity = max(
                0.0,
                min(
                    1.0,
                    1.0 - distance
                )
            )

            if similarity < threshold:

                diagnostics[
                    "filtered_by_similarity"
                ] += 1

                continue

            metadata = metadata or {}

            chunk_id = metadata.get("chunk_id")

            try:

                chunk_id = str(
                    UUID(str(chunk_id))
                )

            except (ValueError, TypeError):

                diagnostics[
                    "filtered_by_ownership"
                ] += 1

                continue

            candidates.append({

                "chunk_id": chunk_id,

                "vector_id": vector_id,

                "similarity": similarity

            })

        # -------------------------------------------------
        # 10. Batch PostgreSQL verification
        # -------------------------------------------------

        chunk_ids = [
            candidate["chunk_id"]
            for candidate in candidates
        ]

        chunks = DocumentChunk.objects.select_related(
            "document"
        ).filter(

            id__in=chunk_ids,

            document__owner_id=user_id,

            document__status="completed"

        )

        if document_id is not None:

            chunks = chunks.filter(
                document_id=document_id
            )

        chunk_map = {

            str(chunk.id): chunk

            for chunk in chunks

        }

        # -------------------------------------------------
        # 11. Rank candidates
        # -------------------------------------------------

        candidates.sort(

            key=lambda item: (
                -item["similarity"],
                item["chunk_id"]
            )

        )

        # -------------------------------------------------
        # 12. Remove duplicate content
        # -------------------------------------------------

        retrieved_results = []

        seen_content = set()

        for candidate in candidates:

            chunk = chunk_map.get(
                candidate["chunk_id"]
            )

            if chunk is None:

                diagnostics[
                    "filtered_by_ownership"
                ] += 1

                continue

            content = chunk.content

            if (
                not isinstance(content, str)
                or not content.strip()
            ):

                diagnostics[
                    "filtered_invalid_content"
                ] += 1

                continue

            normalized_content = self.normalize_content(
                content
            )

            if normalized_content in seen_content:

                diagnostics[
                    "duplicates_removed"
                ] += 1

                continue

            seen_content.add(
                normalized_content
            )

            retrieved_results.append({

                "chunk_id": str(chunk.id),

                "document_id": str(
                    chunk.document_id
                ),

                "source": chunk.document.title,

                "content": content,

                "chunk_index": chunk.chunk_index,

                "page_number": chunk.page_number,

                "similarity_score": round(
                    candidate["similarity"],
                    4
                ),

                "vector_id": candidate["vector_id"]

            })

        # -------------------------------------------------
        # 13. Limit final results
        # -------------------------------------------------

        retrieved_results = retrieved_results[:top_k]

        diagnostics["returned_results"] = len(
            retrieved_results
        )

        diagnostics["retrieval_time_ms"] = round(

            (perf_counter() - start_time) * 1000,

            2

        )

        logger.info(
            "Retrieval completed: %s",
            diagnostics
        )

        # -------------------------------------------------
        # 14. Return retrieval response
        # -------------------------------------------------

        return {

            "success": True,

            "query": query,

            "total_results": len(
                retrieved_results
            ),

            "message": (

                "Relevant information retrieved."

                if retrieved_results

                else

                "No sufficiently relevant information found."

            ),

            "results": retrieved_results,

            "diagnostics": diagnostics

        }


# Reusable Retrieval Agent instance

retrieval_agent = RetrievalAgent()

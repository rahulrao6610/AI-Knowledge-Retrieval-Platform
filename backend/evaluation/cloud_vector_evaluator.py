
import uuid
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import User
from django.db import transaction, connection

from documents.models import Document, DocumentChunk

from documents.services.vector_store import (
    get_vector_backend,
    store_vectors,
    count_vectors,
    search_vectors,
    delete_document_vectors
)


def run_evaluation():

    assert settings.DATABASE_MODE == "cloud"
    assert get_vector_backend() == "pgvector"
    assert connection.settings_dict["HOST"].endswith(".neon.tech")

    passed = 0

    def check(condition, description):

        nonlocal passed

        if not condition:
            raise AssertionError(description)

        passed += 1

        print(f"PASS {passed}: {description}")

    # Synthetic 384-dimensional embeddings

    vector_a = [1.0] + [0.0] * 383

    vector_b = [0.0, 1.0] + [0.0] * 382

    suffix = uuid.uuid4().hex[:12]

    with transaction.atomic():

        # Create temporary cloud users

        user_a = User.objects.create_user(
            username=f"cloud_test_a_{suffix}"
        )

        user_b = User.objects.create_user(
            username=f"cloud_test_b_{suffix}"
        )

        # Create temporary document records.
        # No actual files are uploaded.

        document = Document.objects.create(
            title="Cloud Vector Test",
            owner=user_a,
            file="",
            file_type="txt",
            file_size=100,
            status="completed",
            chunk_count=2
        )

        texts = [
            "Machine learning identifies patterns in data.",
            "PostgreSQL is a relational database."
        ]

        chunks = [
            {
                "content": text,
                "page_number": None
            }
            for text in texts
        ]

        chunk_objects = [
            DocumentChunk.objects.create(
                document=document,
                chunk_index=index,
                content=text,
                vector_id=str(uuid.uuid4())
            )
            for index, text in enumerate(texts)
        ]

        chunk_ids = [
            chunk.id for chunk in chunk_objects
        ]

        # Mock only embedding generation.
        # Database operations are real.

        with patch(
            "documents.services.vector_store.generate_embeddings",
            return_value=[vector_a, vector_b]
        ):

            stored = store_vectors(
                chunks=chunks,
                document_id=document.id,
                chunk_ids=chunk_ids,
                source_name=document.title,
                user_id=user_a.id
            )

            check(
                stored == 2,
                "Two cloud embeddings stored"
            )

            # Verify repeated storage does not duplicate rows

            store_vectors(
                chunks=chunks,
                document_id=document.id,
                chunk_ids=chunk_ids,
                source_name=document.title,
                user_id=user_a.id
            )

        check(
            count_vectors(user_a.id) == 2,
            "Cloud vector count and upsert verified"
        )

        check(
            count_vectors(user_b.id) == 0,
            "Cross-user vector count isolation"
        )

        results = search_vectors(
            query_embedding=vector_a,
            user_id=user_a.id,
            top_k=2
        )

        check(
            len(results["ids"][0]) == 2,
            "Two search candidates returned"
        )

        check(
            results["ids"][0][0] == str(chunk_ids[0]),
            "Correct similarity ranking"
        )

        check(
            abs(results["distances"][0][0]) < 0.00001,
            "Identical vector cosine distance is zero"
        )

        check(
            abs(results["distances"][0][1] - 1.0) < 0.00001,
            "Orthogonal vector cosine distance is one"
        )

        filtered = search_vectors(
            query_embedding=vector_a,
            user_id=user_a.id,
            top_k=2,
            document_id=document.id
        )

        check(
            len(filtered["ids"][0]) == 2,
            "Document-specific retrieval successful"
        )

        isolated = search_vectors(
            query_embedding=vector_a,
            user_id=user_b.id,
            top_k=2
        )

        check(
            isolated["ids"] == [[]],
            "Cross-user search isolation"
        )

        unauthorized_delete = delete_document_vectors(
            document_id=document.id,
            user_id=user_b.id
        )

        check(
            unauthorized_delete["vectors_deleted"] == 0,
            "Unauthorized deletion prevented"
        )

        check(
            count_vectors(user_a.id) == 2,
            "Owner vectors remain protected"
        )

        deleted = delete_document_vectors(
            document_id=document.id,
            user_id=user_a.id
        )

        check(
            deleted["vectors_deleted"] == 2,
            "Authorized vector deletion successful"
        )

        check(
            count_vectors(user_a.id) == 0,
            "Vector cleanup verified"
        )

        # Roll back all temporary database records

        transaction.set_rollback(True)

    check(
        not User.objects.filter(
            username__in=[
                f"cloud_test_a_{suffix}",
                f"cloud_test_b_{suffix}"
            ]
        ).exists(),
        "Temporary users rolled back"
    )

    check(
        not Document.objects.filter(
            id=document.id
        ).exists(),
        "Temporary document rolled back"
    )

    print("\n" + "=" * 45)
    print(f"Cloud vector evaluation: {passed}/15 passed")
    print("=" * 45)

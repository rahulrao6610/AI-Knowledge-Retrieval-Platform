
import uuid
from time import perf_counter

from django.conf import settings
from django.contrib.auth.models import User
from django.db import connection, transaction

from documents.models import Document, DocumentChunk

from documents.services.vector_store import (
    get_vector_backend,
    generate_embeddings,
    store_vectors,
    count_vectors
)

from documents.services.retriever import retrieval_agent


def run_evaluation():

    # Safety checks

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

    suffix = uuid.uuid4().hex[:12]

    # Sample knowledge base

    knowledge = [
        (
            "Machine Learning",
            "Machine learning is a branch of artificial "
            "intelligence that enables computers to learn "
            "patterns from data and make predictions "
            "without being explicitly programmed."
        ),
        (
            "Django",
            "Django is a high-level Python web framework "
            "used to develop secure and maintainable "
            "web applications. It provides an ORM, "
            "authentication and URL routing."
        ),
        (
            "PostgreSQL",
            "PostgreSQL is an open-source relational "
            "database management system that supports "
            "SQL queries, transactions, indexing "
            "and data integrity."
        )
    ]

    queries = [
        ("What is machine learning?", "Machine Learning"),
        ("What is the Django web framework?", "Django"),
        ("What is PostgreSQL database?", "PostgreSQL")
    ]

    # Load and verify the real embedding model

    print("\nLoading MiniLM embedding model...")

    start = perf_counter()

    embeddings = generate_embeddings(
        ["Machine learning learns from data."]
    )

    print(
        "Initial embedding time:",
        round(perf_counter() - start, 2),
        "seconds"
    )

    check(
        len(embeddings) == 1
        and len(embeddings[0]) == 384,
        "Real 384-dimensional embedding generated"
    )

    with transaction.atomic():

        # Temporary cloud users

        user_a = User.objects.create_user(
            username=f"retrieval_test_a_{suffix}"
        )

        user_b = User.objects.create_user(
            username=f"retrieval_test_b_{suffix}"
        )

        document_ids = {}

        # Store actual MiniLM embeddings

        for title, content in knowledge:

            document = Document.objects.create(
                title=title,
                owner=user_a,
                file="",
                file_type="txt",
                file_size=len(content.encode("utf-8")),
                status="processing",
                chunk_count=0
            )

            chunk = DocumentChunk.objects.create(
                document=document,
                chunk_index=0,
                content=content,
                vector_id=str(uuid.uuid4())
            )

            stored = store_vectors(
                chunks=[
                    {
                        "content": content,
                        "page_number": None
                    }
                ],
                document_id=document.id,
                chunk_ids=[chunk.id],
                source_name=title,
                user_id=user_a.id
            )

            check(
                stored == 1,
                f"Real embedding stored: {title}"
            )

            document.status = "completed"
            document.chunk_count = 1

            document.save(
                update_fields=["status", "chunk_count"]
            )

            document_ids[title] = document.id

        check(
            count_vectors(user_a.id) == 3,
            "All three cloud embeddings available"
        )

        # Test semantic retrieval

        correct_predictions = 0

        print("\n--- Semantic Retrieval Tests ---")

        for query, expected_source in queries:

            start = perf_counter()

            result = retrieval_agent.retrieve(
                query=query,
                top_k=3,
                user_id=user_a.id
            )

            elapsed = round(
                (perf_counter() - start) * 1000,
                2
            )

            print(f"\nQuery: {query}")
            print(f"Expected source: {expected_source}")
            print(f"Retrieval time: {elapsed} ms")

            for item in result["results"]:

                print(
                    f"Source: {item['source']} | "
                    f"Similarity: {item['similarity_score']}"
                )

            check(
                result["diagnostics"]["vector_backend"]
                == "pgvector",
                "Cloud retrieval backend verified"
            )

            check(
                result["total_results"] > 0,
                "Relevant results returned"
            )

            first_result = result["results"][0]

            check(
                first_result["source"] == expected_source,
                f"Correct Top-1 source: {expected_source}"
            )

            correct_predictions += 1

            check(
                0.25 <= first_result["similarity_score"] <= 1,
                "Similarity threshold respected"
            )

        # Document-specific retrieval

        filtered = retrieval_agent.retrieve(
            query="What is Django?",
            top_k=3,
            user_id=user_a.id,
            document_id=document_ids["Django"]
        )

        check(
            filtered["total_results"] == 1
            and filtered["results"][0]["source"] == "Django",
            "Document-specific retrieval verified"
        )

        # Cross-user isolation

        isolated = retrieval_agent.retrieve(
            query="What is machine learning?",
            top_k=3,
            user_id=user_b.id
        )

        check(
            isolated["total_results"] == 0,
            "Cross-user retrieval isolation verified"
        )

        # Source metadata verification

        required_fields = {
            "chunk_id",
            "document_id",
            "source",
            "content",
            "chunk_index",
            "page_number",
            "similarity_score",
            "vector_id"
        }

        check(
            required_fields.issubset(
                filtered["results"][0].keys()
            ),
            "Source metadata structure verified"
        )

        print("\n--- Retrieval Metrics ---")

        accuracy = (
            correct_predictions / len(queries)
        ) * 100

        print(
            f"Correct Top-1 results: "
            f"{correct_predictions}/{len(queries)}"
        )

        print(f"Top-1 accuracy: {accuracy:.2f}%")

        # Remove temporary records through rollback

        transaction.set_rollback(True)

    check(
        not User.objects.filter(
            username__in=[
                f"retrieval_test_a_{suffix}",
                f"retrieval_test_b_{suffix}"
            ]
        ).exists(),
        "Temporary users rolled back"
    )

    check(
        not Document.objects.filter(
            id__in=document_ids.values()
        ).exists(),
        "Temporary documents rolled back"
    )

    print("\n" + "=" * 50)
    print(f"Cloud retrieval evaluation: {passed}/22 passed")
    print("=" * 50)

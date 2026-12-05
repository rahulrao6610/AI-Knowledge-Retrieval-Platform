
"""
Retrieval Evaluation Engine

AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import math

from statistics import mean, median
from time import perf_counter

from django.contrib.auth.models import User

from documents.models import DocumentChunk

from documents.services.retriever import (
    retrieval_agent
)

from evaluation.retrieval_dataset import (
    EVALUATION_USERNAME,
    BASELINE_TOP_K,
    BASELINE_THRESHOLD,
    CHUNK_TO_LABEL,
    get_evaluation_queries,
    get_knowledge_label
)


class RetrievalEvaluator:

    # ==============================================
    # 1. Initialize evaluator
    # ==============================================

    def __init__(
        self,
        username=EVALUATION_USERNAME
    ):

        self.user = User.objects.get(
            username=username
        )

        self.validate_knowledge_base()


    # ==============================================
    # 2. Validate knowledge base
    # ==============================================

    def validate_knowledge_base(self):

        actual_ids = {

            str(chunk_id)

            for chunk_id in DocumentChunk.objects.filter(
                document__owner=self.user,
                document__status="completed"
            ).values_list("id", flat=True)

        }

        expected_ids = set(CHUNK_TO_LABEL)

        if actual_ids != expected_ids:

            raise ValueError(
                "Knowledge base has changed. "
                "Update the evaluation dataset "
                "before running evaluation."
            )

        return True


    # ==============================================
    # 3. Safe average
    # ==============================================

    @staticmethod
    def safe_average(values):

        values = [
            value
            for value in values
            if value is not None
        ]

        if not values:
            return None

        return round(mean(values), 6)


    # ==============================================
    # 4. Calculate individual query metrics
    # ==============================================

    @staticmethod
    def calculate_metrics(
        expected_labels,
        retrieved_labels,
        top_k
    ):

        if (
            isinstance(top_k, bool)
            or not isinstance(top_k, int)
            or not 1 <= top_k <= 10
        ):

            raise ValueError(
                "top_k must be between 1 and 10."
            )

        expected = set(expected_labels)

        retrieved = list(retrieved_labels)[:top_k]

        retrieved_set = set(retrieved)

        relevant_matches = (
            expected.intersection(retrieved_set)
        )

        true_positives = len(relevant_matches)

        returned_count = len(retrieved)

        # Unanswerable queries are evaluated separately.

        if not expected:

            return {

                "answerable": False,

                "precision_at_k": None,

                "recall_at_k": None,

                "f1_at_k": None,

                "reciprocal_rank": None,

                "hit": None,

                "returned_precision": (
                    0.0 if returned_count else None
                ),

                "correct_rejection": int(
                    returned_count == 0
                ),

                "relevant_retrieved": 0,

                "returned_count": returned_count,

                "missing_labels": [],

                "irrelevant_labels": retrieved

            }

        # Precision@K

        precision = true_positives / top_k

        # Recall@K

        recall = true_positives / len(expected)

        # F1@K

        if precision + recall > 0:

            f1 = (
                2 * precision * recall
                / (precision + recall)
            )

        else:

            f1 = 0.0

        # Reciprocal rank

        reciprocal_rank = 0.0

        for rank, label in enumerate(
            retrieved,
            start=1
        ):

            if label in expected:

                reciprocal_rank = 1 / rank

                break

        # Returned-result precision

        returned_precision = (

            true_positives / returned_count

            if returned_count

            else None

        )

        return {

            "answerable": True,

            "precision_at_k": precision,

            "recall_at_k": recall,

            "f1_at_k": f1,

            "reciprocal_rank": reciprocal_rank,

            "hit": int(true_positives > 0),

            "returned_precision": returned_precision,

            "correct_rejection": None,

            "relevant_retrieved": true_positives,

            "returned_count": returned_count,

            "missing_labels": sorted(
                expected - retrieved_set
            ),

            "irrelevant_labels": [

                label

                for label in retrieved

                if label not in expected

            ]

        }


    # ==============================================
    # 5. Convert chunk IDs to knowledge labels
    # ==============================================

    def map_retrieved_chunks(self, chunks):

        labels = []

        for chunk in chunks:

            chunk_id = chunk.get("chunk_id")

            label = get_knowledge_label(chunk_id)

            if label is None:

                raise ValueError(
                    f"Unknown evaluation chunk: {chunk_id}"
                )

            labels.append(label)

        return labels


    # ==============================================
    # 6. Warm up embedding model
    # ==============================================

    def warm_up(self):

        start_time = perf_counter()

        retrieval_agent.retrieve(
            query="Database and programming",
            top_k=1,
            min_similarity=0.0,
            user_id=self.user.id
        )

        return round(
            (perf_counter() - start_time) * 1000,
            2
        )


    # ==============================================
    # 7. Evaluate a single query
    # ==============================================

    def evaluate_query(
        self,
        query_item,
        top_k=BASELINE_TOP_K,
        threshold=BASELINE_THRESHOLD
    ):

        start_time = perf_counter()

        retrieval_result = retrieval_agent.retrieve(

            query=query_item["query"],

            top_k=top_k,

            min_similarity=threshold,

            user_id=self.user.id

        )

        retrieval_time_ms = round(
            (perf_counter() - start_time) * 1000,
            2
        )

        if not retrieval_result.get("success"):

            raise RuntimeError(
                "Retrieval failed for query "
                + query_item["query_id"]
            )

        chunks = retrieval_result.get(
            "results", []
        )

        retrieved_labels = (
            self.map_retrieved_chunks(chunks)
        )

        metrics = self.calculate_metrics(

            expected_labels=query_item[
                "relevant_labels"
            ],

            retrieved_labels=retrieved_labels,

            top_k=top_k

        )

        similarity_scores = [

            chunk["similarity_score"]

            for chunk in chunks

        ]

        return {

            "query_id": query_item["query_id"],

            "query": query_item["query"],

            "category": query_item["category"],

            "split": query_item["split"],

            "expected_labels": list(
                query_item["relevant_labels"]
            ),

            "retrieved_labels": retrieved_labels,

            "retrieved_chunk_ids": [

                chunk["chunk_id"]

                for chunk in chunks

            ],

            "similarity_scores": similarity_scores,

            "retrieval_time_ms": retrieval_time_ms,

            "retrieval_diagnostics": (
                retrieval_result.get("diagnostics", {})
            ),

            **metrics

        }


    # ==============================================
    # 8. Aggregate evaluation metrics
    # ==============================================

    def summarize_results(self, results):

        answerable = [

            item for item in results

            if item["answerable"]

        ]

        unanswerable = [

            item for item in results

            if not item["answerable"]

        ]

        times = sorted([

            item["retrieval_time_ms"]

            for item in results

        ])

        rejection_rate = self.safe_average([

            item["correct_rejection"]

            for item in unanswerable

        ])

        total_relevant = sum(

            item["relevant_retrieved"]

            for item in results

        )

        total_returned = sum(

            item["returned_count"]

            for item in results

        )

        return {

            "total_queries": len(results),

            "answerable_queries": len(answerable),

            "unanswerable_queries": len(unanswerable),

            "mean_precision_at_k": self.safe_average([

                item["precision_at_k"]

                for item in answerable

            ]),

            "mean_recall_at_k": self.safe_average([

                item["recall_at_k"]

                for item in answerable

            ]),

            "mean_f1_at_k": self.safe_average([

                item["f1_at_k"]

                for item in answerable

            ]),

            "mean_reciprocal_rank": self.safe_average([

                item["reciprocal_rank"]

                for item in answerable

            ]),

            "hit_rate": self.safe_average([

                item["hit"]

                for item in answerable

            ]),

            "mean_returned_precision": (
                self.safe_average([

                    item["returned_precision"]

                    for item in results

                ])
            ),

            "micro_returned_precision": (

                round(
                    total_relevant / total_returned,
                    6
                )

                if total_returned

                else None

            ),

            "correct_rejections": sum(

                item["correct_rejection"]

                for item in unanswerable

            ),

            "rejection_rate": rejection_rate,

            "false_retrieval_rate": (

                round(1 - rejection_rate, 6)

                if rejection_rate is not None

                else None

            ),

            "average_returned_chunks": (
                self.safe_average([

                    item["returned_count"]

                    for item in results

                ])
            ),

            "average_retrieval_ms": (
                self.safe_average(times)
            ),

            "minimum_retrieval_ms": (

                min(times) if times else None

            ),

            "maximum_retrieval_ms": (

                max(times) if times else None

            ),

            "median_retrieval_ms": (

                round(median(times), 2)

                if times else None

            ),

            "p95_retrieval_ms": (

                times[
                    math.ceil(0.95 * len(times)) - 1
                ]

                if times else None

            )

        }


    # ==============================================
    # 9. Run complete evaluation
    # ==============================================

    def evaluate(
        self,
        split="development",
        top_k=BASELINE_TOP_K,
        threshold=BASELINE_THRESHOLD,
        warm_up=True,
        verbose=True
    ):

        if split not in {"development", "test"}:

            raise ValueError(
                "Split must be development or test."
            )

        if (
            isinstance(top_k, bool)
            or not isinstance(top_k, int)
            or not 1 <= top_k <= 10
        ):

            raise ValueError(
                "top_k must be between 1 and 10."
            )

        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, (int, float))
            or not math.isfinite(threshold)
            or not 0 <= threshold <= 1
        ):

            raise ValueError(
                "Threshold must be between 0 and 1."
            )

        self.validate_knowledge_base()

        queries = get_evaluation_queries(split)

        warm_up_ms = None

        if warm_up:

            warm_up_ms = self.warm_up()

        results = []

        start_time = perf_counter()

        for item in queries:

            result = self.evaluate_query(

                query_item=item,

                top_k=top_k,

                threshold=threshold

            )

            results.append(result)

            if verbose:

                print(

                    result["query_id"],

                    "| Expected:",

                    result["expected_labels"],

                    "| Retrieved:",

                    result["retrieved_labels"],

                    "| Time:",

                    result["retrieval_time_ms"],

                    "ms"

                )

        summary = self.summarize_results(
            results
        )

        categories = sorted({

            item["category"]

            for item in results

        })

        category_summary = {

            category: self.summarize_results([

                item

                for item in results

                if item["category"] == category

            ])

            for category in categories

        }

        return {

            "configuration": {

                "username": self.user.username,

                "split": split,

                "top_k": top_k,

                "similarity_threshold": threshold,

                "embedding_model": (
                    "all-MiniLM-L6-v2"
                ),

                "similarity_metric": (
                    "cosine similarity"
                )

            },

            "warm_up_ms": warm_up_ms,

            "evaluation_time_ms": round(

                (perf_counter() - start_time) * 1000,

                2

            ),

            "summary": summary,

            "category_summary": category_summary,

            "query_results": results

        }


"""
Baseline Retrieval Evaluation

AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import json
from pathlib import Path
from datetime import datetime, timezone

from django.conf import settings

from evaluation.retrieval_evaluator import (
    RetrievalEvaluator
)

from evaluation.retrieval_dataset import (
    BASELINE_TOP_K,
    BASELINE_THRESHOLD
)


# ==================================================
# 1. Format percentage values
# ==================================================

def percentage(value):

    if value is None:
        return "N/A"

    return f"{value * 100:.2f}%"


# ==================================================
# 2. Format numeric values
# ==================================================

def format_number(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}"


# ==================================================
# 3. Run baseline evaluation
# ==================================================

def run_baseline():

    print("=" * 65)

    print("BASELINE RETRIEVAL EVALUATION")

    print("=" * 65)

    evaluator = RetrievalEvaluator()

    report = evaluator.evaluate(

        split="development",

        top_k=BASELINE_TOP_K,

        threshold=BASELINE_THRESHOLD,

        warm_up=True,

        verbose=True

    )

    summary = report["summary"]

    configuration = report["configuration"]


    # ==============================================
    # 4. Display configuration
    # ==============================================

    print("\n===== EVALUATION CONFIGURATION =====")

    for key, value in configuration.items():

        print(f"{key}: {value}")


    # ==============================================
    # 5. Display retrieval metrics
    # ==============================================

    print("\n===== BASELINE RETRIEVAL METRICS =====")

    print(
        "Total queries:",
        summary["total_queries"]
    )

    print(
        "Answerable queries:",
        summary["answerable_queries"]
    )

    print(
        "Unanswerable queries:",
        summary["unanswerable_queries"]
    )

    print(
        "Mean Precision@K:",
        percentage(
            summary["mean_precision_at_k"]
        )
    )

    print(
        "Mean Recall@K:",
        percentage(
            summary["mean_recall_at_k"]
        )
    )

    print(
        "Mean F1@K:",
        percentage(
            summary["mean_f1_at_k"]
        )
    )

    print(
        "Mean Reciprocal Rank:",
        format_number(
            summary["mean_reciprocal_rank"]
        )
    )

    print(
        "Hit Rate:",
        percentage(summary["hit_rate"])
    )

    print(
        "Mean Returned Precision:",
        percentage(
            summary["mean_returned_precision"]
        )
    )

    print(
        "Micro Returned Precision:",
        percentage(
            summary["micro_returned_precision"]
        )
    )

    print(
        "Correct Rejections:",
        summary["correct_rejections"]
    )

    print(
        "Rejection Rate:",
        percentage(
            summary["rejection_rate"]
        )
    )

    print(
        "False Retrieval Rate:",
        percentage(
            summary["false_retrieval_rate"]
        )
    )


    # ==============================================
    # 6. Display performance metrics
    # ==============================================

    print("\n===== RETRIEVAL PERFORMANCE =====")

    print(
        "Model Warm-up:",
        report["warm_up_ms"],
        "ms"
    )

    print(
        "Average Retrieval:",
        format_number(
            summary["average_retrieval_ms"]
        ),
        "ms"
    )

    print(
        "Minimum Retrieval:",
        summary["minimum_retrieval_ms"],
        "ms"
    )

    print(
        "Maximum Retrieval:",
        summary["maximum_retrieval_ms"],
        "ms"
    )

    print(
        "Median Retrieval:",
        summary["median_retrieval_ms"],
        "ms"
    )

    print(
        "P95 Retrieval:",
        summary["p95_retrieval_ms"],
        "ms"
    )

    print(
        "Total Evaluation Time:",
        report["evaluation_time_ms"],
        "ms"
    )


    # ==============================================
    # 7. Category-wise evaluation
    # ==============================================

    print("\n===== CATEGORY-WISE PERFORMANCE =====")

    for category, metrics in (
        report["category_summary"].items()
    ):

        print("\nCategory:", category)

        print(
            "Queries:",
            metrics["total_queries"]
        )

        print(
            "Precision@K:",
            percentage(
                metrics["mean_precision_at_k"]
            )
        )

        print(
            "Recall@K:",
            percentage(
                metrics["mean_recall_at_k"]
            )
        )

        print(
            "F1@K:",
            percentage(
                metrics["mean_f1_at_k"]
            )
        )

        print(
            "MRR:",
            format_number(
                metrics["mean_reciprocal_rank"]
            )
        )

        print(
            "Hit Rate:",
            percentage(
                metrics["hit_rate"]
            )
        )

        print(
            "Rejection Rate:",
            percentage(
                metrics["rejection_rate"]
            )
        )


    # ==============================================
    # 8. Analyze retrieval failures
    # ==============================================

    missed_queries = []

    partial_queries = []

    false_retrieval_queries = []

    irrelevant_result_queries = []

    for result in report["query_results"]:

        if result["answerable"]:

            if result["hit"] == 0:

                missed_queries.append(result)

            elif result["recall_at_k"] < 1:

                partial_queries.append(result)

            if result["irrelevant_labels"]:

                irrelevant_result_queries.append(
                    result
                )

        elif result["correct_rejection"] == 0:

            false_retrieval_queries.append(
                result
            )

    failure_analysis = {

        "completely_missed_queries":
            missed_queries,

        "partially_retrieved_queries":
            partial_queries,

        "false_retrieval_queries":
            false_retrieval_queries,

        "queries_with_irrelevant_results":
            irrelevant_result_queries

    }

    report["failure_analysis"] = (
        failure_analysis
    )

    print("\n===== FAILURE ANALYSIS =====")

    for category, queries in (
        failure_analysis.items()
    ):

        print("\nCategory:", category)

        print("Count:", len(queries))

        for item in queries:

            print("-" * 55)

            print("Query ID:", item["query_id"])

            print("Query:", item["query"])

            print(
                "Expected:",
                item["expected_labels"]
            )

            print(
                "Retrieved:",
                item["retrieved_labels"]
            )

            print(
                "Missing:",
                item["missing_labels"]
            )

            print(
                "Irrelevant:",
                item["irrelevant_labels"]
            )

            print(
                "Similarity Scores:",
                item["similarity_scores"]
            )


    # ==============================================
    # 9. Save evaluation report
    # ==============================================

    report["generated_at"] = (
        datetime.now(timezone.utc).isoformat()
    )

    output_directory = (

        Path(settings.BASE_DIR)

        / "evaluation"

        / "reports"

    )

    output_directory.mkdir(

        parents=True,

        exist_ok=True

    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    output_file = (

        output_directory

        / f"baseline_{timestamp}.json"

    )

    with output_file.open(

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            report,

            file,

            indent=4,

            ensure_ascii=False

        )

    print("\n===== REPORT SAVED =====")

    print(output_file)

    print("\nBASELINE EVALUATION COMPLETED")

    return report

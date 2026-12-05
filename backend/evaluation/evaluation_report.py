
"""
Final Held-out Retrieval Evaluation.

AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import json
import csv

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

from evaluation.threshold_optimizer import (
    calculate_optimization_score
)


# ==================================================
# 1. Report directory
# ==================================================

REPORT_DIRECTORY = (
    Path(settings.BASE_DIR)
    / "evaluation"
    / "reports"
)


# ==================================================
# 2. Load optimization report
# ==================================================

def load_optimization_report():

    files = sorted(
        REPORT_DIRECTORY.glob(
            "optimization_*.json"
        ),
        key=lambda path: path.stat().st_mtime,
        reverse=True
    )

    if not files:

        raise FileNotFoundError(
            "Optimization report not found. "
            "Run threshold optimization first."
        )

    report_file = files[0]

    with report_file.open(
        "r",
        encoding="utf-8"
    ) as file:

        report = json.load(file)

    if report.get("evaluation_split") != "development":

        raise ValueError(
            "Optimization must use the development set."
        )

    if report.get("held_out_test_used") is not False:

        raise ValueError(
            "Held-out test isolation cannot be confirmed."
        )

    if report.get("total_configurations") != 45:

        raise ValueError(
            "Optimization report is incomplete."
        )

    return report, report_file


# ==================================================
# 3. Format metrics
# ==================================================

def format_metric(metric, value):

    if value is None:
        return "N/A"

    if metric.endswith("_ms"):
        return f"{value:.2f} ms"

    if metric == "mean_reciprocal_rank":
        return f"{value:.4f}"

    return f"{value * 100:.2f}%"


# ==================================================
# 4. Compare evaluation results
# ==================================================

def compare_results(baseline, optimized):

    metrics = [

        "mean_precision_at_k",

        "mean_recall_at_k",

        "mean_f1_at_k",

        "mean_reciprocal_rank",

        "hit_rate",

        "mean_returned_precision",

        "micro_returned_precision",

        "rejection_rate",

        "false_retrieval_rate",

        "average_retrieval_ms",

        "median_retrieval_ms",

        "p95_retrieval_ms"

    ]

    comparison = {}

    for metric in metrics:

        baseline_value = baseline.get(metric)

        optimized_value = optimized.get(metric)

        difference = (

            round(
                optimized_value - baseline_value,
                6
            )

            if baseline_value is not None
            and optimized_value is not None

            else None

        )

        comparison[metric] = {

            "baseline": baseline_value,

            "optimized": optimized_value,

            "difference": difference

        }

    return comparison


# ==================================================
# 5. Save query-level CSV
# ==================================================

def save_query_results(
    baseline_report,
    optimized_report,
    output_file
):

    fields = [

        "configuration",

        "query_id",

        "query",

        "category",

        "answerable",

        "expected_labels",

        "retrieved_labels",

        "similarity_scores",

        "precision_at_k",

        "recall_at_k",

        "f1_at_k",

        "reciprocal_rank",

        "hit",

        "returned_precision",

        "correct_rejection",

        "retrieval_time_ms"

    ]

    with output_file.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields
        )

        writer.writeheader()

        configurations = [

            ("baseline", baseline_report),

            ("optimized", optimized_report)

        ]

        for name, report in configurations:

            for result in report["query_results"]:

                row = {
                    field: result.get(field)
                    for field in fields
                }

                row["configuration"] = name

                for field in [

                    "expected_labels",

                    "retrieved_labels",

                    "similarity_scores"

                ]:

                    row[field] = json.dumps(
                        row[field]
                    )

                writer.writerow(row)


# ==================================================
# 6. Run final evaluation
# ==================================================

def run_final_evaluation():

    print("=" * 70)

    print("FINAL HELD-OUT RETRIEVAL EVALUATION")

    print("=" * 70)

    optimization, source_file = (
        load_optimization_report()
    )

    best = optimization[
        "best_configuration"
    ]

    optimized_threshold = best["threshold"]

    optimized_top_k = best["top_k"]

    print("\n===== SELECTED CONFIGURATIONS =====")

    print(
        "Baseline threshold:",
        BASELINE_THRESHOLD
    )

    print(
        "Baseline Top K:",
        BASELINE_TOP_K
    )

    print(
        "Optimized threshold:",
        optimized_threshold
    )

    print(
        "Optimized Top K:",
        optimized_top_k
    )

    evaluator = RetrievalEvaluator()

    warm_up_ms = evaluator.warm_up()


    # ==============================================
    # 7. Evaluate baseline configuration
    # ==============================================

    print("\n===== BASELINE TEST EVALUATION =====")

    baseline_report = evaluator.evaluate(

        split="test",

        top_k=BASELINE_TOP_K,

        threshold=BASELINE_THRESHOLD,

        warm_up=False,

        verbose=True

    )


    # ==============================================
    # 8. Evaluate optimized configuration
    # ==============================================

    print("\n===== OPTIMIZED TEST EVALUATION =====")

    optimized_report = evaluator.evaluate(

        split="test",

        top_k=optimized_top_k,

        threshold=optimized_threshold,

        warm_up=False,

        verbose=True

    )

    baseline = baseline_report["summary"]

    optimized = optimized_report["summary"]

    if (
        baseline["total_queries"] != 20
        or optimized["total_queries"] != 20
    ):

        raise ValueError(
            "Expected 20 held-out test queries."
        )


    # ==============================================
    # 9. Compare held-out test metrics
    # ==============================================

    comparison = compare_results(
        baseline,
        optimized
    )

    print("\n===== FINAL TEST METRICS =====")

    print(
        "Test queries:",
        optimized["total_queries"]
    )

    print(
        "Answerable:",
        optimized["answerable_queries"]
    )

    print(
        "Unanswerable:",
        optimized["unanswerable_queries"]
    )

    for metric, values in comparison.items():

        print("\nMetric:", metric)

        print(
            "Baseline:",
            format_metric(
                metric,
                values["baseline"]
            )
        )

        print(
            "Optimized:",
            format_metric(
                metric,
                values["optimized"]
            )
        )

        difference = values["difference"]

        if difference is None:

            print("Difference: N/A")

        elif metric.endswith("_ms"):

            print(
                f"Difference: {difference:+.2f} ms"
            )

        elif metric == "mean_reciprocal_rank":

            print(
                f"Difference: {difference:+.4f}"
            )

        else:

            print(
                f"Difference: "
                f"{difference * 100:+.2f} "
                "percentage points"
            )


    # ==============================================
    # 10. Calculate test optimization scores
    # ==============================================

    baseline_score = (
        calculate_optimization_score(baseline)
    )

    optimized_score = (
        calculate_optimization_score(optimized)
    )

    improvement = round(
        optimized_score - baseline_score,
        6
    )

    print("\n===== FINAL COMPOSITE SCORES =====")

    print(
        f"Baseline score: "
        f"{baseline_score * 100:.2f}%"
    )

    print(
        f"Optimized score: "
        f"{optimized_score * 100:.2f}%"
    )

    print(
        f"Difference: "
        f"{improvement * 100:+.2f} "
        "percentage points"
    )


    # ==============================================
    # 11. Analyze optimized retrieval failures
    # ==============================================

    missed = [

        result

        for result in optimized_report["query_results"]

        if result["answerable"]
        and result["hit"] == 0

    ]

    partial = [

        result

        for result in optimized_report["query_results"]

        if result["answerable"]
        and result["hit"] == 1
        and result["recall_at_k"] < 1

    ]

    false_retrieval = [

        result

        for result in optimized_report["query_results"]

        if not result["answerable"]
        and result["correct_rejection"] == 0

    ]

    failure_analysis = {

        "missed_queries": missed,

        "partial_queries": partial,

        "false_retrieval_queries": false_retrieval

    }

    print("\n===== FINAL FAILURE ANALYSIS =====")

    for category, queries in failure_analysis.items():

        print("\nCategory:", category)

        print("Count:", len(queries))

        for result in queries:

            print(
                result["query_id"],
                result["query"]
            )

            print(
                "Expected:",
                result["expected_labels"]
            )

            print(
                "Retrieved:",
                result["retrieved_labels"]
            )


    # ==============================================
    # 12. Prepare final report
    # ==============================================

    final_report = {

        "project": (
            "AI-Based Knowledge Retrieval Platform "
            "with Query Resolution System"
        ),

        "generated_at": (
            datetime.now(timezone.utc).isoformat()
        ),

        "evaluation_split": "test",

        "optimization_source": source_file.name,

        "warm_up_ms": warm_up_ms,

        "development_baseline_score": (
            optimization["baseline_score"]
        ),

        "development_optimized_score": (
            optimization["optimized_score"]
        ),

        "test_baseline_score": baseline_score,

        "test_optimized_score": optimized_score,

        "test_score_difference": improvement,

        "comparison": comparison,

        "baseline_test_report": baseline_report,

        "optimized_test_report": optimized_report,

        "failure_analysis": failure_analysis,

        "limitations": [

            "Small knowledge base",

            "Manually labelled evaluation queries",

            "Test queries use the same document corpus",

            "Retrieval metrics do not measure LLM answer accuracy",

            "Composite score is not a standard accuracy metric"

        ]

    }


    # ==============================================
    # 13. Save JSON and CSV reports
    # ==============================================

    REPORT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    json_file = (
        REPORT_DIRECTORY
        / f"final_evaluation_{timestamp}.json"
    )

    csv_file = (
        REPORT_DIRECTORY
        / f"final_query_results_{timestamp}.csv"
    )

    with json_file.open(
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            final_report,
            file,
            indent=4,
            ensure_ascii=False
        )

    save_query_results(

        baseline_report,

        optimized_report,

        csv_file

    )

    print("\n===== REPORTS SAVED =====")

    print("JSON:", json_file)

    print("CSV:", csv_file)

    print("\nFINAL EVALUATION COMPLETED")

    return final_report

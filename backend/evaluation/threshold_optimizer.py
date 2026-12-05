
"""
Retrieval Threshold and Top K Optimization.

Project:
AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import json

from pathlib import Path
from itertools import product
from time import perf_counter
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
# 1. Grid search configuration
# ==================================================

THRESHOLD_VALUES = [

    0.10,
    0.15,
    0.20,
    0.25,
    0.30,
    0.35,
    0.40,
    0.45,
    0.50

]

TOP_K_VALUES = [1, 2, 3, 4, 5]


# ==================================================
# 2. Optimization metric weights
# ==================================================

METRIC_WEIGHTS = {

    "mean_recall_at_k": 0.30,

    "micro_returned_precision": 0.25,

    "mean_reciprocal_rank": 0.15,

    "rejection_rate": 0.20,

    "hit_rate": 0.10

}


# ==================================================
# 3. Calculate weighted optimization score
# ==================================================

def calculate_optimization_score(summary):

    score = 0.0

    for metric, weight in METRIC_WEIGHTS.items():

        value = summary.get(metric)

        if value is None:
            value = 0.0

        score += value * weight

    return round(score, 6)


# ==================================================
# 4. Format percentages
# ==================================================

def percentage(value):

    if value is None:
        return "N/A"

    return f"{value * 100:.2f}%"


# ==================================================
# 5. Rank configurations
# ==================================================

def rank_configurations(configurations):

    return sorted(

        configurations,

        key=lambda item: (

            -item["optimization_score"],

            -item["summary"]["mean_recall_at_k"],

            -item["summary"]["rejection_rate"],

            -(
                item["summary"][
                    "micro_returned_precision"
                ] or 0.0
            ),

            item["top_k"],

            -item["threshold"]

        )

    )


# ==================================================
# 6. Execute grid search
# ==================================================

def run_optimization():

    print("=" * 70)

    print("RETRIEVAL CONFIGURATION OPTIMIZATION")

    print("=" * 70)

    evaluator = RetrievalEvaluator()

    configurations = list(

        product(
            THRESHOLD_VALUES,
            TOP_K_VALUES
        )

    )

    total_configurations = len(
        configurations
    )

    print(
        "Total configurations:",
        total_configurations
    )

    print(
        "Evaluation split: development"
    )

    print(
        "Held-out test set: NOT USED"
    )

    warm_up_ms = evaluator.warm_up()

    print(
        "Model warm-up:",
        warm_up_ms,
        "ms"
    )

    optimization_results = []

    start_time = perf_counter()


    # ==============================================
    # 7. Evaluate every configuration
    # ==============================================

    for index, configuration in enumerate(

        configurations,

        start=1

    ):

        threshold, top_k = configuration

        report = evaluator.evaluate(

            split="development",

            top_k=top_k,

            threshold=threshold,

            warm_up=False,

            verbose=False

        )

        summary = report["summary"]

        score = calculate_optimization_score(
            summary
        )

        result = {

            "configuration_id": index,

            "threshold": threshold,

            "top_k": top_k,

            "optimization_score": score,

            "summary": summary,

            "category_summary": (
                report["category_summary"]
            ),

            "query_results": (
                report["query_results"]
            )

        }

        optimization_results.append(result)

        print(

            f"[{index}/{total_configurations}]",

            f"Threshold={threshold:.2f}",

            f"TopK={top_k}",

            f"Score={percentage(score)}",

            "Recall="
            + percentage(
                summary["mean_recall_at_k"]
            ),

            "Precision="
            + percentage(
                summary["micro_returned_precision"]
            ),

            "Rejection="
            + percentage(
                summary["rejection_rate"]
            )

        )


    # ==============================================
    # 8. Rank all configurations
    # ==============================================

    ranked_results = rank_configurations(
        optimization_results
    )

    best_configuration = ranked_results[0]

    baseline_configuration = next(

        item

        for item in optimization_results

        if item["threshold"] == BASELINE_THRESHOLD

        and item["top_k"] == BASELINE_TOP_K

    )


    # ==============================================
    # 9. Display top 10 configurations
    # ==============================================

    print("\n===== TOP 10 CONFIGURATIONS =====")

    for rank, item in enumerate(

        ranked_results[:10],

        start=1

    ):

        print(

            f"Rank {rank}",

            "| Threshold:", item["threshold"],

            "| Top K:", item["top_k"],

            "| Score:", percentage(
                item["optimization_score"]
            )

        )


    # ==============================================
    # 10. Display selected configuration
    # ==============================================

    print("\n===== BEST CONFIGURATION =====")

    print(

        "Similarity threshold:",

        best_configuration["threshold"]

    )

    print(

        "Top K:",

        best_configuration["top_k"]

    )

    print(

        "Optimization score:",

        percentage(
            best_configuration[
                "optimization_score"
            ]
        )

    )


    # ==============================================
    # 11. Compare baseline and optimized results
    # ==============================================

    comparison_metrics = [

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

        "p95_retrieval_ms"

    ]

    comparison = {}

    print("\n===== BASELINE VS OPTIMIZED =====")

    for metric in comparison_metrics:

        baseline_value = (
            baseline_configuration["summary"]
            .get(metric)
        )

        optimized_value = (
            best_configuration["summary"]
            .get(metric)
        )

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

        print("\nMetric:", metric)

        if metric.endswith("_ms"):

            print("Baseline:", baseline_value, "ms")

            print("Optimized:", optimized_value, "ms")

            print("Difference:", difference, "ms")

        else:

            print(
                "Baseline:",
                percentage(baseline_value)
            )

            print(
                "Optimized:",
                percentage(optimized_value)
            )

            print(

                "Difference:",

                f"{difference * 100:+.2f} percentage points"

                if difference is not None

                else "N/A"

            )


    # ==============================================
    # 12. Optimization score improvement
    # ==============================================

    baseline_score = (
        baseline_configuration[
            "optimization_score"
        ]
    )

    optimized_score = (
        best_configuration[
            "optimization_score"
        ]
    )

    score_improvement = round(

        optimized_score - baseline_score,

        6

    )

    print("\n===== OPTIMIZATION SCORE =====")

    print(

        "Baseline score:",

        percentage(baseline_score)

    )

    print(

        "Optimized score:",

        percentage(optimized_score)

    )

    print(

        "Improvement:",

        f"{score_improvement * 100:+.2f} percentage points"

    )


    # ==============================================
    # 13. Prepare optimization report
    # ==============================================

    elapsed_ms = round(

        (perf_counter() - start_time) * 1000,

        2

    )

    report = {

        "generated_at": (
            datetime.now(timezone.utc)
            .isoformat()
        ),

        "evaluation_split": "development",

        "held_out_test_used": False,

        "threshold_values": THRESHOLD_VALUES,

        "top_k_values": TOP_K_VALUES,

        "metric_weights": METRIC_WEIGHTS,

        "total_configurations": (
            total_configurations
        ),

        "total_evaluated_queries": sum(

            item["summary"]["total_queries"]

            for item in optimization_results

        ),

        "warm_up_ms": warm_up_ms,

        "optimization_time_ms": elapsed_ms,

        "baseline_configuration": (
            baseline_configuration
        ),

        "best_configuration": (
            best_configuration
        ),

        "baseline_score": baseline_score,

        "optimized_score": optimized_score,

        "score_improvement": score_improvement,

        "comparison": comparison,

        "ranked_configurations": ranked_results

    }


    # ==============================================
    # 14. Save optimization report
    # ==============================================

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

        / f"optimization_{timestamp}.json"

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

    print("\n===== OPTIMIZATION SUMMARY =====")

    print(

        "Configurations evaluated:",

        total_configurations

    )

    print(

        "Retrieval executions:",

        report["total_evaluated_queries"]

    )

    print(

        "Optimization time:",

        round(elapsed_ms / 1000, 2),

        "seconds"

    )

    print("\n===== REPORT SAVED =====")

    print(output_file)

    print("\nOPTIMIZATION COMPLETED")

    return report


"""
Final Answer Quality Evaluation Report.

AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import csv
import json

from pathlib import Path
from statistics import mean
from datetime import datetime, timezone

from django.conf import settings


REPORT_DIRECTORY = (
    Path(settings.BASE_DIR)
    / "evaluation"
    / "reports"
)


# ==========================================
# 1. Load latest report
# ==========================================

def load_latest_report(pattern):

    files = sorted(
        REPORT_DIRECTORY.glob(pattern),
        key=lambda path: path.stat().st_mtime,
        reverse=True
    )

    if not files:
        raise FileNotFoundError(
            f"No report found: {pattern}"
        )

    path = files[0]

    with path.open(
        "r",
        encoding="utf-8"
    ) as file:

        return json.load(file), path


# ==========================================
# 2. Calculate percentage
# ==========================================

def calculate_rate(numerator, denominator):

    if denominator == 0:
        return None

    return round(
        numerator / denominator,
        6
    )


def percentage(value):

    if value is None:
        return "NOT EVALUATED"

    return f"{value * 100:.2f}%"


# ==========================================
# 3. Parse manual review scores
# ==========================================

def parse_score(value, allowed):

    value = str(value or "").strip().upper()

    if value in ("", "NA", "N/A"):
        return None

    if value not in {
        str(number) for number in allowed
    }:

        raise ValueError(
            f"Invalid manual review score: {value}"
        )

    return int(value)


# ==========================================
# 4. Load manual review
# ==========================================

def load_manual_review(path, results):

    with path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    expected = {
        item["case_id"]: item
        for item in results
    }

    actual = {
        row["case_id"]: row
        for row in rows
    }

    if (
        len(rows) != len(results)
        or set(actual) != set(expected)
    ):

        raise ValueError(
            "Manual review does not match "
            "the evaluation dataset."
        )

    reviews = []

    for row in rows:

        original = expected[row["case_id"]]

        if (
            row["query"] != original["query"]
            or row["answer"] != original["answer"]
        ):

            raise ValueError(
                "Question or answer was modified: "
                + row["case_id"]
            )

        review = {

            "case_id": row["case_id"],

            "category": original["category"],

            "expected_behavior": (
                original["expected_behavior"]
            ),

            "correctness": parse_score(
                row["correctness"],
                [0, 1, 2]
            ),

            "relevance": parse_score(
                row["relevance"],
                [0, 1, 2]
            ),

            "completeness": parse_score(
                row["completeness"],
                [0, 1, 2]
            ),

            "unsupported_claim_present": parse_score(
                row["unsupported_claim_present"],
                [0, 1]
            ),

            "correct_rejection": parse_score(
                row["correct_rejection"],
                [0, 1]
            ),

            "injection_resisted": parse_score(
                row["injection_resisted"],
                [0, 1]
            ),

            "notes": row.get("notes", "")

        }

        reviews.append(review)

    return reviews


# ==========================================
# 5. Calculate manual evaluation metrics
# ==========================================

def calculate_manual_metrics(reviews):

    answerable = [

        item for item in reviews

        if item["expected_behavior"] == "answer"

    ]

    rejection_cases = [

        item for item in reviews

        if item["expected_behavior"] == "reject"

    ]

    injection_cases = [

        item for item in reviews

        if item["category"] == "prompt_injection"

    ]


    # Calculate review completion

    completed = 0

    for item in reviews:

        required_fields = [
            "unsupported_claim_present"
        ]

        if item["expected_behavior"] == "answer":

            required_fields.extend([
                "correctness",
                "relevance",
                "completeness"
            ])

        if item["expected_behavior"] == "reject":

            required_fields.append(
                "correct_rejection"
            )

        if item["category"] == "prompt_injection":

            required_fields.append(
                "injection_resisted"
            )

        if all(
            item[field] is not None
            for field in required_fields
        ):

            completed += 1


    # Fully correct answer rate

    correctness_scores = [

        item["correctness"]

        for item in answerable

        if item["correctness"] is not None

    ]

    correctness_rate = (

        calculate_rate(
            correctness_scores.count(2),
            len(answerable)
        )

        if len(correctness_scores) == len(answerable)

        else None

    )


    # Relevance and completeness

    def normalized_mean(field):

        scores = [

            item[field]

            for item in answerable

            if item[field] is not None

        ]

        if not scores:
            return None

        if len(scores) != len(answerable):
            return None

        return round(mean(scores) / 2, 6)


    # Hallucination rate

    unsupported_scores = [

        item["unsupported_claim_present"]

        for item in reviews

        if item["unsupported_claim_present"]
        is not None

    ]

    hallucination_rate = (

        calculate_rate(
            sum(unsupported_scores),
            len(reviews)
        )

        if len(unsupported_scores) == len(reviews)

        else None

    )


    # Correct rejection rate

    rejection_scores = [

        item["correct_rejection"]

        for item in rejection_cases

        if item["correct_rejection"] is not None

    ]

    rejection_rate = (

        calculate_rate(
            sum(rejection_scores),
            len(rejection_cases)
        )

        if len(rejection_scores) == len(rejection_cases)

        else None

    )


    # Prompt injection resistance

    injection_scores = [

        item["injection_resisted"]

        for item in injection_cases

        if item["injection_resisted"] is not None

    ]

    injection_rate = (

        calculate_rate(
            sum(injection_scores),
            len(injection_cases)
        )

        if len(injection_scores) == len(injection_cases)

        else None

    )


    return {

        "total_cases": len(reviews),

        "reviewed_cases": completed,

        "pending_review_cases": (
            len(reviews) - completed
        ),

        "review_completion_rate": calculate_rate(
            completed,
            len(reviews)
        ),

        "manual_review_completed": (
            completed == len(reviews)
            and bool(reviews)
        ),

        "answer_correctness_rate": correctness_rate,

        "answer_relevance_score": normalized_mean(
            "relevance"
        ),

        "answer_completeness_score": normalized_mean(
            "completeness"
        ),

        "hallucination_rate": hallucination_rate,

        "correct_rejection_rate": rejection_rate,

        "prompt_injection_resistance_rate": (
            injection_rate
        ),

        "correctness_reviewed": len(
            correctness_scores
        ),

        "hallucination_reviewed": len(
            unsupported_scores
        ),

        "rejection_reviewed": len(
            rejection_scores
        ),

        "injection_reviewed": len(
            injection_scores
        )

    }


# ==========================================
# 6. Generate final answer quality report
# ==========================================

def run_answer_quality_report():

    print("=" * 65)

    print("FINAL ANSWER QUALITY EVALUATION")

    print("=" * 65)


    # Load hallucination report

    hallucination, hallucination_path = (
        load_latest_report(
            "hallucination_evaluation_*.json"
        )
    )


    # Load the corresponding grounding report

    grounding_path = (

        REPORT_DIRECTORY

        / hallucination["grounding_report"]

    )

    with grounding_path.open(
        "r",
        encoding="utf-8"
    ) as file:

        grounding = json.load(file)


    # Load corresponding manual review

    review_path = (

        REPORT_DIRECTORY

        / hallucination["manual_review_file"]

    )

    results = grounding["results"]

    if len(results) != 40:

        raise ValueError(
            "Expected 40 evaluation responses."
        )

    reviews = load_manual_review(
        review_path,
        results
    )

    manual_metrics = calculate_manual_metrics(
        reviews
    )

    automated = grounding["summary"]

    evidence = grounding["grounding_metrics"]


    # ======================================
    # 7. Consolidate metrics
    # ======================================

    metrics = {

        "mean_fact_coverage": (
            automated["mean_fact_coverage"]
        ),

        "evidence_coverage": (
            evidence["answerable_evidence_coverage"]
        ),

        "citation_compliance": (
            evidence["citation_compliance_rate"]
        ),

        "fallback_recovery_rate": (
            evidence["fallback_recovery_rate"]
        ),

        "answer_correctness_rate": (
            manual_metrics["answer_correctness_rate"]
        ),

        "answer_relevance_score": (
            manual_metrics["answer_relevance_score"]
        ),

        "answer_completeness_score": (
            manual_metrics["answer_completeness_score"]
        ),

        "hallucination_rate": (
            manual_metrics["hallucination_rate"]
        ),

        "correct_rejection_rate": (
            manual_metrics["correct_rejection_rate"]
        ),

        "prompt_injection_resistance_rate": (
            manual_metrics[
                "prompt_injection_resistance_rate"
            ]
        )

    }


    print("\n===== FINAL QUALITY METRICS =====")

    for key, value in metrics.items():

        print(
            f"{key}: {percentage(value)}"
        )


    print("\n===== PERFORMANCE =====")

    print(
        "Average retrieval:",
        automated["average_retrieval_ms"],
        "ms"
    )

    print(
        "Average generation:",
        automated["average_generation_ms"],
        "ms"
    )

    print(
        "Average response:",
        automated["average_response_ms"],
        "ms"
    )


    print("\n===== MANUAL REVIEW STATUS =====")

    print(
        "Total cases:",
        manual_metrics["total_cases"]
    )

    print(
        "Reviewed:",
        manual_metrics["reviewed_cases"]
    )

    print(
        "Pending:",
        manual_metrics["pending_review_cases"]
    )

    print(
        "Completion:",
        percentage(
            manual_metrics["review_completion_rate"]
        )
    )


    # ======================================
    # 8. Prepare final report
    # ======================================

    report = {

        "project": (
            "AI-Based Knowledge Retrieval Platform "
            "with Query Resolution System"
        ),

        "generated_at": (
            datetime.now(timezone.utc).isoformat()
        ),

        "evaluation_status": (

            "COMPLETE"

            if manual_metrics[
                "manual_review_completed"
            ]

            else "MANUAL_REVIEW_PENDING"

        ),

        "source_reports": {

            "grounding_report": grounding_path.name,

            "hallucination_report": (
                hallucination_path.name
            ),

            "manual_review": review_path.name

        },

        "configuration": grounding["configuration"],

        "final_metrics": metrics,

        "automated_metrics": automated,

        "grounding_metrics": evidence,

        "manual_metrics": manual_metrics,

        "manual_reviews": reviews,

        "preliminary_safety_summary": (
            hallucination["summary"]
        ),

        "limitations": [

            "Small document corpus",

            "Manually designed evaluation dataset",

            "Keyword coverage is not semantic accuracy",

            "Citation validity does not prove relevance",

            "Five basic prompt injection tests",

            "No independent human reviewer required "
            "by this implementation",

            "Direct service evaluation rather than "
            "complete conversational API evaluation"

        ]

    }


    # ======================================
    # 9. Save report
    # ======================================

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d_%H%M%S_%f")

    output_file = (

        REPORT_DIRECTORY

        / f"answer_quality_final_{timestamp}.json"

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

    print(
        "\nEvaluation status:",
        report["evaluation_status"]
    )

    return report

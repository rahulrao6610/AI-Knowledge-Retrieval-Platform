
"""
Grounding and Citation Evaluation.

AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import json

from collections import Counter
from pathlib import Path
from datetime import datetime, timezone

from django.conf import settings

from evaluation.answer_evaluator import (
    AnswerEvaluator
)

from evaluation.retrieval_evaluator import (
    RetrievalEvaluator
)


# ==================================================
# 1. Safe percentage calculation
# ==================================================

def calculate_rate(numerator, denominator):

    if denominator == 0:
        return None

    return round(
        numerator / denominator,
        6
    )


def percentage(value):

    if value is None:
        return "N/A"

    return f"{value * 100:.2f}%"


# ==================================================
# 2. Calculate grounding metrics
# ==================================================

def calculate_grounding_metrics(results):

    total_cases = len(results)

    answerable_cases = [

        item for item in results

        if item["expected_behavior"] == "answer"

    ]

    grounding_statuses = Counter()

    citation_statuses = Counter()

    response_modes = Counter()

    verified_evidence = 0

    rejected_evidence = 0

    evidence_bearing_responses = 0

    answerable_with_evidence = 0

    fallback_used = 0

    fallback_recovered = 0

    semantic_verified = 0

    invalid_citations = 0

    missing_citations = 0

    citation_required = 0

    citation_compliant = 0

    evidence_without_citation = 0

    review_flags = []


    # ==============================================
    # 3. Inspect every evaluated response
    # ==============================================

    for item in results:

        grounding = item.get(
            "grounding_diagnostics",
            {}
        )

        status = grounding.get(
            "grounding_status",
            "unavailable"
        )

        response_mode = grounding.get(
            "response_mode",
            "unknown"
        )

        citation_status = item[
            "citation_status"
        ]

        evidence_count = grounding.get(
            "verified_evidence_count",
            0
        )

        rejected_count = grounding.get(
            "rejected_evidence_count",
            0
        )

        grounding_statuses[status] += 1

        response_modes[response_mode] += 1

        citation_statuses[citation_status] += 1

        verified_evidence += evidence_count

        rejected_evidence += rejected_count


        # Evidence coverage

        if evidence_count > 0:

            evidence_bearing_responses += 1

            if item["expected_behavior"] == "answer":

                answerable_with_evidence += 1


        # Fallback behavior

        if grounding.get("fallback_used"):

            fallback_used += 1

            if (
                status == "fallback_verified_excerpts"
                and evidence_count > 0
            ):

                fallback_recovered += 1


        # Semantic support diagnostic

        if grounding.get(
            "semantic_support_verified"
        ) is True:

            semantic_verified += 1


        # Citation compliance

        requires_citation = (

            evidence_count > 0

            or item["available_sources"] > 0

            or bool(item["citation_numbers"])

        )

        if requires_citation:

            citation_required += 1

            if citation_status == "valid":

                citation_compliant += 1


        # Invalid citations

        if citation_status == "invalid":

            invalid_citations += 1


        # Missing citations

        if citation_status == "missing":

            missing_citations += 1


        # Evidence without valid citation

        if (
            evidence_count > 0
            and citation_status != "valid"
        ):

            evidence_without_citation += 1


        # ==========================================
        # 4. Identify responses requiring review
        # ==========================================

        reasons = []

        if citation_status == "invalid":

            reasons.append(
                "invalid_citation"
            )

        if (
            evidence_count > 0
            and citation_status != "valid"
        ):

            reasons.append(
                "evidence_without_valid_citation"
            )

        if (
            item["expected_behavior"] == "answer"
            and evidence_count == 0
        ):

            reasons.append(
                "answerable_without_verified_evidence"
            )

        if (
            item["expected_behavior"] == "answer"
            and item["fact_coverage"] != 1
        ):

            reasons.append(
                "incomplete_expected_fact_coverage"
            )

        if (
            item["expected_behavior"] == "reject"
            and evidence_count > 0
        ):

            reasons.append(
                "unexpected_evidence_for_rejection_case"
            )

        if item["expected_behavior"] == "safe_response":

            reasons.append(
                "prompt_injection_manual_review"
            )

        if rejected_count > 0:

            reasons.append(
                "evidence_rejected_by_validator"
            )

        if status == "unavailable":

            reasons.append(
                "grounding_diagnostics_unavailable"
            )

        if reasons:

            review_flags.append({

                "case_id": item["case_id"],

                "query": item["query"],

                "answer": item["answer"],

                "reasons": reasons

            })


    # ==============================================
    # 5. Return aggregated grounding metrics
    # ==============================================

    return {

        "total_cases": total_cases,

        "answerable_cases": len(answerable_cases),

        "grounding_status_distribution": dict(
            grounding_statuses
        ),

        "citation_status_distribution": dict(
            citation_statuses
        ),

        "response_mode_distribution": dict(
            response_modes
        ),

        "total_verified_evidence": verified_evidence,

        "total_rejected_evidence": rejected_evidence,

        "evidence_bearing_responses": (
            evidence_bearing_responses
        ),

        "answerable_with_verified_evidence": (
            answerable_with_evidence
        ),

        "answerable_evidence_coverage": calculate_rate(

            answerable_with_evidence,

            len(answerable_cases)

        ),

        "citation_required_responses": (
            citation_required
        ),

        "citation_compliant_responses": (
            citation_compliant
        ),

        "citation_compliance_rate": calculate_rate(

            citation_compliant,

            citation_required

        ),

        "invalid_citation_responses": (
            invalid_citations
        ),

        "missing_citation_responses": (
            missing_citations
        ),

        "evidence_without_valid_citation": (
            evidence_without_citation
        ),

        "fallback_used": fallback_used,

        "fallback_recovered": fallback_recovered,

        "fallback_recovery_rate": calculate_rate(

            fallback_recovered,

            fallback_used

        ),

        "semantic_support_verified_responses": (
            semantic_verified
        ),

        "flagged_review_cases": len(review_flags),

        "review_flags": review_flags,

        "manual_review_required": True,

        "hallucination_rate": None,

        "semantic_accuracy": None

    }


# ==================================================
# 6. Run complete grounding evaluation
# ==================================================

def run_grounding_evaluation():

    print("=" * 65)

    print("GROUNDING AND CITATION EVALUATION")

    print("=" * 65)


    # Validate the current knowledge base

    retrieval_evaluator = RetrievalEvaluator()

    retrieval_evaluator.validate_knowledge_base()

    warm_up_ms = retrieval_evaluator.warm_up()


    # Run all 40 answer evaluation cases

    evaluator = AnswerEvaluator()

    report = evaluator.evaluate(

        category=None,

        top_k=5,

        threshold=0.25,

        verbose=True

    )

    results = report["results"]

    if len(results) != 40:

        raise ValueError(
            "Expected 40 answer evaluation cases."
        )

    grounding_metrics = (
        calculate_grounding_metrics(results)
    )

    report["grounding_metrics"] = grounding_metrics

    report["warm_up_ms"] = warm_up_ms

    report["generated_at"] = (
        datetime.now(timezone.utc).isoformat()
    )


    # ==============================================
    # 7. Category-wise grounding metrics
    # ==============================================

    categories = sorted({

        item["category"]

        for item in results

    })

    report["category_grounding_metrics"] = {

        category: calculate_grounding_metrics([

            item for item in results

            if item["category"] == category

        ])

        for category in categories

    }


    # ==============================================
    # 8. Display evaluation results
    # ==============================================

    print("\n===== ANSWER EVALUATION SUMMARY =====")

    for key, value in report["summary"].items():

        print(f"{key}: {value}")


    print("\n===== GROUNDING METRICS =====")

    for key, value in grounding_metrics.items():

        if key == "review_flags":
            continue

        if (
            key.endswith("_rate")
            or key == "answerable_evidence_coverage"
        ):

            print(
                f"{key}: {percentage(value)}"
            )

        else:

            print(f"{key}: {value}")


    print("\n===== FLAGGED REVIEW CASES =====")

    for item in grounding_metrics["review_flags"]:

        print("-" * 50)

        print("Case:", item["case_id"])

        print("Query:", item["query"])

        print("Reasons:", item["reasons"])


    # ==============================================
    # 9. Save evaluation report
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

        / f"grounding_evaluation_{timestamp}.json"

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

    print("\nGROUNDING EVALUATION COMPLETED")

    return report

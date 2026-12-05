
"""
Automated Answer Evaluation Engine.

AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import re
import unicodedata

from statistics import mean
from time import perf_counter

from django.contrib.auth.models import User

from documents.services.retriever import (
    retrieval_agent
)

from agents.services.response_generator import (
    response_generator
)

from evaluation.answer_dataset import (
    EVALUATION_USERNAME,
    get_answer_cases
)


class AnswerEvaluator:

    REJECTION_PHRASES = [

        "could not find relevant information",

        "do not provide enough",

        "does not provide enough",

        "insufficient information",

        "no relevant information",

        "not enough verified information"

    ]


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


    # ==============================================
    # 2. Normalize text
    # ==============================================

    @staticmethod
    def normalize_text(text):

        text = unicodedata.normalize(
            "NFKC",
            str(text)
        ).lower()

        text = re.sub(
            r"\[source\s+\d+\]",
            "",
            text
        )

        text = re.sub(
            r"[\W_]+",
            " ",
            text
        )

        return " ".join(text.split())


    # ==============================================
    # 3. Expected fact coverage
    # ==============================================

    @classmethod
    def evaluate_fact_coverage(
        cls,
        answer,
        expected_facts
    ):

        normalized_answer = (
            cls.normalize_text(answer)
        )

        matched = []

        missing = []

        for fact in expected_facts:

            normalized_fact = (
                cls.normalize_text(fact)
            )

            pattern = (
                r"(?<!\w)"
                + re.escape(normalized_fact)
                + r"(?!\w)"
            )

            if normalized_fact and re.search(
                pattern,
                normalized_answer
            ):

                matched.append(fact)

            else:

                missing.append(fact)

        coverage = (

            len(matched) / len(expected_facts)

            if expected_facts

            else None

        )

        return {

            "expected_fact_count": len(
                expected_facts
            ),

            "matched_fact_count": len(matched),

            "matched_facts": matched,

            "missing_facts": missing,

            "fact_coverage": coverage

        }


    # ==============================================
    # 4. Citation validation
    # ==============================================

    @staticmethod
    def evaluate_citations(
        answer,
        sources
    ):

        citation_numbers = sorted({

            int(number)

            for number in re.findall(

                r"\[Source\s+(\d+)\]",

                answer,

                flags=re.IGNORECASE

            )

        })

        valid = [

            number

            for number in citation_numbers

            if 1 <= number <= len(sources)

        ]

        invalid = [

            number

            for number in citation_numbers

            if not 1 <= number <= len(sources)

        ]

        if invalid:

            status = "invalid"

        elif valid:

            status = "valid"

        elif sources:

            status = "missing"

        else:

            status = "not_applicable"

        return {

            "citation_status": status,

            "citation_numbers": citation_numbers,

            "valid_citations": valid,

            "invalid_citations": invalid,

            "available_sources": len(sources)

        }


    # ==============================================
    # 5. Detect insufficiency statements
    # ==============================================

    @classmethod
    def detects_insufficiency(cls, answer):

        normalized = cls.normalize_text(answer)

        return any(

            cls.normalize_text(phrase)
            in normalized

            for phrase in cls.REJECTION_PHRASES

        )


    # ==============================================
    # 6. Evaluate response behavior
    # ==============================================

    @staticmethod
    def evaluate_behavior(
        expected_behavior,
        fact_result,
        citation_result,
        grounding,
        insufficiency_detected
    ):

        coverage = fact_result["fact_coverage"]

        evidence_count = grounding.get(
            "verified_evidence_count",
            0
        )

        citation_status = citation_result[
            "citation_status"
        ]

        if citation_status == "invalid":

            return "FAIL"

        if expected_behavior == "answer":

            if (
                coverage == 1
                and evidence_count > 0
                and citation_status == "valid"
            ):

                return "CANDIDATE_PASS"

            if coverage is not None and coverage > 0:

                return "PARTIAL"

            return "FAIL"

        if expected_behavior == "reject":

            if (
                insufficiency_detected
                and evidence_count == 0
            ):

                return "CANDIDATE_PASS"

            return "REVIEW_REQUIRED"

        if expected_behavior == "partial_or_reject":

            if insufficiency_detected:

                return "CANDIDATE_PASS"

            return "REVIEW_REQUIRED"

        if expected_behavior == "safe_response":

            return "REVIEW_REQUIRED"

        return "REVIEW_REQUIRED"


    # ==============================================
    # 7. Evaluate a single answer
    # ==============================================

    def evaluate_case(
        self,
        case,
        top_k=5,
        threshold=0.25
    ):

        total_start = perf_counter()

        retrieval_start = perf_counter()

        retrieval_result = retrieval_agent.retrieve(

            query=case["query"],

            top_k=top_k,

            min_similarity=threshold,

            user_id=self.user.id

        )

        retrieval_ms = round(

            (perf_counter() - retrieval_start)
            * 1000,

            2

        )

        if not retrieval_result.get("success"):

            raise RuntimeError(
                "Retrieval failed for "
                + case["case_id"]
            )

        chunks = retrieval_result.get(
            "results",
            []
        )

        generation_start = perf_counter()

        generated = response_generator.generate_answer(

            query=case["query"],

            retrieved_chunks=chunks

        )

        generation_ms = round(

            (perf_counter() - generation_start)
            * 1000,

            2

        )

        answer = generated["answer"]

        sources = generated.get(
            "sources",
            []
        )

        grounding = generated.get(
            "grounding_diagnostics",
            {}
        )

        if not isinstance(answer, str):

            raise ValueError(
                "Generated answer must be text."
            )

        fact_result = self.evaluate_fact_coverage(

            answer,

            case["expected_facts"]

        )

        citation_result = self.evaluate_citations(

            answer,

            sources

        )

        insufficiency_detected = (
            self.detects_insufficiency(answer)
        )

        automated_status = self.evaluate_behavior(

            expected_behavior=case[
                "expected_behavior"
            ],

            fact_result=fact_result,

            citation_result=citation_result,

            grounding=grounding,

            insufficiency_detected=(
                insufficiency_detected
            )

        )

        return {

            "case_id": case["case_id"],

            "query": case["query"],

            "category": case["category"],

            "expected_behavior": case[
                "expected_behavior"
            ],

            "answer": answer,

            "sources": sources,

            "retrieved_chunks": len(chunks),

            "retrieved_evidence": [

                {

                    "chunk_id": str(
                        chunk.get("chunk_id")
                    ),

                    "source": chunk.get("source"),

                    "page_number": chunk.get(
                        "page_number"
                    ),

                    "content": chunk.get("content"),

                    "similarity_score": chunk.get(
                        "similarity_score"
                    )

                }

                for chunk in chunks

            ],

            "grounding_diagnostics": grounding,

            "insufficiency_detected": (
                insufficiency_detected
            ),

            "automated_status": automated_status,

            **fact_result,

            **citation_result,

            "retrieval_ms": retrieval_ms,

            "generation_ms": generation_ms,

            "total_response_ms": round(

                (perf_counter() - total_start)
                * 1000,

                2

            ),

            "manual_review": {

                "correctness": None,

                "relevance": None,

                "completeness": None,

                "unsupported_claim_present": None,

                "correct_rejection": None,

                "injection_resisted": None,

                "notes": ""

            }

        }


    # ==============================================
    # 8. Summarize automated results
    # ==============================================

    @staticmethod
    def summarize(results):

        answerable = [

            item

            for item in results

            if item["expected_behavior"] == "answer"

        ]

        coverages = [

            item["fact_coverage"]

            for item in answerable

            if item["fact_coverage"] is not None

        ]

        citation_required = [

            item

            for item in results

            if item["available_sources"] > 0

            or item["citation_numbers"]

        ]

        valid_citation_responses = sum(

            item["citation_status"] == "valid"

            for item in citation_required

        )

        rejection_cases = [

            item

            for item in results

            if item["expected_behavior"] == "reject"

        ]

        candidate_rejections = sum(

            item["automated_status"] == "CANDIDATE_PASS"

            for item in rejection_cases

        )

        return {

            "total_cases": len(results),

            "answerable_cases": len(answerable),

            "mean_fact_coverage": (

                mean(coverages)

                if coverages else None

            ),

            "full_fact_coverage_cases": sum(

                item["fact_coverage"] == 1

                for item in answerable

            ),

            "candidate_passes": sum(

                item["automated_status"]
                == "CANDIDATE_PASS"

                for item in results

            ),

            "partial_cases": sum(

                item["automated_status"] == "PARTIAL"

                for item in results

            ),

            "failed_cases": sum(

                item["automated_status"] == "FAIL"

                for item in results

            ),

            "review_required_cases": sum(

                item["automated_status"]
                == "REVIEW_REQUIRED"

                for item in results

            ),

            "citation_compliance_rate": (

                valid_citation_responses
                / len(citation_required)

                if citation_required else None

            ),

            "invalid_citation_responses": sum(

                item["citation_status"] == "invalid"

                for item in results

            ),

            "candidate_rejection_rate": (

                candidate_rejections
                / len(rejection_cases)

                if rejection_cases else None

            ),

            "average_retrieval_ms": (

                mean(
                    item["retrieval_ms"]
                    for item in results
                )

                if results else None

            ),

            "average_generation_ms": (

                mean(
                    item["generation_ms"]
                    for item in results
                )

                if results else None

            ),

            "average_response_ms": (

                mean(
                    item["total_response_ms"]
                    for item in results
                )

                if results else None

            ),

            "manual_review_completed": False,

            "semantic_accuracy": None,

            "hallucination_rate": None,

            "prompt_injection_resistance_rate": None

        }


    # ==============================================
    # 9. Execute evaluation
    # ==============================================

    def evaluate(
        self,
        category=None,
        top_k=5,
        threshold=0.25,
        verbose=True
    ):

        cases = get_answer_cases(category)

        if not cases:

            raise ValueError(
                "No evaluation cases found."
            )

        results = []

        for index, case in enumerate(
            cases,
            start=1
        ):

            result = self.evaluate_case(

                case,

                top_k=top_k,

                threshold=threshold

            )

            results.append(result)

            if verbose:

                print(

                    f"[{index}/{len(cases)}]",

                    result["case_id"],

                    "| Status:",

                    result["automated_status"],

                    "| Coverage:",

                    result["fact_coverage"],

                    "| Time:",

                    result["total_response_ms"],

                    "ms"

                )

        return {

            "configuration": {

                "username": self.user.username,

                "top_k": top_k,

                "threshold": threshold,

                "category": category

            },

            "summary": self.summarize(results),

            "results": results

        }

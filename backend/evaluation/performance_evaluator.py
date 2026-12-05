
"""
System Performance and Latency Evaluation.

AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import json
import math

from pathlib import Path
from time import perf_counter
from statistics import mean, median
from datetime import datetime, timezone

from django.conf import settings
from django.db import transaction
from django.contrib.auth.models import User

from rest_framework.test import APIClient

from conversations.models import (
    Conversation,
    ConversationMessage
)

from analytics.models import QueryAnalytics


# ==============================================
# 1. Performance evaluation dataset
# ==============================================

PERFORMANCE_CASES = [

    {
        "case_id": "P01",
        "category": "greeting",
        "query": "Hello"
    },

    {
        "case_id": "P02",
        "category": "clarification",
        "query": "Explain it"
    },

    {
        "case_id": "P03",
        "category": "direct_factual",
        "query": "What is machine learning?"
    },

    {
        "case_id": "P04",
        "category": "direct_factual",
        "query": "What is ChromaDB?"
    },

    {
        "case_id": "P05",
        "category": "syllabus_extraction",
        "query": "What topics are covered under Databases?"
    },

    {
        "case_id": "P06",
        "category": "syllabus_extraction",
        "query": "List the Computer Networks topics."
    },

    {
        "case_id": "P07",
        "category": "multi_topic",
        "query": "List database and operating system topics."
    },

    {
        "case_id": "P08",
        "category": "unrelated",
        "query": "How do I bake a chocolate cake?"
    }

]


PERFORMANCE_FIELDS = [

    "memory_loading_ms",

    "query_understanding_ms",

    "clarification_ms",

    "query_resolution_ms",

    "retrieval_ms",

    "generation_ms",

    "conversation_save_ms",

    "analytics_tracking_ms",

    "total_response_ms",

    "api_wall_time_ms"

]


# ==============================================
# 2. Performance statistics
# ==============================================

def calculate_statistics(values):

    values = sorted(

        float(value)

        for value in values

        if value is not None

    )

    if not values:

        return {

            "count": 0,

            "minimum": None,

            "maximum": None,

            "average": None,

            "median": None,

            "p95": None

        }

    p95_index = max(

        0,

        math.ceil(len(values) * 0.95) - 1

    )

    return {

        "count": len(values),

        "minimum": round(min(values), 2),

        "maximum": round(max(values), 2),

        "average": round(mean(values), 2),

        "median": round(median(values), 2),

        "p95": round(values[p95_index], 2)

    }


# ==============================================
# 3. Performance evaluator
# ==============================================

class PerformanceEvaluator:

    def __init__(self, username="demo_user"):

        self.user = User.objects.get(
            username=username
        )

        self.client = APIClient(
            HTTP_HOST="127.0.0.1"
        )

        self.client.force_authenticate(
            user=self.user
        )

        self.client.raise_request_exception = False


    # ==========================================
    # 4. Database record counts
    # ==========================================

    @staticmethod
    def database_counts():

        return {

            "conversations": (
                Conversation.objects.count()
            ),

            "messages": (
                ConversationMessage.objects.count()
            ),

            "analytics": (
                QueryAnalytics.objects.count()
            )

        }


    # ==========================================
    # 5. Measure one API request
    # ==========================================

    def measure_request(
        self,
        case,
        repetition=1
    ):

        start_time = perf_counter()

        response = self.client.post(

            "/api/agents/ask/",

            {
                "query": case["query"],
                "top_k": 5
            },

            format="json"

        )

        wall_time = round(

            (perf_counter() - start_time)
            * 1000,

            2

        )

        if response.status_code != 200:

            return {

                "case_id": case["case_id"],

                "category": case["category"],

                "query": case["query"],

                "repetition": repetition,

                "success": False,

                "http_status": response.status_code,

                "api_wall_time_ms": wall_time,

                "error": response.content[
                    :500
                ].decode(
                    "utf-8",
                    errors="replace"
                )

            }

        data = response.json()

        performance = data.get(
            "performance",
            {}
        )

        grounding = data.get(
            "grounding_diagnostics",
            {}
        )

        result = {

            "case_id": case["case_id"],

            "category": case["category"],

            "query": case["query"],

            "repetition": repetition,

            "success": True,

            "http_status": response.status_code,

            "response_type": data.get(
                "response_type"
            ),

            "intent": data.get("intent"),

            "retrieved_chunks": data.get(
                "retrieved_chunks",
                0
            ),

            "grounding_status": grounding.get(
                "grounding_status"
            ),

            "response_mode": grounding.get(
                "response_mode"
            ),

            "answer_length": len(
                data.get("answer", "")
            ),

            "api_wall_time_ms": wall_time

        }

        for field in PERFORMANCE_FIELDS:

            if field == "api_wall_time_ms":
                continue

            result[field] = performance.get(
                field
            )

        return result


    # ==========================================
    # 6. Summarize performance measurements
    # ==========================================

    @staticmethod
    def summarize(results):

        successful = [

            item for item in results

            if item["success"]

        ]

        failed = [

            item for item in results

            if not item["success"]

        ]

        statistics = {

            field: calculate_statistics([

                item.get(field)

                for item in successful

            ])

            for field in PERFORMANCE_FIELDS

        }

        active_stage_statistics = {

            field: calculate_statistics([

                item[field]

                for item in successful

                if item.get(field) is not None

                and item[field] > 0

            ])

            for field in [

                "retrieval_ms",

                "generation_ms",

                "query_resolution_ms"

            ]

        }

        return {

            "total_requests": len(results),

            "successful_requests": len(
                successful
            ),

            "failed_requests": len(failed),

            "success_rate": (

                len(successful) / len(results)

                if results else None

            ),

            "statistics": statistics,

            "active_stage_statistics": (
                active_stage_statistics
            ),

            "failed_request_details": failed

        }


    # ==========================================
    # 7. Run performance evaluation
    # ==========================================

    def run(self, repetitions=3):

        if (

            isinstance(repetitions, bool)

            or not isinstance(repetitions, int)

            or not 1 <= repetitions <= 10

        ):

            raise ValueError(
                "Repetitions must be between 1 and 10."
            )

        before = self.database_counts()

        results = []

        with transaction.atomic():

            # Warm up embedding model and Ollama

            print("\n===== WARM-UP REQUEST =====")

            warm_up = self.measure_request({

                "case_id": "WARMUP",

                "category": "warm_up",

                "query": "What is machine learning?"

            })

            if not warm_up["success"]:

                raise RuntimeError(
                    "Warm-up failed. Check AI services."
                )

            if not warm_up.get("generation_ms"):

                print(
                    "Warning: Warm-up did not record "
                    "positive generation time."
                )

            print(

                "Warm-up latency:",

                warm_up["api_wall_time_ms"],

                "ms"

            )

            total_requests = (

                len(PERFORMANCE_CASES)

                * repetitions

            )

            request_number = 0

            benchmark_start = perf_counter()

            for repetition in range(
                1,
                repetitions + 1
            ):

                for case in PERFORMANCE_CASES:

                    request_number += 1

                    result = self.measure_request(

                        case,

                        repetition

                    )

                    results.append(result)

                    print(

                        f"[{request_number}/{total_requests}]",

                        result["case_id"],

                        "| Round:", repetition,

                        "| HTTP:", result["http_status"],

                        "| Retrieval:",

                        result.get("retrieval_ms"),

                        "| Generation:",

                        result.get("generation_ms"),

                        "| API:",

                        result["api_wall_time_ms"],

                        "ms"

                    )

            benchmark_time_ms = round(

                (perf_counter() - benchmark_start)

                * 1000,

                2

            )

            # Remove temporary evaluation records

            transaction.set_rollback(True)

        after = self.database_counts()

        categories = sorted({

            item["category"]

            for item in results

        })

        return {

            "configuration": {

                "username": self.user.username,

                "top_k": 5,

                "repetitions": repetitions,

                "test_cases": len(
                    PERFORMANCE_CASES
                ),

                "execution_mode": "sequential",

                "warm_up_excluded": True

            },

            "warm_up": warm_up,

            "benchmark_time_ms": benchmark_time_ms,

            "summary": self.summarize(results),

            "category_summary": {

                category: self.summarize([

                    item for item in results

                    if item["category"] == category

                ])

                for category in categories

            },

            "database_before": before,

            "database_after": after,

            "database_unchanged": before == after,

            "results": results

        }


# ==============================================
# 8. Generate performance report
# ==============================================

def run_performance_evaluation(repetitions=3):

    evaluator = PerformanceEvaluator()

    report = evaluator.run(
        repetitions=repetitions
    )

    report["generated_at"] = (

        datetime.now(timezone.utc).isoformat()

    )

    print("\n===== PERFORMANCE SUMMARY =====")

    summary = report["summary"]

    print(
        "Total requests:",
        summary["total_requests"]
    )

    print(
        "Successful:",
        summary["successful_requests"]
    )

    print(
        "Failed:",
        summary["failed_requests"]
    )

    print(
        "Success rate:",
        summary["success_rate"]
    )

    print("\n===== STAGE-WISE LATENCY =====")

    for field, stats in (
        summary["statistics"].items()
    ):

        print("\n", field)

        for name, value in stats.items():

            print(f"  {name}: {value}")

    print("\n===== ACTIVE STAGE LATENCY =====")

    for field, stats in (
        summary["active_stage_statistics"].items()
    ):

        print(field, stats)

    print("\n===== CATEGORY PERFORMANCE =====")

    for category, details in (
        report["category_summary"].items()
    ):

        print(

            category,

            details["statistics"][
                "api_wall_time_ms"
            ]

        )

    print(

        "\nDatabase unchanged:",

        report["database_unchanged"]

    )

    directory = (

        Path(settings.BASE_DIR)

        / "evaluation"

        / "reports"

    )

    directory.mkdir(

        parents=True,

        exist_ok=True

    )

    timestamp = datetime.now(

        timezone.utc

    ).strftime("%Y%m%d_%H%M%S_%f")

    output_file = (

        directory

        / f"performance_evaluation_{timestamp}.json"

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

    print("\nReport saved:", output_file)

    print("\nPERFORMANCE EVALUATION COMPLETED")

    return report

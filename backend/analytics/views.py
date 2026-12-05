
from datetime import timedelta

from django.db.models import (
    Avg,
    Count,
    Sum,
    Max,
    Min,
    Q
)

from django.db.models.functions import TruncDate
from django.utils import timezone

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from analytics.models import QueryAnalytics


# =====================================================
# 1. Common Analytics Base View
# =====================================================

class BaseAnalyticsView(APIView):

    permission_classes = [IsAuthenticated]

    def get_queryset(self, request):

        return QueryAnalytics.objects.filter(
            user=request.user
        ).order_by()

    def round_value(self, value, digits=2):

        if value is None:
            return None

        return round(float(value), digits)

    def percentage(self, numerator, denominator):

        if denominator == 0:
            return None

        return round(
            (numerator / denominator) * 100,
            2
        )

    def distribution(self, queryset, field):

        rows = (
            queryset
            .values(field)
            .annotate(total=Count("id"))
            .order_by(field)
        )

        return {
            row[field]: row["total"]
            for row in rows
        }

    def get_integer_parameter(
        self,
        request,
        name,
        default,
        minimum,
        maximum
    ):

        raw_value = request.query_params.get(
            name,
            default
        )

        try:

            value = int(raw_value)

        except (ValueError, TypeError):

            raise ValidationError({
                name: "Must be an integer."
            })

        if not minimum <= value <= maximum:

            raise ValidationError({
                name: (
                    f"Must be between "
                    f"{minimum} and {maximum}."
                )
            })

        return value


# =====================================================
# 2. Analytics Summary API
# =====================================================

class AnalyticsSummaryView(BaseAnalyticsView):

    def get(self, request):

        queryset = self.get_queryset(request)

        metrics = queryset.aggregate(

            total_queries=Count("id"),

            total_answers=Count(
                "id",
                filter=Q(response_type="answer")
            ),

            total_greetings=Count(
                "id",
                filter=Q(response_type="greeting")
            ),

            total_clarifications=Count(
                "id",
                filter=Q(response_type="clarification")
            ),

            total_no_results=Count(
                "id",
                filter=Q(response_type="no_results")
            ),

            evidence_bearing_answers=Count(
                "id",
                filter=Q(
                    response_type="answer",
                    verified_evidence_count__gt=0
                )
            ),

            average_response_ms=Avg(
                "total_response_ms"
            ),

            average_similarity=Avg(
                "average_similarity"
            ),

            total_verified_evidence=Sum(
                "verified_evidence_count"
            ),

            applicable_citations=Count(
                "id",
                filter=~Q(
                    citation_status="not_applicable"
                )
            ),

            valid_citations=Count(
                "id",
                filter=Q(citation_status="present")
            ),

            fallback_used=Count(
                "id",
                filter=Q(fallback_used=True)
            ),

            fallback_recovered=Count(
                "id",
                filter=Q(fallback_recovered=True)
            ),

            total_conversations=Count(
                "conversation",
                distinct=True
            ),

            total_documents=Count(
                "document",
                distinct=True
            )

        )

        average_response_ms = (
            metrics["average_response_ms"]
        )

        average_similarity = (
            metrics["average_similarity"]
        )

        return Response({

            "status": "success",

            "summary": {

                "total_queries":
                    metrics["total_queries"],

                "total_answers":
                    metrics["total_answers"],

                "total_greetings":
                    metrics["total_greetings"],

                "total_clarifications":
                    metrics["total_clarifications"],

                "total_no_results":
                    metrics["total_no_results"],

                "total_conversations":
                    metrics["total_conversations"],

                "total_documents":
                    metrics["total_documents"],

                "average_response_ms":
                    self.round_value(
                        average_response_ms
                    ),

                "average_response_seconds":
                    self.round_value(
                        average_response_ms / 1000
                        if average_response_ms is not None
                        else None
                    ),

                "average_similarity":
                    self.round_value(
                        average_similarity,
                        4
                    ),

                "average_similarity_percentage":
                    self.round_value(
                        average_similarity * 100
                        if average_similarity is not None
                        else None
                    ),

                "total_verified_evidence":
                    metrics["total_verified_evidence"] or 0,

                "evidence_bearing_answers":
                    metrics["evidence_bearing_answers"],

                "evidence_coverage_percentage":
                    self.percentage(
                        metrics["evidence_bearing_answers"],
                        metrics["total_answers"]
                    ),

                "citation_compliance_percentage":
                    self.percentage(
                        metrics["valid_citations"],
                        metrics["applicable_citations"]
                    ),

                "fallback_used":
                    metrics["fallback_used"],

                "fallback_recovered":
                    metrics["fallback_recovered"]

            },

            "response_distribution":
                self.distribution(
                    queryset,
                    "response_type"
                ),

            "intent_distribution":
                self.distribution(
                    queryset,
                    "intent"
                )

        })


# =====================================================
# 3. Performance Analytics API
# =====================================================

class AnalyticsPerformanceView(BaseAnalyticsView):

    def get(self, request):

        queryset = self.get_queryset(request)

        metrics = queryset.aggregate(

            total_queries=Count("id"),

            average_response_ms=Avg(
                "total_response_ms"
            ),

            minimum_response_ms=Min(
                "total_response_ms"
            ),

            maximum_response_ms=Max(
                "total_response_ms"
            ),

            average_retrieval_ms=Avg(
                "retrieval_ms",
                filter=Q(
                    response_type__in=[
                        "answer",
                        "no_results"
                    ]
                )
            ),

            average_generation_ms=Avg(
                "generation_ms",
                filter=Q(response_type="answer")
            ),

            average_resolution_ms=Avg(
                "query_resolution_ms",
                filter=Q(
                    response_type__in=[
                        "answer",
                        "no_results"
                    ]
                )
            ),

            average_retrieved_chunks=Avg(
                "retrieved_chunks",
                filter=Q(
                    response_type__in=[
                        "answer",
                        "no_results"
                    ]
                )
            ),

            average_similarity=Avg(
                "average_similarity"
            ),

            maximum_similarity=Max(
                "maximum_similarity"
            ),

            average_memory_messages=Avg(
                "memory_messages_used"
            )

        )

        performance = {}

        for key, value in metrics.items():

            if key == "total_queries":

                performance[key] = value

            elif key in {
                "average_similarity",
                "maximum_similarity"
            }:

                performance[key] = self.round_value(
                    value,
                    4
                )

            else:

                performance[key] = self.round_value(
                    value
                )

        response_types = list(

            queryset
            .values("response_type")
            .annotate(
                total=Count("id"),
                average_response_ms=Avg(
                    "total_response_ms"
                )
            )
            .order_by("response_type")

        )

        for row in response_types:

            row["average_response_ms"] = (
                self.round_value(
                    row["average_response_ms"]
                )
            )

        return Response({

            "status": "success",

            "performance": performance,

            "performance_by_response_type":
                response_types,

            "time_unit": "milliseconds"

        })


# =====================================================
# 4. Grounding and Citation Analytics API
# =====================================================

class AnalyticsGroundingView(BaseAnalyticsView):

    def get(self, request):

        queryset = self.get_queryset(request)

        metrics = queryset.aggregate(

            total_queries=Count("id"),

            total_answers=Count(
                "id",
                filter=Q(response_type="answer")
            ),

            evidence_bearing_answers=Count(
                "id",
                filter=Q(
                    response_type="answer",
                    verified_evidence_count__gt=0
                )
            ),

            total_verified_evidence=Sum(
                "verified_evidence_count"
            ),

            total_rejected_evidence=Sum(
                "rejected_evidence_count"
            ),

            semantic_support_verified=Count(
                "id",
                filter=Q(
                    semantic_support_verified=True
                )
            ),

            fallback_used=Count(
                "id",
                filter=Q(fallback_used=True)
            ),

            fallback_recovered=Count(
                "id",
                filter=Q(fallback_recovered=True)
            ),

            applicable_citations=Count(
                "id",
                filter=~Q(
                    citation_status="not_applicable"
                )
            ),

            valid_citations=Count(
                "id",
                filter=Q(citation_status="present")
            ),

            missing_citations=Count(
                "id",
                filter=Q(citation_status="missing")
            ),

            invalid_citations=Count(
                "id",
                filter=Q(citation_status="invalid")
            )

        )

        verified = (
            metrics["total_verified_evidence"] or 0
        )

        rejected = (
            metrics["total_rejected_evidence"] or 0
        )

        return Response({

            "status": "success",

            "grounding": {

                "total_queries":
                    metrics["total_queries"],

                "total_answers":
                    metrics["total_answers"],

                "evidence_bearing_answers":
                    metrics["evidence_bearing_answers"],

                "total_verified_evidence": verified,

                "total_rejected_evidence": rejected,

                "evidence_coverage_percentage":
                    self.percentage(
                        metrics["evidence_bearing_answers"],
                        metrics["total_answers"]
                    ),

                "semantic_support_verified":
                    metrics["semantic_support_verified"]

            },

            "fallback": {

                "fallback_used":
                    metrics["fallback_used"],

                "fallback_recovered":
                    metrics["fallback_recovered"],

                "fallback_without_recovery": (
                    metrics["fallback_used"]
                    - metrics["fallback_recovered"]
                ),

                "fallback_recovery_percentage":
                    self.percentage(
                        metrics["fallback_recovered"],
                        metrics["fallback_used"]
                    )

            },

            "citations": {

                "applicable_citations":
                    metrics["applicable_citations"],

                "valid_citations":
                    metrics["valid_citations"],

                "missing_citations":
                    metrics["missing_citations"],

                "invalid_citations":
                    metrics["invalid_citations"],

                "citation_compliance_percentage":
                    self.percentage(
                        metrics["valid_citations"],
                        metrics["applicable_citations"]
                    )

            },

            "grounding_distribution":
                self.distribution(
                    queryset,
                    "grounding_status"
                ),

            "citation_distribution":
                self.distribution(
                    queryset,
                    "citation_status"
                ),

            "response_mode_distribution":
                self.distribution(
                    queryset,
                    "response_mode"
                )

        })


# =====================================================
# 5. Daily Analytics Trends API
# =====================================================

class AnalyticsTrendsView(BaseAnalyticsView):

    def get(self, request):

        days = self.get_integer_parameter(
            request=request,
            name="days",
            default=7,
            minimum=1,
            maximum=90
        )

        today = timezone.localdate()

        start_date = today - timedelta(
            days=days - 1
        )

        queryset = self.get_queryset(request).filter(
            created_at__date__gte=start_date,
            created_at__date__lte=today
        )

        daily_records = (

            queryset

            .annotate(
                date=TruncDate("created_at")
            )

            .values("date")

            .annotate(

                total_queries=Count("id"),

                answers=Count(
                    "id",
                    filter=Q(response_type="answer")
                ),

                clarifications=Count(
                    "id",
                    filter=Q(
                        response_type="clarification"
                    )
                ),

                greetings=Count(
                    "id",
                    filter=Q(response_type="greeting")
                ),

                no_results=Count(
                    "id",
                    filter=Q(response_type="no_results")
                ),

                average_response_ms=Avg(
                    "total_response_ms"
                ),

                verified_evidence=Sum(
                    "verified_evidence_count"
                )

            )

            .order_by("date")

        )

        records_by_date = {
            row["date"]: row
            for row in daily_records
        }

        trends = []

        for offset in range(days):

            current_date = start_date + timedelta(
                days=offset
            )

            row = records_by_date.get(
                current_date,
                {}
            )

            trends.append({

                "date": current_date.isoformat(),

                "total_queries":
                    row.get("total_queries", 0),

                "answers":
                    row.get("answers", 0),

                "clarifications":
                    row.get("clarifications", 0),

                "greetings":
                    row.get("greetings", 0),

                "no_results":
                    row.get("no_results", 0),

                "average_response_ms":
                    self.round_value(
                        row.get("average_response_ms")
                    ),

                "verified_evidence":
                    row.get("verified_evidence") or 0

            })

        return Response({

            "status": "success",

            "days": days,

            "start_date": start_date.isoformat(),

            "end_date": today.isoformat(),

            "timezone":
                timezone.get_current_timezone_name(),

            "total_queries": sum(
                row["total_queries"]
                for row in trends
            ),

            "trends": trends

        })


# =====================================================
# 6. Recent Analytics Records API
# =====================================================

class AnalyticsRecentView(BaseAnalyticsView):

    def get(self, request):

        limit = self.get_integer_parameter(
            request=request,
            name="limit",
            default=10,
            minimum=1,
            maximum=100
        )

        queryset = self.get_queryset(request)

        total_records = queryset.count()

        recent_records = list(

            queryset

            .order_by("-created_at", "-id")

            .values(

                "id",
                "conversation_id",
                "document_id",
                "intent",
                "response_type",
                "requires_clarification",
                "clarification_reason",
                "retrieved_chunks",
                "average_similarity",
                "maximum_similarity",
                "total_response_ms",
                "retrieval_ms",
                "generation_ms",
                "query_resolution_ms",
                "grounding_status",
                "verified_evidence_count",
                "rejected_evidence_count",
                "available_sources",
                "response_mode",
                "fallback_used",
                "fallback_recovered",
                "citation_status",
                "has_inline_citations",
                "semantic_support_verified",
                "memory_messages_used",
                "created_at"

            )[:limit]

        )

        return Response({

            "status": "success",

            "total_records": total_records,

            "returned_records": len(recent_records),

            "limit": limit,

            "records": recent_records

        })


import logging
import math

from django.db import transaction

from analytics.models import QueryAnalytics
from conversations.models import Conversation
from documents.models import Document


logger = logging.getLogger(__name__)


class AnalyticsTracker:

    # ---------------------------------------------
    # 1. Allowed diagnostic fields
    # ---------------------------------------------

    PERFORMANCE_FIELDS = (
        "memory_loading_ms",
        "query_understanding_ms",
        "clarification_ms",
        "query_resolution_ms",
        "retrieval_ms",
        "generation_ms",
        "conversation_save_ms",
        "total_response_ms"
    )

    RETRIEVAL_FIELDS = (
        "similarity_threshold",
        "requested_top_k",
        "available_vectors",
        "candidates_requested",
        "candidates_retrieved",
        "filtered_by_similarity",
        "filtered_by_ownership",
        "filtered_invalid_content",
        "duplicates_removed",
        "returned_results",
        "retrieval_time_ms"
    )

    GROUNDING_FIELDS = (
        "grounding_status",
        "output_format_valid",
        "available_sources",
        "verified_evidence_count",
        "rejected_evidence_count",
        "fallback_used",
        "model_reports_sufficient",
        "semantic_support_verified",
        "response_mode",
        "original_grounding_status"
    )

    CITATION_FIELDS = (
        "status",
        "available_sources",
        "has_inline_citations",
        "cited_source_numbers",
        "invalid_source_numbers"
    )

    # ---------------------------------------------
    # 2. Validate numeric values
    # ---------------------------------------------

    def safe_float(
        self,
        value,
        default=0.0,
        minimum=0.0,
        maximum=None
    ):

        if isinstance(value, bool):
            return default

        try:
            number = float(value)

        except (ValueError, TypeError, OverflowError):
            return default

        if not math.isfinite(number):
            return default

        if number < minimum:
            return default

        if maximum is not None and number > maximum:
            return default

        return number

    def safe_int(self, value, default=0):

        number = self.safe_float(
            value,
            default=None,
            maximum=2147483647
        )

        if number is None:
            return default

        if not number.is_integer():
            return default

        return int(number)

    def safe_bool(self, value):

        return value is True

    def safe_text(
        self,
        value,
        default="unknown",
        max_length=60
    ):

        if not isinstance(value, str):
            return default

        value = value.strip()

        if not value:
            return default

        return value[:max_length]

    # ---------------------------------------------
    # 3. Sanitize diagnostic dictionaries
    # ---------------------------------------------

    def sanitize_diagnostics(
        self,
        diagnostics,
        allowed_fields
    ):

        if not isinstance(diagnostics, dict):
            return {}

        sanitized = {}

        for field in allowed_fields:

            if field not in diagnostics:
                continue

            value = diagnostics[field]

            if value is None:
                sanitized[field] = None

            elif isinstance(value, bool):
                sanitized[field] = value

            elif isinstance(value, str):
                sanitized[field] = value[:100]

            elif isinstance(value, (int, float)):

                number = self.safe_float(
                    value,
                    default=None
                )

                if number is not None:
                    sanitized[field] = number

            elif isinstance(value, list):

                sanitized[field] = [
                    item
                    for item in value[:100]
                    if isinstance(item, int)
                    and not isinstance(item, bool)
                    and 0 <= item <= 2147483647
                ]

        return sanitized

    # ---------------------------------------------
    # 4. Calculate source similarity statistics
    # ---------------------------------------------

    def calculate_similarity(self, sources):

        scores = []

        if not isinstance(sources, list):

            return {
                "average_similarity": None,
                "maximum_similarity": None
            }

        for source in sources:

            if not isinstance(source, dict):
                continue

            score = self.safe_float(
                source.get("similarity"),
                default=None,
                minimum=0.0,
                maximum=1.0
            )

            if score is not None:
                scores.append(score)

        if not scores:

            return {
                "average_similarity": None,
                "maximum_similarity": None
            }

        return {
            "average_similarity": round(
                sum(scores) / len(scores),
                4
            ),
            "maximum_similarity": round(
                max(scores),
                4
            )
        }

    # ---------------------------------------------
    # 5. Validate user ownership
    # ---------------------------------------------

    def validate_ownership(
        self,
        user,
        conversation=None,
        document_id=None
    ):

        if (
            user is None
            or not getattr(user, "is_authenticated", False)
            or user.pk is None
        ):

            raise ValueError(
                "An authenticated user is required."
            )

        if conversation is not None:

            if not Conversation.objects.filter(
                id=conversation.pk,
                user_id=user.pk
            ).exists():

                raise ValueError(
                    "Conversation ownership validation failed."
                )

        if document_id is not None:

            if not Document.objects.filter(
                id=document_id,
                owner_id=user.pk,
                status="completed"
            ).exists():

                raise ValueError(
                    "Document ownership validation failed."
                )

    # ---------------------------------------------
    # 6. Create analytics record
    # ---------------------------------------------

    def track_query(
        self,
        user,
        conversation=None,
        document_id=None,
        intent="general",
        response_type="answer",
        requires_clarification=False,
        clarification_reason=None,
        retrieved_chunks=0,
        sources=None,
        memory_messages_used=0,
        performance=None,
        retrieval_diagnostics=None,
        grounding_diagnostics=None,
        citation_status=None
    ):

        try:

            # Validate authenticated user and ownership.

            self.validate_ownership(
                user=user,
                conversation=conversation,
                document_id=document_id
            )

            # Sanitize diagnostic dictionaries.

            performance = self.sanitize_diagnostics(
                performance,
                self.PERFORMANCE_FIELDS
            )

            retrieval = self.sanitize_diagnostics(
                retrieval_diagnostics,
                self.RETRIEVAL_FIELDS
            )

            grounding = self.sanitize_diagnostics(
                grounding_diagnostics,
                self.GROUNDING_FIELDS
            )

            citations = self.sanitize_diagnostics(
                citation_status,
                self.CITATION_FIELDS
            )

            # Calculate similarity statistics.

            similarity = self.calculate_similarity(
                sources
            )

            # Determine grounding status.

            grounding_status = self.safe_text(
                grounding.get("grounding_status"),
                default="unavailable"
            )

            verified_evidence_count = self.safe_int(
                grounding.get("verified_evidence_count")
            )

            # Distinguish successful recovery from
            # general fallback behaviour.

            fallback_recovered = (
                grounding_status
                == "fallback_verified_excerpts"
                and verified_evidence_count > 0
            )

            # Create the analytics record.

            with transaction.atomic():

                record = QueryAnalytics.objects.create(

                    user=user,

                    conversation=conversation,

                    document_id=document_id,

                    intent=self.safe_text(
                        intent,
                        default="general",
                        max_length=50
                    ),

                    response_type=self.safe_text(
                        response_type,
                        default="unknown",
                        max_length=50
                    ),

                    requires_clarification=self.safe_bool(
                        requires_clarification
                    ),

                    clarification_reason=self.safe_text(
                        clarification_reason,
                        default=None,
                        max_length=100
                    ),

                    retrieved_chunks=self.safe_int(
                        retrieved_chunks
                    ),

                    average_similarity=similarity[
                        "average_similarity"
                    ],

                    maximum_similarity=similarity[
                        "maximum_similarity"
                    ],

                    total_response_ms=self.safe_float(
                        performance.get("total_response_ms")
                    ),

                    retrieval_ms=self.safe_float(
                        performance.get("retrieval_ms")
                    ),

                    generation_ms=self.safe_float(
                        performance.get("generation_ms")
                    ),

                    query_resolution_ms=self.safe_float(
                        performance.get("query_resolution_ms")
                    ),

                    grounding_status=grounding_status,

                    verified_evidence_count=(
                        verified_evidence_count
                    ),

                    rejected_evidence_count=self.safe_int(
                        grounding.get(
                            "rejected_evidence_count"
                        )
                    ),

                    available_sources=self.safe_int(
                        grounding.get("available_sources")
                    ),

                    response_mode=self.safe_text(
                        grounding.get("response_mode"),
                        default="none"
                    ),

                    semantic_support_verified=self.safe_bool(
                        grounding.get(
                            "semantic_support_verified"
                        )
                    ),

                    fallback_used=self.safe_bool(
                        grounding.get("fallback_used")
                    ),

                    fallback_recovered=fallback_recovered,

                    citation_status=self.safe_text(
                        citations.get("status"),
                        default="not_applicable",
                        max_length=30
                    ),

                    has_inline_citations=self.safe_bool(
                        citations.get("has_inline_citations")
                    ),

                    memory_messages_used=self.safe_int(
                        memory_messages_used
                    ),

                    performance_details=performance,

                    retrieval_details=retrieval,

                    grounding_details=grounding,

                    citation_details=citations

                )

            logger.info(
                "Analytics record created: "
                "id=%s user_id=%s response_type=%s",
                record.id,
                user.pk,
                record.response_type
            )

            return record

        except Exception:

            logger.exception(
                "Failed to record query analytics."
            )

            # Analytics failure should not interrupt
            # the main AI query resolution pipeline.

            return None


# Reusable service instance.

analytics_tracker = AnalyticsTracker()

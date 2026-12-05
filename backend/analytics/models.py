from django.db import models

# Create your models here.

import uuid

from django.conf import settings
from django.db import models
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator
)


class QueryAnalytics(models.Model):

    # ---------------------------------------------
    # 1. Primary key
    # ---------------------------------------------

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # ---------------------------------------------
    # 2. Relationships
    # ---------------------------------------------

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="query_analytics"
    )

    conversation = models.ForeignKey(
        "conversations.Conversation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="query_analytics"
    )

    document = models.ForeignKey(
        "documents.Document",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="query_analytics"
    )

    # ---------------------------------------------
    # 3. Query understanding metrics
    # ---------------------------------------------

    intent = models.CharField(
        max_length=50,
        default="general"
    )

    response_type = models.CharField(
        max_length=50,
        default="answer"
    )

    requires_clarification = models.BooleanField(
        default=False
    )

    clarification_reason = models.CharField(
        max_length=100,
        null=True,
        blank=True
    )

    # ---------------------------------------------
    # 4. Retrieval metrics
    # ---------------------------------------------

    retrieved_chunks = models.PositiveIntegerField(
        default=0
    )

    average_similarity = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(1.0)
        ]
    )

    maximum_similarity = models.FloatField(
        null=True,
        blank=True,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(1.0)
        ]
    )

    # ---------------------------------------------
    # 5. Performance metrics (milliseconds)
    # ---------------------------------------------

    total_response_ms = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0)]
    )

    retrieval_ms = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0)]
    )

    generation_ms = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0)]
    )

    query_resolution_ms = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0)]
    )

    # ---------------------------------------------
    # 6. Grounding metrics
    # ---------------------------------------------

    grounding_status = models.CharField(
        max_length=60,
        default="not_applicable"
    )

    verified_evidence_count = (
        models.PositiveIntegerField(default=0)
    )

    rejected_evidence_count = (
        models.PositiveIntegerField(default=0)
    )

    available_sources = models.PositiveIntegerField(
        default=0
    )

    response_mode = models.CharField(
        max_length=60,
        default="none"
    )

    semantic_support_verified = models.BooleanField(
        default=False
    )

    # ---------------------------------------------
    # 7. Fallback metrics
    # ---------------------------------------------

    fallback_used = models.BooleanField(
        default=False
    )

    fallback_recovered = models.BooleanField(
        default=False
    )

    # ---------------------------------------------
    # 8. Citation metrics
    # ---------------------------------------------

    citation_status = models.CharField(
        max_length=30,
        default="not_applicable"
    )

    has_inline_citations = models.BooleanField(
        default=False
    )

    # ---------------------------------------------
    # 9. Conversation memory metrics
    # ---------------------------------------------

    memory_messages_used = (
        models.PositiveIntegerField(default=0)
    )

    # ---------------------------------------------
    # 10. Detailed diagnostics
    # ---------------------------------------------

    performance_details = models.JSONField(
        default=dict,
        blank=True
    )

    retrieval_details = models.JSONField(
        default=dict,
        blank=True
    )

    grounding_details = models.JSONField(
        default=dict,
        blank=True
    )

    citation_details = models.JSONField(
        default=dict,
        blank=True
    )

    # ---------------------------------------------
    # 11. Timestamp
    # ---------------------------------------------

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    # ---------------------------------------------
    # 12. Model configuration
    # ---------------------------------------------

    class Meta:

        ordering = ["-created_at"]

        verbose_name = "Query Analytics"

        verbose_name_plural = "Query Analytics"

        indexes = [

            models.Index(
                fields=["user", "-created_at"],
                name="qa_user_created_idx"
            ),

            models.Index(
                fields=["user", "response_type"],
                name="qa_user_response_idx"
            ),

            models.Index(
                fields=["user", "grounding_status"],
                name="qa_user_grounding_idx"
            ),

        ]

    def __str__(self):

        return (
            f"{self.user_id} | "
            f"{self.intent} | "
            f"{self.response_type} | "
            f"{self.created_at}"
        )

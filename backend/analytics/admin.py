
from django.contrib import admin

from .models import QueryAnalytics


@admin.register(QueryAnalytics)
class QueryAnalyticsAdmin(admin.ModelAdmin):

    list_display = (

        "user",
        "intent",
        "response_type",
        "grounding_status",
        "retrieved_chunks",
        "verified_evidence_count",
        "fallback_recovered",
        "total_response_ms",
        "created_at"

    )

    list_filter = (

        "intent",
        "response_type",
        "grounding_status",
        "citation_status",
        "fallback_recovered",
        "created_at"

    )

    search_fields = (

        "user__username",
        "intent",
        "response_type",
        "grounding_status"

    )

    readonly_fields = tuple(
        field.name
        for field in QueryAnalytics._meta.fields
    )

    ordering = ("-created_at",)

    list_per_page = 25

    date_hierarchy = "created_at"

    def has_add_permission(self, request):

        return False

    def has_change_permission(
        self,
        request,
        obj=None
    ):

        return False

    def has_delete_permission(
        self,
        request,
        obj=None
    ):

        return False

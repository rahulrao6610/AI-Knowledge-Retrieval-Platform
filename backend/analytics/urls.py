
from django.urls import path

from analytics.views import (
    AnalyticsSummaryView,
    AnalyticsPerformanceView,
    AnalyticsGroundingView,
    AnalyticsTrendsView,
    AnalyticsRecentView
)


app_name = "analytics"


urlpatterns = [

    path(
        "summary/",
        AnalyticsSummaryView.as_view(),
        name="summary"
    ),

    path(
        "performance/",
        AnalyticsPerformanceView.as_view(),
        name="performance"
    ),

    path(
        "grounding/",
        AnalyticsGroundingView.as_view(),
        name="grounding"
    ),

    path(
        "trends/",
        AnalyticsTrendsView.as_view(),
        name="trends"
    ),

    path(
        "recent/",
        AnalyticsRecentView.as_view(),
        name="recent"
    )

]

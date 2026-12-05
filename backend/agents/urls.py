from django.urls import path
from agents.views import AskAgentView

urlpatterns = [
    path("ask/", AskAgentView.as_view(), name="ask_agent"),
]
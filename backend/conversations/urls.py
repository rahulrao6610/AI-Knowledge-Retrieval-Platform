from django.urls import path

from conversations.views import (
    ConversationListCreateView,
    ConversationDetailView,
    ConversationMessageCreateView
)


urlpatterns = [

    path(
        "",
        ConversationListCreateView.as_view(),
        name="conversation-list-create"
    ),

    path(
        "<uuid:conversation_id>/",
        ConversationDetailView.as_view(),
        name="conversation-detail"
    ),

    path(
        "<uuid:conversation_id>/messages/",
        ConversationMessageCreateView.as_view(),
        name="conversation-message-create"
    ),
]
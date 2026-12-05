
from django.urls import path

from documents.views import (
    DocumentUploadView,
    RetrievalView
)


urlpatterns = [

    path(
        "",
        DocumentUploadView.as_view(),
        name="document_upload"
    ),

    path(
        "retrieve/",
        RetrievalView.as_view(),
        name="document_retrieval"
    ),

]

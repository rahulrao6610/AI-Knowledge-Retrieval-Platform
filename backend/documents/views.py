from config.throttles import (
    GeneralUserThrottle,
    DocumentUploadThrottle,
    RetrievalThrottle,
)
from collections.abc import Mapping
from uuid import UUID
from documents.services.file_validator import (
    validate_file_content
)
import logging
from pathlib import Path

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from documents.models import Document
from documents.serializers import DocumentSerializer
from documents.services.ingestion import process_document
from documents.services.retriever import retrieval_agent

logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv"
}

MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB
MAX_QUERY_LENGTH = 1500

class DocumentUploadView(APIView):

    permission_classes = [IsAuthenticated]
    throttle_classes = [
        GeneralUserThrottle,
        DocumentUploadThrottle,
    ]
    parser_classes = [
        MultiPartParser,
        FormParser
    ]

    def get(self, request):

        # Return only documents belonging to the logged-in user
        documents = Document.objects.filter(
            owner=request.user
        ).order_by("-uploaded_at")

        serializer = DocumentSerializer(
            documents,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):

        uploaded_file = request.FILES.get("file")

        if not uploaded_file:
            return Response(
                {"error": "Please select a document."},
                status=status.HTTP_400_BAD_REQUEST
            )

        extension = Path(uploaded_file.name).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            return Response(
                {"error": "Unsupported document format."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if uploaded_file.size > MAX_FILE_SIZE:
            return Response(
                {"error": "Maximum file size is 25 MB."},
                status=status.HTTP_400_BAD_REQUEST
            )
                # Validate actual file content
        try:

            validate_file_content(uploaded_file)

        except ValueError as error:

            return Response(
                {
                    "error": str(error)
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        except Exception:

            logger.exception(
                "File content validation failed"
            )

            return Response(
                {
                    "error": "Unable to validate the uploaded file."
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        # Assign ownership automatically
        document = Document.objects.create(
            owner=request.user,
            title=Path(uploaded_file.name).stem,
            file=uploaded_file,
            file_type=extension.lstrip("."),
            file_size=uploaded_file.size,
            status="uploaded"
        )

        try:

            result = process_document(document.id)

            document.refresh_from_db()

            serializer = DocumentSerializer(document)

            return Response(
                {
                    "message": "Document uploaded and indexed successfully.",
                    "document": serializer.data,
                    "ingestion": result
                },
                status=status.HTTP_201_CREATED
            )

        except Exception:

            logger.exception(
                "Document processing failed"
            )

            document.refresh_from_db()

            return Response(
                {
                    "error": (
                        "Document processing failed. "
                        "Please ensure the file is valid "
                        "and contains readable text."
                    ),
                    "document": DocumentSerializer(
                        document
                    ).data
                },
                status=status.HTTP_422_UNPROCESSABLE_ENTITY
            )



class RetrievalView(APIView):

    permission_classes = [IsAuthenticated]
    throttle_classes = [
        GeneralUserThrottle,
        DocumentUploadThrottle,
    ]
    def post(self, request):

        # 1. Validate request structure
        if not isinstance(request.data, Mapping):

            return Response(
                {
                    "error": "Request body must be an object."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        query = request.data.get("query", "")
        top_k = request.data.get("top_k", 5)
        document_id = request.data.get("document_id")

        # 2. Validate query type
        if not isinstance(query, str):

            return Response(
                {"error": "Query must be a string."},
                status=status.HTTP_400_BAD_REQUEST
            )

        query = query.strip()

        # 3. Validate empty query
        if not query:

            return Response(
                {"error": "Query cannot be empty."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 4. Validate query length
        if len(query) > MAX_QUERY_LENGTH:

            return Response(
                {
                    "error": (
                        "Query must not exceed "
                        "1500 characters."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # 5. Validate top_k
        try:

            if isinstance(top_k, bool):

                raise ValueError

            if not isinstance(top_k, (int, str)):

                raise ValueError

            top_k = int(top_k)

            if not 1 <= top_k <= 10:

                raise ValueError

        except (ValueError, TypeError):

            return Response(
                {
                    "error": (
                        "top_k must be an integer "
                        "between 1 and 10."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # 6. Validate document UUID
        if document_id is not None and document_id != "":

            try:

                if not isinstance(document_id, str):

                    raise ValueError

                document_id = str(UUID(document_id))

            except (ValueError, TypeError):

                return Response(
                    {"error": "Invalid document ID."},
                    status=status.HTTP_400_BAD_REQUEST
                )

        else:

            document_id = None

        try:

            # 7. Verify document ownership
            if document_id is not None:

                if not Document.objects.filter(
                    id=document_id,
                    owner=request.user,
                    status="completed"
                ).exists():

                    return Response(
                        {
                            "error": (
                                "Document not found "
                                "or not ready."
                            )
                        },
                        status=status.HTTP_404_NOT_FOUND
                    )

            # 8. Perform semantic retrieval
            result = retrieval_agent.retrieve(
                query=query,
                top_k=top_k,
                user_id=request.user.id,
                document_id=document_id
            )

            return Response(
                result,
                status=status.HTTP_200_OK
            )

        except Exception:

            logger.exception(
                "Document retrieval failed"
            )

            return Response(
                {
                    "error": (
                        "An internal retrieval "
                        "error occurred."
                    )
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

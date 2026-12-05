
from collections.abc import Mapping

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from conversations.models import Conversation

from conversations.serializers import (
    ConversationSerializer,
    ConversationMessageSerializer
)

from conversations.services.memory import conversation_memory


MAX_TITLE_LENGTH = 255
MAX_MESSAGE_LENGTH = 1500


class ConversationListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        conversations = Conversation.objects.filter(
            user=request.user
        ).order_by("-updated_at")

        serializer = ConversationSerializer(
            conversations,
            many=True
        )

        return Response(serializer.data)

    def post(self, request):

        # Validate request structure
        if not isinstance(request.data, Mapping):

            return Response(
                {
                    "error": "Request body must be an object."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        title = request.data.get(
            "title",
            "New Conversation"
        )

        # Validate title type
        if not isinstance(title, str):

            return Response(
                {
                    "error": "Conversation title must be a string."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        title = title.strip()

        # Use default title for blank input
        if not title:

            title = "New Conversation"

        # Validate title length
        if len(title) > MAX_TITLE_LENGTH:

            return Response(
                {
                    "error": (
                        "Conversation title cannot exceed "
                        "255 characters."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Create conversation through memory service
        conversation = conversation_memory.create_conversation(
            user=request.user,
            title=title
        )

        serializer = ConversationSerializer(
            conversation
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )


class ConversationDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, conversation_id):

        try:

            conversation = conversation_memory.get_conversation(
                user=request.user,
                conversation_id=conversation_id
            )

        except Conversation.DoesNotExist:

            return Response(
                {
                    "error": "Conversation not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ConversationSerializer(
            conversation
        )

        return Response(serializer.data)


class ConversationMessageCreateView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request, conversation_id):

        # Verify conversation ownership
        try:

            conversation_memory.get_conversation(
                user=request.user,
                conversation_id=conversation_id
            )

        except Conversation.DoesNotExist:

            return Response(
                {
                    "error": "Conversation not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        # Validate request structure
        if not isinstance(request.data, Mapping):

            return Response(
                {
                    "error": "Request body must be an object."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        role = request.data.get("role")
        content = request.data.get("content")

        # External clients can create user messages only
        if role != "user":

            return Response(
                {
                    "error": (
                        "Only user messages can be submitted "
                        "through this endpoint."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate content type
        if not isinstance(content, str):

            return Response(
                {
                    "error": "Message content must be a string."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        content = content.strip()

        # Validate empty messages
        if not content:

            return Response(
                {
                    "error": "Message content cannot be empty."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate message length
        if len(content) > MAX_MESSAGE_LENGTH:

            return Response(
                {
                    "error": (
                        "Message content cannot exceed "
                        "1500 characters."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Save through the internal memory service
        try:

            message = conversation_memory.save_message(
                user=request.user,
                conversation_id=conversation_id,
                role="user",
                content=content
            )

        except Conversation.DoesNotExist:

            return Response(
                {
                    "error": "Conversation not found."
                },
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ConversationMessageSerializer(
            message
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED
        )

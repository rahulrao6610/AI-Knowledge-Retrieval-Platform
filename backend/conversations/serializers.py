from rest_framework import serializers

from conversations.models import (
    Conversation,
    ConversationMessage
)


class ConversationMessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ConversationMessage
        fields = [
            "id",
            "role",
            "content",
            "created_at",
        ]


class ConversationSerializer(serializers.ModelSerializer):

    messages = ConversationMessageSerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Conversation
        fields = [
            "id",
            "title",
            "created_at",
            "updated_at",
            "messages",
        ]
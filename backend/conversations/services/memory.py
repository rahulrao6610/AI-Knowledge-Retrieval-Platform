from django.db import transaction

from conversations.models import (
    Conversation,
    ConversationMessage
)


class ConversationMemoryService:

    def create_conversation(self, user, title=None):

        return Conversation.objects.create(
            user=user,
            title=(title or "New Conversation")[:255]
        )

    def get_conversation(self, user, conversation_id):

        return Conversation.objects.get(
            id=conversation_id,
            user=user
        )

    def save_message(
        self,
        user,
        conversation_id,
        role,
        content
    ):

        if role not in ["user", "assistant"]:
            raise ValueError("Invalid message role.")

        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message cannot be empty.")

        conversation = self.get_conversation(
            user,
            conversation_id
        )

        with transaction.atomic():

            message = ConversationMessage.objects.create(
                conversation=conversation,
                role=role,
                content=content.strip()
            )

            conversation.save(
                update_fields=["updated_at"]
            )

        return message

    def get_recent_messages(
        self,
        user,
        conversation_id,
        limit=6
    ):

        conversation = self.get_conversation(
            user,
            conversation_id
        )

        limit = max(1, min(int(limit), 20))

        messages = list(
            conversation.messages.order_by(
                "-created_at", "-id"
            )[:limit]
        )

        messages.reverse()

        return [
            {
                "role": message.role,
                "content": message.content
            }
            for message in messages
        ]

    def get_conversation_history(
        self,
        user,
        conversation_id
    ):

        conversation = self.get_conversation(
            user,
            conversation_id
        )

        return [
            {
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at.isoformat()
            }
            for message in conversation.messages.all()
        ]

    def save_exchange(
        self,
        user,
        conversation_id,
        query,
        answer
    ):

        with transaction.atomic():

            self.save_message(
                user,
                conversation_id,
                "user",
                query
            )

            self.save_message(
                user,
                conversation_id,
                "assistant",
                answer
            )


conversation_memory = ConversationMemoryService()
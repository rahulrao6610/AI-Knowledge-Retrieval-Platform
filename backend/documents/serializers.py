from rest_framework import serializers

from documents.models import Document


class DocumentSerializer(serializers.ModelSerializer):

    error_message = serializers.SerializerMethodField()

    class Meta:

        model = Document

        fields = [
            "id",
            "title",
            "file_type",
            "file_size",
            "status",
            "chunk_count",
            "uploaded_at",
            "processed_at",
            "error_message"
        ]

        read_only_fields = fields

    def get_error_message(self, obj):

        if obj.status == "failed":

            return (
                "Document processing failed. "
                "Please ensure the file is valid "
                "and contains readable text."
            )

        return ""
import uuid
from django.db import models


class Document(models.Model):

    STATUS_CHOICES = [
        ("uploaded", "Uploaded"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    title = models.CharField(max_length=255)

    owner = models.ForeignKey(
    "auth.User",
    on_delete=models.CASCADE,
    related_name="documents",
    null=True,
    blank=True
    )

    file = models.FileField(
        upload_to="documents/"
    )

    file_type = models.CharField(max_length=20)

    file_size = models.PositiveBigIntegerField(default=0)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="uploaded"
    )

    chunk_count = models.PositiveIntegerField(default=0)

    error_message = models.TextField(blank=True)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    processed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return self.title


class DocumentChunk(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name="chunks"
    )

    chunk_index = models.PositiveIntegerField()

    content = models.TextField()

    page_number = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    vector_id = models.CharField(
        max_length=100,
        unique=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["document", "chunk_index"]

        constraints = [
            models.UniqueConstraint(
                fields=["document", "chunk_index"],
                name="unique_document_chunk_index"
            )
        ]

    def __str__(self):
        return (
            f"{self.document.title} - "
            f"Chunk {self.chunk_index}"
        )

from django.contrib import admin

# Register your models here.

from django.contrib import admin

from documents.models import Document, DocumentChunk


class DocumentChunkInline(admin.TabularInline):

    model = DocumentChunk
    extra = 0
    readonly_fields = [
        "chunk_index",
        "content",
        "page_number",
        "vector_id"
    ]

    can_delete = False


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):

    list_display = [
        "title",
        "file_type",
        "status",
        "chunk_count",
        "uploaded_at"
    ]

    list_filter = [
        "status",
        "file_type"
    ]

    search_fields = ["title"]

    inlines = [DocumentChunkInline]


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):

    list_display = [
        "document",
        "chunk_index",
        "page_number"
    ]

    search_fields = [
        "document__title",
        "content"
    ]

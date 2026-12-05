
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from documents.models import DocumentChunk
from documents.services.vector_store import get_collection

collection = get_collection()

chunks = DocumentChunk.objects.select_related(
    "document",
    "document__owner"
).all()

updated_count = 0
skipped_count = 0

for chunk in chunks:
    if chunk.document.owner_id is None:
        print("Skipping:", chunk.document.title)
        skipped_count += 1
        continue

    metadata = {
        "document_id": str(chunk.document_id),
        "user_id": str(chunk.document.owner_id),
        "chunk_id": str(chunk.id),
        "chunk_index": chunk.chunk_index,
        "source": chunk.document.title,
        "page_number": (
            chunk.page_number
            if chunk.page_number is not None
            else -1
        )
    }

    collection.update(
        ids=[chunk.vector_id],
        metadatas=[metadata]
    )

    updated_count += 1
    print("Updated:", chunk.document.title)

print("\nMetadata update completed.")
print("Total updated:", updated_count)
print("Total skipped:", skipped_count)

# Verify user IDs
data = collection.get(include=["metadatas"])

print("\nChromaDB metadata verification:")
for metadata in data["metadatas"]:
    print(metadata)

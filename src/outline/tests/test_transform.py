"""Unit tests for OutlineWorker.transform_document."""

from outline.worker import OutlineWorker
from shared import doc_hash


def _raw(text: str = "# Hello\nBody.", **overrides) -> dict:
    base = {
        "id": "doc-123",
        "title": "Greetings",
        "collectionId": "col-abc",
        "updatedAt": "2026-04-21T10:00:00Z",
        "text": text,
    }
    base.update(overrides)
    return base


def test_transform_populates_required_metadata():
    worker = OutlineWorker()
    doc = worker.transform_document(_raw())

    assert doc is not None
    assert doc.doc_id == "doc-123"
    meta = doc.metadata
    assert meta["title"] == "Greetings"
    assert meta["source"] == "outline"
    assert meta["source_id"] == "doc-123"
    assert meta["collection_id"] == "col-abc"
    assert meta["updated_at"] == "2026-04-21T10:00:00Z"
    assert meta["namespace"] == "test-instance-uuid"
    assert meta["content_hash"] == doc_hash("# Hello\nBody.")


def test_transform_content_hash_is_deterministic():
    worker = OutlineWorker()
    a = worker.transform_document(_raw(text="same body"))
    b = worker.transform_document(_raw(text="same body"))
    c = worker.transform_document(_raw(text="different body"))

    assert a.metadata["content_hash"] == b.metadata["content_hash"]
    assert a.metadata["content_hash"] != c.metadata["content_hash"]


def test_transform_empty_text_returns_none():
    worker = OutlineWorker()
    assert worker.transform_document(_raw(text="")) is None
    assert worker.transform_document(_raw(text="   \n\t")) is None


def test_transform_missing_text_returns_none():
    worker = OutlineWorker()
    raw = _raw()
    del raw["text"]
    assert worker.transform_document(raw) is None

"""Shared test env setup for the outline worker tests."""

import os

os.environ.setdefault("OUTLINE_API_URL", "http://outline.test")
os.environ.setdefault("OUTLINE_API_TOKEN", "test-token")
os.environ.setdefault("PGVECTOR_URL", "postgres://test:test@localhost:5432/test")
os.environ.setdefault("INDEX_NAMESPACE", "test-instance-uuid")

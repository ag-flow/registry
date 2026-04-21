"""Small utilities shared across workers."""

import hashlib
import os


def doc_hash(text: str) -> str:
    """Truncated SHA-256 of the document text — used for change detection."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def env_int(name: str, default: int) -> int:
    return int(os.environ.get(name, str(default)))


def env_str(name: str, default: str) -> str:
    return os.environ.get(name, default)

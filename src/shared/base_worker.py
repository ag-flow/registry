"""BaseWorker — common sync loop shared by every rag-worker image.

Subclasses implement three hooks:
- wait_until_ready(): block until the source system's API responds.
- fetch_documents(): return the raw document list from the source API.
- transform_document(raw): convert one raw record to a LlamaIndex Document,
  or return None to skip it (e.g. empty body).
"""

from __future__ import annotations

import os
import time
from abc import ABC, abstractmethod
from typing import Iterable

from llama_index.core import Document, Settings, StorageContext, VectorStoreIndex
from llama_index.core.node_parser import SentenceSplitter

from .embedding import build_embedding, embed_dim_for
from .logging import setup_logger
from .pgvector_store import build_store, table_name_for
from .utils import env_int, env_str


READY_RETRIES = 30
READY_RETRY_DELAY = 10


class BaseWorker(ABC):
    source_name: str = "base"

    def __init__(self) -> None:
        self.pgvector_url = os.environ["PGVECTOR_URL"]
        self.namespace = env_str("INDEX_NAMESPACE", "default")
        self.embedding_model = env_str("EMBEDDING_MODEL", "bge-m3")
        self.embedding_endpoint = env_str(
            "EMBEDDING_ENDPOINT", "http://host.docker.internal:11434"
        )
        self.sync_interval = env_int("SYNC_INTERVAL_SECONDS", 300)
        self.chunk_size = env_int("CHUNK_SIZE", 512)
        self.chunk_overlap = env_int("CHUNK_OVERLAP", 64)
        self.table_name = table_name_for(self.namespace)
        self.log = setup_logger(f"rag-worker-{self.source_name}")

    @abstractmethod
    def wait_until_ready(self) -> None:
        """Block until the source API is reachable. Raise on permanent failure."""

    @abstractmethod
    def fetch_documents(self) -> Iterable[dict]:
        """Return all documents from the source API."""

    @abstractmethod
    def transform_document(self, raw: dict) -> Document | None:
        """Convert a raw source record to a Document, or None to skip."""

    def retry_until_ready(self) -> None:
        for attempt in range(1, READY_RETRIES + 1):
            try:
                self.wait_until_ready()
                self.log.info("%s API is reachable", self.source_name)
                return
            except Exception as e:
                self.log.warning(
                    "%s not ready (attempt %d/%d): %s",
                    self.source_name, attempt, READY_RETRIES, e,
                )
                time.sleep(READY_RETRY_DELAY)
        raise RuntimeError(
            f"{self.source_name} API unreachable after {READY_RETRIES} attempts"
        )

    def sync_once(self) -> None:
        self.log.info("Starting sync — namespace=%s", self.namespace)
        start = time.time()

        raws = list(self.fetch_documents())
        self.log.info("Fetched %d documents", len(raws))
        if not raws:
            return

        docs: list[Document] = []
        for raw in raws:
            doc = self.transform_document(raw)
            if doc is not None:
                docs.append(doc)
        self.log.info("Converted %d non-empty documents", len(docs))
        if not docs:
            return

        Settings.embed_model = build_embedding(self.embedding_model, self.embedding_endpoint)
        Settings.chunk_size = self.chunk_size
        Settings.chunk_overlap = self.chunk_overlap

        vector_store = build_store(
            self.pgvector_url, self.namespace, embed_dim_for(self.embedding_model)
        )
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        node_parser = SentenceSplitter(
            chunk_size=self.chunk_size, chunk_overlap=self.chunk_overlap
        )

        VectorStoreIndex.from_documents(
            docs,
            storage_context=storage_context,
            transformations=[node_parser],
            show_progress=True,
        )

        elapsed = time.time() - start
        self.log.info("Sync complete — %d docs indexed in %.1fs", len(docs), elapsed)

    def run(self) -> None:
        safe_url = (
            self.pgvector_url.split("@", 1)[1]
            if "@" in self.pgvector_url
            else self.pgvector_url
        )
        self.log.info("=" * 60)
        self.log.info("rag-worker-%s starting", self.source_name)
        self.log.info("  pgvector:  %s", safe_url)
        self.log.info("  Namespace: %s", self.namespace)
        self.log.info("  Embedding: %s @ %s", self.embedding_model, self.embedding_endpoint)
        self.log.info("  Interval:  %ss", self.sync_interval)
        self.log.info("  Table:     %s", self.table_name)
        self.log.info("=" * 60)

        self.retry_until_ready()

        while True:
            try:
                self.sync_once()
            except Exception as e:
                self.log.error("Sync failed: %s", e, exc_info=True)
            self.log.info("Next sync in %ss", self.sync_interval)
            time.sleep(self.sync_interval)

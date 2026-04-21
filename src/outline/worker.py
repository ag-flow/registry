"""rag-worker-outline — Outline wiki → pgvector via LlamaIndex."""

from __future__ import annotations

import os
from typing import Optional

import requests
from llama_index.core import Document

from shared import BaseWorker, doc_hash


class OutlineWorker(BaseWorker):
    source_name = "outline"

    def __init__(self) -> None:
        super().__init__()
        self.api_url = os.environ["OUTLINE_API_URL"]
        self.api_token = os.environ["OUTLINE_API_TOKEN"]

    def _api(self, endpoint: str, payload: Optional[dict] = None) -> dict:
        url = f"{self.api_url}/api/{endpoint}"
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }
        resp = requests.post(url, json=payload or {}, headers=headers, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def wait_until_ready(self) -> None:
        self._api("auth.info")

    def fetch_documents(self) -> list[dict]:
        documents: list[dict] = []
        offset = 0
        limit = 25
        while True:
            result = self._api("documents.list", {"offset": offset, "limit": limit})
            data = result.get("data", [])
            if not data:
                break
            documents.extend(data)
            offset += limit
            total = result.get("pagination", {}).get("total", 0)
            if offset >= total:
                break
        return documents

    def transform_document(self, raw: dict) -> Document | None:
        text = raw.get("text") or ""
        if not text.strip():
            return None
        doc_id = raw["id"]
        return Document(
            text=text,
            metadata={
                "title": raw.get("title", "Untitled"),
                "source": "outline",
                "source_id": doc_id,
                "collection_id": raw.get("collectionId", ""),
                "updated_at": raw.get("updatedAt", ""),
                "content_hash": doc_hash(text),
                "namespace": self.namespace,
            },
            doc_id=doc_id,
        )


def main() -> None:
    OutlineWorker().run()


if __name__ == "__main__":
    main()

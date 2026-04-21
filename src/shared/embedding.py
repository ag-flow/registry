"""Ollama embedding factory."""

from llama_index.embeddings.ollama import OllamaEmbedding


EMBED_DIMS = {
    "bge-m3": 1024,
    "nomic-embed-text": 768,
    "mxbai-embed-large": 1024,
}


def build_embedding(model: str, endpoint: str) -> OllamaEmbedding:
    return OllamaEmbedding(model_name=model, base_url=endpoint)


def embed_dim_for(model: str) -> int:
    for prefix, dim in EMBED_DIMS.items():
        if prefix in model:
            return dim
    return 1536

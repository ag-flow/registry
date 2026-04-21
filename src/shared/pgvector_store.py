"""pgvector store factory."""

from llama_index.vector_stores.postgres import PGVectorStore


def table_name_for(namespace: str) -> str:
    """pgvector table name for a given M7 instance namespace."""
    return f"vectors_{namespace.replace('-', '_')}"


def build_store(connection_string: str, namespace: str, embed_dim: int) -> PGVectorStore:
    return PGVectorStore.from_params(
        connection_string=connection_string,
        table_name=table_name_for(namespace),
        embed_dim=embed_dim,
    )

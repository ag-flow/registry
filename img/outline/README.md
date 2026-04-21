# rag-worker-outline

Worker RAG pour Outline wiki — synchronise les documents Outline dans pgvector via LlamaIndex.

## Architecture

```
Outline (API) → worker.py → LlamaIndex → pgvector
                                ↓
                         Ollama (embeddings)
```

Le worker tourne en boucle :
1. Fetch tous les documents depuis l'API Outline
2. Convertit en documents LlamaIndex avec métadonnées (title, collection, namespace)
3. Chunk via SentenceSplitter (512 tokens, 64 overlap)
4. Génère les embeddings via Ollama (bge-m3 par défaut)
5. Upsert dans pgvector (table par namespace)
6. Attend `SYNC_INTERVAL_SECONDS` puis recommence

## Variables d'environnement

| Variable | Requis | Description | Défaut |
|---|---|---|---|
| `OUTLINE_API_URL` | ✅ | URL interne de l'API Outline | — |
| `OUTLINE_API_TOKEN` | ✅ | Token API Outline (créé dans Settings > API) | — |
| `PGVECTOR_URL` | ✅ | Connection string pgvector complète | — |
| `INDEX_NAMESPACE` | | Namespace pour isoler les vecteurs (UUID instance) | `default` |
| `EMBEDDING_MODEL` | | Modèle Ollama pour les embeddings | `bge-m3` |
| `EMBEDDING_ENDPOINT` | | URL du service Ollama | `http://host.docker.internal:11434` |
| `SYNC_INTERVAL_SECONDS` | | Intervalle entre les syncs | `300` |
| `CHUNK_SIZE` | | Taille des chunks en tokens | `512` |
| `CHUNK_OVERLAP` | | Overlap entre chunks | `64` |

## Build

```bash
# Depuis le repo root (le contexte de build doit être la racine pour accéder à src/)
./scripts/build.sh outline
# Ou directement :
docker build -f img/outline/Dockerfile -t ghcr.io/ag-flow/rag-worker-outline:latest .
```

## Usage dans docker-compose

```yaml
rag-worker:
  image: ghcr.io/ag-flow/rag-worker-outline:latest
  environment:
    OUTLINE_API_URL: http://outline-app:3000
    OUTLINE_API_TOKEN: ${OUTLINE_API_TOKEN}
    PGVECTOR_URL: postgres://vectors:${PGVECTOR_PASSWORD}@pgvector-db:5432/vectors
    INDEX_NAMESPACE: ${INSTANCE_ID}
    EMBEDDING_MODEL: bge-m3
    EMBEDDING_ENDPOINT: http://host.docker.internal:11434
    SYNC_INTERVAL_SECONDS: 300
  depends_on:
    - outline-app
  restart: unless-stopped
```

## Prérequis

- **Outline** démarré avec un token API créé
- **pgvector** accessible (l'extension `vector` doit être activée)
- **Ollama** avec le modèle d'embedding installé (`ollama pull bge-m3`)

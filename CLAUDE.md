# CLAUDE.md — ag-flow/rag-workers

## Projet

Ce repo contient les **workers RAG** de la plateforme ag-flow.docker. Chaque worker est une image Docker autonome qui synchronise les documents d'un produit (Outline, OpenProject, Plane, etc.) dans pgvector via LlamaIndex.

**Monorepo multi-images** — le code Python vit sous `src/`, les assets d'image Docker sous `img/{worker}/`.

```
registry/
├── src/                      ← code Python (PYTHONPATH root)
│   ├── shared/               ← code partagé entre workers
│   │   ├── __init__.py
│   │   ├── base_worker.py
│   │   ├── embedding.py
│   │   ├── logging.py
│   │   ├── pgvector_store.py
│   │   └── utils.py
│   └── outline/              ← worker Outline (package)
│       ├── __init__.py
│       ├── worker.py
│       └── tests/
├── img/                      ← assets d'image par worker
│   ├── outline/              ← ghcr.io/ag-flow/rag-worker-outline
│   │   ├── Dockerfile
│   │   ├── requirements.txt
│   │   └── README.md
│   ├── openproject/          ← ghcr.io/ag-flow/rag-worker-openproject (futur)
│   └── plane/                ← ghcr.io/ag-flow/rag-worker-plane (futur)
├── scripts/
│   ├── build.sh
│   ├── build-all.sh
│   └── test.sh
├── .github/workflows/build-images.yml
├── docker-compose.dev.yml
├── CLAUDE.md
└── README.md
```

Les Dockerfile se lancent avec le **repo root** comme contexte de build ; ils importent `src/shared/` et `src/{worker}/` dans `/app/shared/` et `/app/{worker}/` à l'intérieur de l'image.

## Stack technique

- **Python 3.12** — images basées sur `python:3.12-slim`
- **LlamaIndex** — orchestration RAG (core + vector store postgres + embeddings ollama)
- **pgvector** — stockage vectoriel dans PostgreSQL
- **Ollama** — service d'embedding (modèle bge-m3, endpoint configurable)
- **API produits** — chaque worker consomme l'API REST du produit source (Outline, OpenProject, etc.)

## Architecture d'un worker

Chaque worker suit le même pattern :

```
1. Fetch — Récupérer tous les documents du produit via son API REST
2. Transform — Convertir en LlamaIndex Documents avec métadonnées
3. Chunk — Découper via SentenceSplitter (512 tokens, 64 overlap)
4. Embed — Générer les vecteurs via Ollama
5. Store — Upsert dans pgvector (table par namespace/instance)
6. Sleep — Attendre SYNC_INTERVAL_SECONDS puis recommencer
```

Le code commun (connexion pgvector, embedding Ollama, boucle sync, health wait) vit dans `src/shared/`.

## Conventions

### Nommage des images

```
ghcr.io/ag-flow/rag-worker-{product}:latest
ghcr.io/ag-flow/rag-worker-{product}:{version}
```

Exemples :
- `ghcr.io/ag-flow/rag-worker-outline:latest`
- `ghcr.io/ag-flow/rag-worker-openproject:0.1.0`

### Nommage des tables pgvector

```
vectors_{namespace}
```

Le namespace est l'UUID de l'instance M7 du produit, avec les `-` remplacés par `_`. Chaque instance a sa propre table. Pas de mélange entre instances.

### Variables d'environnement communes

Tous les workers partagent ces variables :

| Variable | Requis | Description |
|---|---|---|
| `PGVECTOR_URL` | ✅ | Connection string pgvector complète (`postgres://user:pass@host:5432/db`) |
| `INDEX_NAMESPACE` | ✅ | UUID de l'instance M7 (isole les vecteurs par instance) |
| `EMBEDDING_MODEL` | | Modèle Ollama (défaut: `bge-m3`) |
| `EMBEDDING_ENDPOINT` | | URL Ollama (défaut: `http://host.docker.internal:11434`) |
| `SYNC_INTERVAL_SECONDS` | | Intervalle de sync en secondes (défaut: `300`) |
| `CHUNK_SIZE` | | Taille des chunks en tokens (défaut: `512`) |
| `CHUNK_OVERLAP` | | Overlap entre chunks (défaut: `64`) |

Chaque worker ajoute ses propres variables spécifiques au produit (URL API, token, etc.).

### Structure d'un nouveau worker

Pour ajouter un worker pour un nouveau produit :

1. Créer le package Python `src/{product}/` avec `__init__.py` et `worker.py` — hérite de `shared.base_worker.BaseWorker`
2. Implémenter `fetch_documents()` et `transform_document()`
3. Créer les tests dans `src/{product}/tests/`
4. Créer `img/{product}/Dockerfile` (context = repo root, COPY depuis `src/` et `img/`)
5. Créer `img/{product}/requirements.txt`
6. Ajouter le service dans `docker-compose.dev.yml` si besoin
7. Le workflow CI (`.github/workflows/build-images.yml`) découvre automatiquement tout nouveau `img/*/Dockerfile`
8. **Documenter la nouvelle image dans `README.md`** — ajouter une ligne dans le tableau « Workers disponibles » (nom, image GHCR, source) et mettre à jour l'arbre de la section « Structure » si la forme du worker le justifie.
9. **Après le premier push sur `main`**, flipper la visibilité du package GHCR en `Public` à la main : https://github.com/orgs/ag-flow/packages/container/rag-worker-{product}/settings → Danger Zone → Change visibility → Public. GitHub ne fournit pas d'API REST pour automatiser ce flip ; c'est un coup une fois par nouveau worker. Sans ça, `docker pull ghcr.io/ag-flow/rag-worker-{product}:latest` échoue en 401 depuis une machine non authentifiée.

## Commandes

### Build une image

```bash
# Build une image spécifique
./scripts/build.sh outline

# Build toutes les images
./scripts/build-all.sh
```

### Dev local

```bash
# Lancer pgvector + ollama pour le dev
docker compose -f docker-compose.dev.yml up -d pgvector ollama

# Lancer un worker en dev (depuis le repo root)
pip install -r img/outline/requirements.txt
OUTLINE_API_URL=http://localhost:3000 \
OUTLINE_API_TOKEN=xxx \
PGVECTOR_URL=postgres://vectors:vectors@localhost:5432/vectors \
INDEX_NAMESPACE=dev \
EMBEDDING_ENDPOINT=http://localhost:11434 \
PYTHONPATH=./src python -m outline.worker
```

### Tests

```bash
# Tests unitaires d'un worker
./scripts/test.sh outline

# Tous les tests
pytest
```

## Règles de développement

### Conversation d'abord

Avant de coder, explique ce que tu vas faire et pourquoi. Attends la validation.

### Shared > Duplication

Si du code est identique entre deux workers, il va dans `src/shared/`. Les workers ne dupliquent pas la logique de connexion pgvector, d'embedding, de boucle sync, ou de health wait.

### Un worker = un produit

Chaque worker est autonome. Il ne dépend que de `src/shared/` et de ses propres dépendances. Il ne dépend pas d'un autre worker.

### Métadonnées obligatoires

Chaque document indexé doit porter ces métadonnées :

```python
metadata = {
    "title": "...",           # Titre du document
    "source": "outline",      # Identifiant du produit source
    "source_id": "...",       # ID du document dans le produit source
    "collection_id": "...",   # ID de la collection/projet/espace parent
    "updated_at": "...",      # Date de dernière modification ISO 8601
    "content_hash": "...",    # Hash SHA256 tronqué du contenu (change detection)
    "namespace": "...",       # UUID de l'instance M7
}
```

### Idempotence

Un sync ne doit jamais créer de doublons. Les documents sont upsertés par `doc_id` (= l'ID du document dans le produit source). Relancer un sync sur les mêmes données ne change rien.

### Gestion d'erreurs

- Le worker **ne crashe jamais** sur une erreur de sync. Il log l'erreur et attend le prochain cycle.
- Le worker **attend que le produit soit prêt** avant le premier sync (retry avec backoff).
- Le worker **log en JSON structuré** en production.

### Pas de LLM dans les workers

Les workers font de l'**embedding** (transformation texte → vecteur), pas de l'**inférence** (génération de texte). Ils n'appellent jamais un LLM. L'embedding est une opération déterministe et peu coûteuse.

## Contexte plateforme

Ces images sont consommées par les recettes YAML du **Product Registry (M7)** d'ag-flow.docker. Chaque recette produit référence son worker RAG :

```yaml
# Dans data/products/outline.yaml
services:
  - id: rag-worker
    image: ghcr.io/ag-flow/rag-worker-outline:latest
    optional: true
    requires_shared: [pgvector]
    env_template:
      OUTLINE_API_URL: "http://{{ services.app.host }}:3000"
      OUTLINE_API_TOKEN: "${OUTLINE_API_TOKEN}"
      PGVECTOR_URL: "{{ shared.pgvector.url }}"
      INDEX_NAMESPACE: "{{ instance_id }}"
```

Le worker est marqué `optional: true` — le produit fonctionne sans RAG, le RAG est un bonus qui s'active quand le token API est disponible et que l'image est buildée.

## Infra de test

- **Ollama** avec bge-m3 tourne sur le GPU RTX 4090 (LXC 200, `192.168.10.80:11434`)
- **pgvector** tourne dans le compose de test ou dans la shared dependency du projet
- Les workers sont testés sur le LXC Docker `192.168.10.68`

## Roadmap

- [x] Worker Outline (V1)
- [ ] Extraction du code commun dans `src/shared/`
- [ ] Worker OpenProject
- [ ] Worker Plane
- [ ] Change detection (ne ré-indexer que les docs modifiés)
- [ ] Suppression des vecteurs pour les docs supprimés
- [ ] Incremental sync via webhooks (au lieu du polling)
- [ ] MCP server `ag-flow/mcp-search` pour la recherche transversale
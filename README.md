# ag-flow/rag-workers

[![build-images](https://github.com/ag-flow/registry/actions/workflows/build-images.yml/badge.svg)](https://github.com/ag-flow/registry/actions/workflows/build-images.yml)

Monorepo des workers RAG de la plateforme **ag-flow.docker**.

Chaque worker est une image Docker autonome qui synchronise les documents d'un produit (Outline, OpenProject, Plane…) dans **pgvector** via **LlamaIndex** et des embeddings **Ollama**.

## Structure

```
registry/
├── src/              ← code Python (PYTHONPATH root)
│   ├── shared/       ← code commun (base worker, embedding, pgvector)
│   └── outline/      ← worker Outline (package + tests)
├── img/              ← assets d'image Docker par worker
│   └── outline/      ← Dockerfile + requirements.txt + README.md
├── scripts/          ← build / test helpers
├── .github/          ← workflow CI (build-images.yml)
└── docker-compose.dev.yml
```

Workers disponibles :

| Worker | Image | Source |
|---|---|---|
| `outline` | `ghcr.io/ag-flow/rag-worker-outline` | [Outline](https://www.getoutline.com/) wiki |

## Commandes

```bash
# Build une image
./scripts/build.sh outline

# Build toutes les images
./scripts/build-all.sh

# Tests unitaires
./scripts/test.sh outline

# Stack dev locale (pgvector + ollama)
docker compose -f docker-compose.dev.yml up -d
```

## Conventions

Voir [CLAUDE.md](./CLAUDE.md) pour :
- nommage des images et des tables pgvector
- variables d'environnement communes
- structure d'un nouveau worker
- règles de développement (shared > duplication, idempotence, métadonnées obligatoires)

## Infra

- **Ollama GPU** de test : `192.168.10.80:11434` (LXC 200, bge-m3)
- **LXC Docker** de test : `192.168.10.68`
- Les images sont consommées par les recettes YAML du Product Registry M7 d'ag-flow.docker.

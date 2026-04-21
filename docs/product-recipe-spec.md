# Spécification des recettes produits ag-flow

> Ce document décrit le format YAML des recettes produits du Product Registry (M7) d'ag-flow.docker.
> Il sert de référence pour écrire de nouvelles recettes.

---

## 1. Vue d'ensemble

Une recette produit est un fichier YAML qui décrit **tout ce qu'il faut savoir** pour intégrer un produit dans l'écosystème ag-flow : comment le déployer, comment s'y connecter, comment les agents interagissent avec, et comment générer la documentation API automatiquement.

Chaque recette est stockée dans `data/products/` (ou `data/products/shared/` pour les dépendances partagées).

### Deux types de recettes

| Type | `config_only` | Description | Exemple |
|---|---|---|---|
| **Self-hosted** | `false` | Le produit est déployé par ag-flow (containers Docker) | Outline, Plane, OpenProject |
| **SaaS** | `true` | Le produit existe déjà (service externe). Seule la connexion est configurée. | GitHub, GitLab, Jira |

---

## 2. Structure complète d'une recette

```yaml
# ============================================================
# {Nom du produit} — {Description courte}
# ============================================================

# --- En-tête (obligatoire) ---
id: string                  # Identifiant unique, snake_case (ex: outline, github, postgres-inline)
display_name: string        # Nom affiché dans l'UI (ex: Outline, GitHub)
description: string         # Description courte du produit
category: string            # Catégorie fonctionnelle (voir §2.1)
tags: [string]              # Tags libres pour le filtrage
min_ram_mb: integer          # RAM minimum requise (0 pour les SaaS)
config_only: boolean         # true = SaaS (pas de services à déployer), false = self-hosted

# --- Blocs fonctionnels (détaillés ci-dessous) ---
variables: [...]             # Paramètres configurables par l'admin
secrets_required: [...]      # Secrets nécessaires au fonctionnement
services: [...]              # Containers Docker à déployer (absent si config_only: true)
connectors: [...]            # MCP servers pour le pilotage par agents
api: {...}                   # Contrat OpenAPI pour la génération de scripts curl
shared_dependencies: [...]   # Dépendances partagées requises (ex: pgvector)
exposed: {...}               # Valeurs publiées pour les consommateurs (shared dependencies uniquement)
post_activation: [...]       # Instructions manuelles après premier démarrage
```

### 2.1 Catégories autorisées

| Catégorie | Usage |
|---|---|
| `wiki` | Wiki, documentation, knowledge base |
| `tasks` | Gestion de tâches, projet, backlog |
| `code` | Hébergement de code, versioning |
| `design` | Design, wireframes, prototypage |
| `infra` | Infrastructure, base de données, services support |

---

## 3. Système de variables — les trois familles

Les recettes utilisent trois syntaxes de substitution distinctes. **Ne jamais les mélanger.**

### 3.1 Variables utilisateur — `{{ nom }}`

Paramètres saisis par l'admin dans l'UI au moment de la **composition** de l'instance.

**Définition** dans le bloc `variables` de la recette.

**Résolution** : à la **génération** des artefacts (docker-compose.yml, .env). Le générateur remplace `{{ nom }}` par la valeur saisie ou la valeur par défaut.

```yaml
variables:
  - name: domain               # Identifiant snake_case, unique dans la recette
    description: Domaine public # Description pour l'UI
    type: string                # Type : string, integer, boolean
    required: true              # Obligatoire ou facultatif
    example: docs.pickup.io     # Exemple affiché dans l'UI (si required)
    default: "valeur"           # Valeur par défaut (si required: false)
```

**Règles :**
- `required: true` → pas de `default`, l'admin doit saisir une valeur. Mettre un `example`.
- `required: false` → `default` obligatoire.
- Les valeurs sont **non sensibles**. Un domaine, un nom de modèle, un flag on/off.
- Jamais de mot de passe, token, ou clé dans une variable. Utiliser un secret.

### 3.2 Secrets — `${NOM}`

Valeurs sensibles nécessaires au fonctionnement du produit.

**Définition** dans le bloc `secrets_required` de la recette.

**Résolution** : au **runtime** par Docker (via le fichier `.env` généré). Les `${NOM}` restent dans le docker-compose.yml et sont résolus par Docker Compose au démarrage.

```yaml
secrets_required:
  - name: OUTLINE_DB_PASSWORD    # Nom de la variable d'environnement, UPPER_SNAKE_CASE
    description: Mot de passe... # Description pour l'admin
    generate: random_base64(24)  # Méthode d'auto-génération ou null
```

**Méthodes `generate` disponibles :**

| Méthode | Produit | Usage |
|---|---|---|
| `random_hex(N)` | N caractères hexadécimaux (`a-f0-9`) | Clés de chiffrement (SECRET_KEY, etc.) |
| `random_base64(N)` | N octets aléatoires encodés en base64 | Mots de passe (DB, admin, services internes) |
| `null` | Aucune auto-génération | Tokens API à créer manuellement dans le produit après démarrage, ou credentials de services externes |

**Règles :**
- Nommage : `{PRODUIT_UPPER}_{FONCTION}` (ex: `OUTLINE_DB_PASSWORD`, `PLANE_SECRET_KEY`)
- `generate: null` implique une action manuelle de l'admin. Documenter dans `description` **comment** obtenir la valeur.
- Un secret `generate: null` qui n'est pas disponible au premier démarrage doit être lié à un service marqué `optional: true`.

**Convention de nommage des secrets :**
- Secrets internes (auto-générés) : `{PRODUIT}_SECRET_KEY`, `{PRODUIT}_DB_PASSWORD`
- Secrets auth : `{PRODUIT}_OIDC_CLIENT_ID`, `{PRODUIT}_OIDC_CLIENT_SECRET`
- Secrets API (manuels) : `{PRODUIT}_API_TOKEN`, `{PRODUIT}_API_KEY`
- Secrets services externes : `{SERVICE}_TOKEN` (ex: `GITHUB_TOKEN`, `GITLAB_TOKEN`)

### 3.3 Variables système — `{{ system }}`

Valeurs résolues automatiquement par le moteur ag-flow. Jamais définies dans `variables` ni `secrets_required`.

| Variable | Résolu quand | Par qui | Description |
|---|---|---|---|
| `{{ instance_id }}` | Génération | Générateur | UUID de l'instance M7 du produit |
| `{{ service_url }}` | Activation | Admin (saisie) | URL publique du produit déployé |
| `{{ services.<id>.host }}` | Génération | Générateur | Hostname réseau Docker du service `<id>` dans le compose |
| `{{ shared.<id>.<key> }}` | Génération | Générateur | Valeur `exposed.<key>` de la shared dependency `<id>` |

**Règles :**
- `{{ services.<id>.host }}` — le `<id>` doit correspondre à un service déclaré dans le bloc `services` de la même recette, ou d'une shared dependency.
- `{{ shared.<id>.<key> }}` — la dépendance `<id>` doit être listée dans `shared_dependencies`. Le générateur vérifie que la dépendance est instanciée dans le projet. Sinon → erreur.
- `{{ service_url }}` — disponible uniquement dans les blocs `connectors` et `api`, pas dans `services.env_template` (le produit n'est pas encore activé au moment de la génération).
- `{{ instance_id }}` — disponible dans `services.env_template` uniquement.

---

## 4. Bloc `services`

Containers Docker à déployer. **Absent si `config_only: true`.**

```yaml
services:
  - id: app                          # Identifiant unique dans la recette, snake_case
    image: org/image:tag             # Image Docker (registry/image:tag)
    ports: [3000]                    # Ports exposés (liste d'entiers)
    optional: false                  # Si true, le service peut être omis (défaut: false)
    description: "..."               # Description (recommandé si optional: true)
    requires_services: [db, redis]   # Services frères requis (résout l'ordre depends_on)
    requires_shared: [pgvector]      # Shared dependencies requises
    command: "cmd args"              # Override de la commande Docker (optionnel)
    env_template:                    # Variables d'environnement avec substitutions
      VAR_NAME: "valeur ou {{ var }} ou ${SECRET}"
    volumes:                         # Volumes persistants
      - name: volume-name           # Nom du volume Docker
        mount: /path/in/container   # Point de montage
    healthcheck:                     # Vérification de santé
      type: http                    # http ou command
      path: /health                 # (si type: http) chemin HTTP
      port: 3000                    # (si type: http) port
      command: "cmd"                # (si type: command) commande shell
```

**Règles :**
- Le premier service avec un `port` est considéré comme le service principal (celui exposé au reverse proxy).
- `requires_services` génère des `depends_on` dans le docker-compose.yml.
- `requires_shared` vérifie la présence de la shared dependency ET permet l'usage de `{{ shared.<id>.<key> }}` dans `env_template`.
- `optional: true` — le générateur peut exclure ce service si ses prérequis ne sont pas satisfaits (ex: rag-worker sans token API).
- Les valeurs dans `env_template` peuvent mélanger les trois familles : `"postgres://user:${SECRET}@{{ services.db.host }}:5432/{{ db_name }}"`.
- Les valeurs **littérales** (constantes) sont écrites telles quelles : `NODE_ENV: production`.

**Convention de nommage des services :**
- `app` — service applicatif principal
- `db` — base de données
- `redis` — cache Redis
- `worker` — worker de background jobs
- `rag-worker` — worker RAG (indexation sémantique)

---

## 5. Bloc `connectors`

MCP servers que les agents ag-flow utiliseront pour **interagir** avec le produit déployé. C'est la "télécommande" du produit pour les agents.

```yaml
connectors:
  - name: string                    # Nom descriptif du connecteur
    description: string             # Ce que le MCP permet de faire
    package: string                 # Package npm ou pypi (ex: "@github/github-mcp-server", "openproject-mcp")
    runtime: string                 # npx | uvx | null (si intégré au produit)
    transport: string               # stdio | streamable-http | sse
    url: string                     # URL du MCP (si transport: streamable-http ou sse)
    env:                            # Variables d'env pour le MCP
      VAR: "{{ service_url }}"      # Variables système + secrets autorisés
    status: string                  # officiel | communautaire | officiel-enterprise
    note: string                    # Note complémentaire (optionnel)
```

**Règles :**
- Au moins un connecteur par recette. **Pas de produit dans le catalogue sans MCP fonctionnel.**
- `package: null` + `runtime: null` si le MCP est intégré au produit lui-même (ex: OpenProject Enterprise `/mcp`).
- Dans `env`, seuls `{{ service_url }}` et `${SECRET}` sont autorisés. Pas de `{{ services.<id>.host }}` — le MCP parle au produit via son URL publique.
- Plusieurs connecteurs possibles (ex: un communautaire stdio + un officiel remote). Le premier est le recommandé.

**Champs `status` :**
- `officiel` — maintenu par l'éditeur du produit
- `communautaire` — maintenu par la communauté open source
- `officiel-enterprise` — maintenu par l'éditeur, nécessite une licence payante

**Champs `transport` :**
- `stdio` — le MCP est lancé comme sous-process dans le container agent (via npx/uvx)
- `streamable-http` — le MCP est un serveur HTTP distant
- `sse` — le MCP est un serveur SSE distant (legacy, préférer streamable-http)

---

## 6. Bloc `api`

Contrat OpenAPI du produit. Utilisé par ag-flow pour **générer automatiquement les scripts curl** (fichiers `.sh` par tag + index `.md`). Ces scripts sont injectés dans le workspace des agents.

```yaml
api:
  source: string              # runtime | static
  url: string                 # URL du fichier OpenAPI JSON ou YAML
  base_url: string            # Base URL des appels API (préfixe de tous les endpoints)
  auth_header: string         # Nom du header d'authentification (ex: Authorization, PRIVATE-TOKEN, X-Api-Key)
  auth_prefix: string         # Préfixe de la valeur (ex: "Bearer", "Basic", "" si aucun)
  auth_secret_ref: string     # Référence au secret utilisé pour l'auth (${NOM})
  note: string                # Note complémentaire (optionnel)
```

**Bloc absent** si le produit n'a pas de spec OpenAPI (ex: Taiga, Postgres). Les agents interagissent alors uniquement via le MCP.

### Source `runtime`

Le contrat est hébergé **par le produit lui-même**. L'URL contient des variables système qui ne sont connues qu'après le déploiement.

```yaml
api:
  source: runtime
  url: "http://{{ services.app.host }}:3000/api/openapi.json"  # réseau interne Docker
  base_url: "{{ service_url }}/api"                             # URL publique
```

- `url` utilise `{{ services.<id>.host }}` — résolu à la génération, c'est l'adresse réseau interne pour fetcher le contrat.
- `base_url` utilise `{{ service_url }}` — résolu à l'activation, c'est l'URL que les scripts curl utiliseront.

### Source `static`

Le contrat est disponible sur internet, indépendant de l'instance déployée.

```yaml
api:
  source: static
  url: "https://raw.githubusercontent.com/github/rest-api-description/main/descriptions/api.github.com/api.github.com.json"
  base_url: "https://api.github.com"
```

- `url` est une URL absolue, pas de variables.
- `base_url` peut contenir des variables utilisateur (ex: `"https://{{ host }}/api/v4"` pour GitLab self-hosted).

### Champs `auth_*`

Déterminent comment les scripts curl générés s'authentifient :

| `auth_header` | `auth_prefix` | En-tête généré |
|---|---|---|
| `Authorization` | `Bearer` | `Authorization: Bearer $TOKEN` |
| `Authorization` | `Basic` | `Authorization: Basic $TOKEN` |
| `PRIVATE-TOKEN` | `""` | `PRIVATE-TOKEN: $TOKEN` |
| `X-Api-Key` | `""` | `X-Api-Key: $TOKEN` |

---

## 7. Bloc `shared_dependencies`

Liste des dépendances partagées requises par ce produit. Chaque dépendance doit avoir sa propre recette dans `data/products/shared/`.

```yaml
shared_dependencies:
  - pgvector
```

Le générateur vérifie à la génération que chaque dépendance est instanciée dans le projet. Si elle est absente, l'admin est invité à la créer.

Les valeurs exposées par la dépendance sont accessibles via `{{ shared.<id>.<key> }}`.

---

## 8. Bloc `exposed`

**Uniquement pour les shared dependencies.** Déclare les valeurs que cette dépendance met à disposition des produits qui la consomment.

```yaml
exposed:
  url: "postgres://vectors:${PGVECTOR_PASSWORD}@{{ services.db.host }}:5432/vectors"
```

Chaque clé de `exposed` devient accessible dans les recettes consommatrices via `{{ shared.<id>.<clé> }}`.

Les valeurs dans `exposed` peuvent contenir des `${SECRET}` et `{{ services.<id>.host }}` — ils sont résolus par le générateur au moment de la génération du compose du consommateur.

---

## 9. Bloc `post_activation`

Instructions textuelles affichées à l'admin après l'activation de l'instance. Pour documenter les étapes manuelles (créer un token API, configurer un webhook, etc.).

```yaml
post_activation:
  - step: "Connectez-vous à https://{{ domain }}"
  - step: "Allez dans Settings > API > Create token"
  - step: "Copiez le token dans OUTLINE_API_TOKEN"
```

Les variables `{{ }}` sont résolues à l'affichage. Pas de `${SECRET}` dans les steps (pas de valeurs sensibles dans les instructions).

---

## 10. Checklist de validation d'une recette

Avant de livrer une recette, vérifier :

- [ ] **En-tête complet** : id, display_name, description, category, tags, min_ram_mb, config_only
- [ ] **Au moins un connecteur** avec `status` vérifié (le MCP existe et fonctionne)
- [ ] **Chaque `{{ variable }}`** dans un `env_template` a une entrée correspondante dans `variables`
- [ ] **Chaque `${SECRET}`** dans un `env_template` a une entrée correspondante dans `secrets_required`
- [ ] **Chaque `{{ services.<id>.host }}`** référence un `id` de service existant dans la recette
- [ ] **Chaque `{{ shared.<id>.* }}`** a la dépendance listée dans `shared_dependencies`
- [ ] **`{{ service_url }}`** n'est utilisé que dans `connectors` et `api`, jamais dans `services.env_template`
- [ ] **`{{ instance_id }}`** n'est utilisé que dans `services.env_template`
- [ ] **Secrets `generate: null`** ont une description qui explique comment obtenir la valeur
- [ ] **Services `optional: true`** liés à des secrets `generate: null` non disponibles au premier démarrage
- [ ] **`api` bloc** : `auth_header`, `auth_prefix`, `auth_secret_ref` cohérents avec la doc officielle du produit
- [ ] **`post_activation`** présent si des secrets `generate: null` nécessitent une action manuelle
- [ ] **`config_only: true`** → pas de bloc `services`
- [ ] **`config_only: false`** → au moins un service avec `ports`

---

## 11. Exemples de référence

### Produit self-hosted complet (Outline)

Voir `data/products/outline.yaml` — recette complète avec 4 services, auth OIDC, RAG optionnel, shared dependency pgvector, connector MCP, contrat OpenAPI runtime, post_activation.

### Produit SaaS (GitHub)

Voir `data/products/github.yaml` — recette config_only avec connector MCP officiel, contrat OpenAPI statique, un secret manuel.

### Shared dependency (pgvector)

Voir `data/products/shared/pgvector.yaml` — recette avec bloc `exposed` qui publie l'URL de connexion pour les consommateurs.

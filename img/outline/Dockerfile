FROM python:3.12-slim

LABEL org.opencontainers.image.source="https://github.com/ag-flow/registry"
LABEL org.opencontainers.image.description="ag-flow RAG worker for Outline wiki — LlamaIndex + pgvector + Ollama embeddings"

WORKDIR /app

# Build context: repo root. Dockerfile path: img/outline/Dockerfile.
RUN apt-get update && \
    apt-get install -y --no-install-recommends libpq-dev gcc && \
    rm -rf /var/lib/apt/lists/*

COPY img/outline/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY src/shared/ ./shared/
COPY src/outline/ ./outline/

RUN useradd -r -s /bin/false worker
USER worker

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import os; os.kill(1, 0)" || exit 1

ENTRYPOINT ["python", "-u", "-m", "outline.worker"]

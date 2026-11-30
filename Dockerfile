# ==============================================================================
# LEXIAUDIT MAROC - DOCKERFILE MULTI-SERVICES (API FASTAPI + UI STREAMLIT)
# ==============================================================================
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dépendances système minimales (curl pour healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copie des métadonnées du package et installation des dépendances
COPY pyproject.toml README.md ./
COPY src/ ./src/
COPY api/ ./api/
COPY ui/ ./ui/
COPY web/ ./web/
COPY pipeline_module2_vector_store.py ./

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir .

# Copie du corpus juridique et de la base vectorielle persistante
COPY data/ ./data/
COPY chroma_db/ ./chroma_db/

# Utilisateur non-root pour la sécurité en production
RUN useradd --create-home --shell /bin/bash lexiaudit && \
    chown -R lexiaudit:lexiaudit /app
USER lexiaudit

EXPOSE 8000 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

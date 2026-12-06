# syntax=docker/dockerfile:1
# ==============================================================================
# LEXIAUDIT MAROC - IMAGE API FASTAPI + UI STREAMLIT (TP6, version finale en deux étapes)
# ==============================================================================
# Étape 1 (builder) : installe les dépendances figées et télécharge le modèle d'embedding.
# Étape 2 (runtime) : ne reçoit que le résultat, sans cache pip ni outils de construction.
# L'index vectoriel (chroma_db/) et la configuration champion (models/) ne sont pas copiés :
# ils sont montés en volume (voir docker-compose.yml).
# ==============================================================================

FROM python:3.12.9-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HOME=/opt/hf

WORKDIR /build

# 1. Dépendances seules : cette couche reste en cache tant que requirements.txt ne change pas.
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# 2. Modèle d'embedding téléchargé une fois à la construction (démarrage sans accès Internet).
RUN PYTHONPATH=/install/lib/python3.12/site-packages python -c \
    "from sentence_transformers import SentenceTransformer; SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')"


FROM python:3.12.9-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf \
    HF_HUB_OFFLINE=1 \
    MODEL_PATH=/models/champion.json \
    CHROMA_PERSIST_DIRECTORY=/app/chroma_db \
    MASTER_LEGAL_JSON=/app/data/lexiaudit_master_legal_corpus.json

# curl : utilisé par le HEALTHCHECK
RUN apt-get update && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 1000 --shell /usr/sbin/nologin lexiaudit

# Dépendances et modèle d'embedding issus de l'étape builder (avant le code : cache préservé)
COPY --from=builder /install /usr/local
COPY --from=builder --chown=lexiaudit:lexiaudit /opt/hf /opt/hf

WORKDIR /app

# Corpus juridique (textes de loi lus à l'exécution), puis code applicatif
COPY --chown=lexiaudit:lexiaudit data/*.json ./data/
COPY --chown=lexiaudit:lexiaudit pipeline_module2_vector_store.py ./
COPY --chown=lexiaudit:lexiaudit src/ ./src/
COPY --chown=lexiaudit:lexiaudit api/ ./api/
COPY --chown=lexiaudit:lexiaudit ui/ ./ui/
COPY --chown=lexiaudit:lexiaudit web/ ./web/

RUN mkdir -p /app/chroma_db /models && chown lexiaudit:lexiaudit /app/chroma_db /models

# Utilisateur non-root
USER lexiaudit

EXPOSE 8000 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]

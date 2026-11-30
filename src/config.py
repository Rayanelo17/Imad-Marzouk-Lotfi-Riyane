"""
========================================================================================
LEXIAUDIT MAROC - MODULE DE CONFIGURATION CENTRALISÉE (SRC/CONFIG.PY)
========================================================================================
Rôle : Chargement des variables d'environnement (.env), typage strict et validation.
Standard académique : Robustesse, absence de dépendance superflue, 100% mypy ready.
========================================================================================
"""

import os
import json
from typing import List
from pydantic import BaseModel, Field


def _load_env_file(env_path: str = ".env") -> None:
    """Charge les paires clé=valeur du fichier .env dans os.environ si non déjà définies."""
    if not os.path.exists(env_path):
        return
    try:
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip("'\"")
                if key not in os.environ:
                    os.environ[key] = val
    except Exception as e:
        print(f"⚠️ Avertissement lecture .env : {e}")


# Chargement automatique dès l'import
_load_env_file()


class Settings(BaseModel):
    """Paramètres applicatifs typés avec valeurs par défaut sécurisées."""
    
    # Métadonnées
    project_name: str = Field(
        default_factory=lambda: os.getenv("PROJECT_NAME", "LexiAudit Maroc - Legal Compliance API")
    )
    environment: str = Field(
        default_factory=lambda: os.getenv("ENVIRONMENT", "development")
    )
    debug: bool = Field(
        default_factory=lambda: os.getenv("DEBUG", "true").lower() in ("true", "1", "yes")
    )
    api_v1_prefix: str = Field(
        default_factory=lambda: os.getenv("API_V1_PREFIX", "/api/v1")
    )

    # Clés d'API et Rôles (RBAC)
    api_key_admin: str = Field(
        default_factory=lambda: os.getenv("API_KEY_ADMIN", "lexi-admin-secret-key-2026")
    )
    api_key_social: str = Field(
        default_factory=lambda: os.getenv("API_KEY_SOCIAL", "lexi-social-rh-key-2026")
    )
    api_key_numerique: str = Field(
        default_factory=lambda: os.getenv("API_KEY_NUMERIQUE", "lexi-dpo-numerique-key-2026")
    )
    api_key_global: str = Field(
        default_factory=lambda: os.getenv("API_KEY_GLOBAL", "lexi-audit-global-key-2026")
    )

    # CORS
    cors_origins: List[str] = Field(
        default_factory=lambda: json.loads(os.getenv("CORS_ORIGINS", '["*"]'))
    )

    # Vector Store & RAG
    chroma_persist_directory: str = Field(
        default_factory=lambda: os.getenv("CHROMA_PERSIST_DIRECTORY", "chroma_db")
    )
    master_legal_json: str = Field(
        default_factory=lambda: os.getenv("MASTER_LEGAL_JSON", "data/lexiaudit_master_legal_corpus.json")
    )
    default_similarity_threshold: float = Field(
        default_factory=lambda: float(os.getenv("DEFAULT_SIMILARITY_THRESHOLD", "0.65"))
    )

    # Ollama Local LLM
    ollama_url: str = Field(
        default_factory=lambda: os.getenv("OLLAMA_URL", "http://localhost:11434")
    )
    ollama_model: str = Field(
        default_factory=lambda: os.getenv("OLLAMA_MODEL", "mistral:latest")
    )
    ollama_timeout_seconds: int = Field(
        default_factory=lambda: int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "25"))
    )


# Instance globale réutilisable
settings = Settings()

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
import secrets
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, model_validator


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
    # Aucune clé n'est écrite en dur : sans variable d'environnement, la valeur reste vide.
    # En développement, une clé aléatoire est alors générée au démarrage (voir le validateur) ;
    # en production, l'application refuse de démarrer.
    api_key_admin: str = Field(default_factory=lambda: os.getenv("API_KEY_ADMIN", ""))
    api_key_social: str = Field(default_factory=lambda: os.getenv("API_KEY_SOCIAL", ""))
    api_key_numerique: str = Field(default_factory=lambda: os.getenv("API_KEY_NUMERIQUE", ""))
    api_key_global: str = Field(default_factory=lambda: os.getenv("API_KEY_GLOBAL", ""))

    # CORS : par défaut, uniquement les interfaces locales (Streamlit et client web).
    cors_origins: List[str] = Field(
        default_factory=lambda: json.loads(
            os.getenv("CORS_ORIGINS", '["http://localhost:8501", "http://127.0.0.1:8501", "http://localhost:8000"]')
        )
    )

    # Exposition publique de /metrics (format Prometheus). Désactivée par défaut :
    # la route exige alors une clé ADMIN ou AUDITEUR_GLOBAL.
    metrics_public: bool = Field(
        default_factory=lambda: os.getenv("METRICS_PUBLIC", "false").lower() in ("true", "1", "yes")
    )

    # Vector Store & RAG
    chroma_persist_directory: str = Field(
        default_factory=lambda: os.getenv("CHROMA_PERSIST_DIRECTORY", "chroma_db")
    )
    master_legal_json: str = Field(
        default_factory=lambda: os.getenv("MASTER_LEGAL_JSON", "data/lexiaudit_master_legal_corpus.json")
    )
    # Seuil d'abstention exprimé en similarité cosinus (0 = sans rapport, 1 = identique).
    # Calibré sur paraphrase-multilingual-MiniLM-L12-v2 : clauses juridiques pertinentes
    # entre 0,43 et 0,85, textes hors sujet entre 0,21 et 0,43 (échantillon de 16 phrases).
    default_similarity_threshold: float = Field(
        default_factory=lambda: float(os.getenv("DEFAULT_SIMILARITY_THRESHOLD", "0.45"))
    )

    # Configuration « champion » promue par scripts/promote.py (registre MLflow, alias champion).
    # En conteneur : MODEL_PATH=/models/champion.json, monté en lecture seule.
    model_path: str = Field(default_factory=lambda: os.getenv("MODEL_PATH", "models/champion.json"))
    default_top_k: Optional[int] = Field(
        default_factory=lambda: int(os.environ["TOP_K"]) if os.getenv("TOP_K") else None
    )
    champion: Dict[str, Any] = Field(default_factory=dict)
    # Usage du LLM local : USE_LLM s'il est défini, sinon le réglage du champion, sinon activé.
    use_llm: bool = Field(default_factory=lambda: os.getenv("USE_LLM", "true").lower() in ("true", "1", "yes"))

    # SMIG (secteur non agricole). Valeurs à vérifier au Bulletin Officiel à chaque revalorisation.
    smig_horaire: float = Field(
        default_factory=lambda: float(os.getenv("SMIG_HORAIRE", "17.92"))
    )
    smig_heures_mensuelles: float = Field(
        default_factory=lambda: float(os.getenv("SMIG_HEURES_MENSUELLES", "191"))
    )
    smig_mensuel_net: float = Field(
        default_factory=lambda: float(os.getenv("SMIG_MENSUEL_NET", "3190"))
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
    ollama_vision_model: str = Field(
        default_factory=lambda: os.getenv("OLLAMA_VISION_MODEL", "gemma3:4b")
    )

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in ("production", "prod")

    @model_validator(mode="after")
    def _verifier_securite(self) -> "Settings":
        """Contrôles de sécurité appliqués au chargement de la configuration."""
        key_fields = ["api_key_admin", "api_key_social", "api_key_numerique", "api_key_global"]
        missing = [name for name in key_fields if not getattr(self, name)]

        if missing and self.is_production:
            raise ValueError(
                "Clés d'API manquantes en production : "
                + ", ".join(name.upper() for name in missing)
                + ". Définissez-les dans l'environnement (ex. : python -c \"import secrets; print(secrets.token_urlsafe(32))\")."
            )
        for name in missing:
            # Développement : clé aléatoire propre à ce processus, jamais une valeur connue publiquement.
            setattr(self, name, secrets.token_urlsafe(32))
        if missing:
            print(
                "⚠️ Clés d'API non définies (" + ", ".join(n.upper() for n in missing) + ") : "
                "clés aléatoires générées pour cette session. Définissez-les dans .env pour les utiliser."
            )

        keys = [getattr(self, name) for name in key_fields]
        if len(set(keys)) != len(keys):
            raise ValueError("Chaque rôle RBAC doit avoir une clé d'API distincte.")
        if self.is_production and any(len(k) < 24 for k in keys):
            raise ValueError("En production, chaque clé d'API doit contenir au moins 24 caractères.")
        if self.is_production and "*" in self.cors_origins:
            raise ValueError("CORS_ORIGINS='*' est interdit en production : listez les origines autorisées.")

        # Réglages du champion : appliqués sauf si une variable d'environnement les impose.
        self.champion = charger_champion(self.model_path)
        if self.champion:
            if not os.getenv("DEFAULT_SIMILARITY_THRESHOLD") and "similarity_threshold" in self.champion:
                self.default_similarity_threshold = float(self.champion["similarity_threshold"])
            if self.default_top_k is None and self.champion.get("top_k"):
                self.default_top_k = int(self.champion["top_k"])
            if not os.getenv("USE_LLM") and "use_llm" in self.champion:
                self.use_llm = bool(self.champion["use_llm"])
        return self


def charger_champion(path: str) -> Dict[str, Any]:
    """Lit la configuration promue (models/champion.json). Fichier absent ou invalide : {}."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


# Instance globale réutilisable
settings = Settings()

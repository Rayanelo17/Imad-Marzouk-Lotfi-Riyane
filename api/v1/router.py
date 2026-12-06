"""
========================================================================================
LEXIAUDIT MAROC - ROUTEUR VERSIONNÉ API V1 (API/V1/ROUTER.PY)
========================================================================================
Architecture : FastAPI APIRouter versionné (/api/v1), protégé par RBAC et X-API-Key.
========================================================================================
"""

import logging
import time
import uuid
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request

from api.schemas import AuditRequest, AuditResponse, ChatRequest, ChatResponse
from api.auth import get_current_user, check_pillar_permission, require_metrics_access, APIUserProfile
from src.auditor import LexiAuditEngine
from src.config import settings
from src.monitoring import metrics_registry

router = APIRouter(prefix="", tags=["LexiAudit v1 (Protected)"])
logger = logging.getLogger("lexiaudit.api")


def _erreur_interne(message: str, req_http: Request) -> HTTPException:
    """Journalise l'exception en cours et renvoie une erreur 500 sans détail interne."""
    request_id = req_http.headers.get("X-Request-ID") or str(uuid.uuid4())
    logger.exception("%s (request_id=%s)", message, request_id)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"{message}. Référence : {request_id}",
    )


@router.get(
    "/health",
    summary="Bilan de santé du système et métriques de conformité (v1)",
    status_code=status.HTTP_200_OK
)
async def health_check_v1(request: Request) -> Dict[str, Any]:
    """Endpoint public de contrôle de santé du moteur RAG et du service."""
    # Accès sécurisé au moteur d'audit depuis l'état de l'application
    engine: Optional[LexiAuditEngine] = getattr(request.app.state, "engine", None)
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le moteur d'audit LexiAudit n'est pas encore initialisé."
        )

    vector_count = engine.vector_store.collection.count()
    semantic_ok = engine.vector_store.is_operational
    boot_time = getattr(request.app.state, "boot_time", time.time())
    uptime = round(time.time() - boot_time, 1)

    return {
        # DEGRADED : l'API répond, mais sans recherche sémantique toutes les clauses
        # non couvertes par une règle métier seront INDETERMINE.
        "status": "HEALTHY" if semantic_ok else "DEGRADED",
        "service": "LexiAudit Maroc Compliance API (v1)",
        "api_version": "1.0.0",
        "environment": settings.environment,
        "security": {
            "auth_scheme": "API Key (X-API-Key)",
            "rbac_enabled": True,
            "roles": ["ADMIN", "AUDITEUR_GLOBAL", "AUDITEUR_SOCIAL", "DPO_NUMERIQUE"]
        },
        "vector_store": {
            "status": "CONNECTED" if semantic_ok else "UNAVAILABLE",
            "collection": engine.vector_store.collection_name,
            "total_vectors": vector_count
        },
        "knowledge_base": {
            "total_articles_memory": len(engine.laws_database),
            "pillars_covered": ["droit_social", "droit_numerique", "droit_civil"]
        },
        "local_llm": {
            "provider": "Ollama (Local/On-Premise)",
            "model": engine.ollama_model,
            "data_sovereignty": "100% Local (Conforme Loi 09-08)"
        },
        # Configuration servie : celle promue sous l'alias champion (MODEL_PATH), sinon les valeurs par défaut.
        "model_loaded": semantic_ok,
        "model": {
            "path": settings.model_path,
            "champion_loaded": bool(settings.champion),
            "registry_name": settings.champion.get("registered_model"),
            "version": settings.champion.get("version"),
            "similarity_threshold": settings.default_similarity_threshold,
            "top_k": settings.default_top_k,
            "use_llm": settings.use_llm,
        },
        "uptime_seconds": uptime
    }


@router.get(
    "/me",
    summary="Profil et habilitations RBAC de la clé d'API",
    response_model=APIUserProfile,
    status_code=status.HTTP_200_OK
)
async def get_my_profile(
    current_user: APIUserProfile = Depends(get_current_user)
) -> APIUserProfile:
    """Renvoie les droits et habilitations de l'utilisateur authentifié."""
    return current_user


@router.post(
    "/predict",
    response_model=AuditResponse,
    summary="Auditer un contrat (Route v1 protégée par RBAC)",
    status_code=status.HTTP_200_OK
)
async def predict_v1(
    request: AuditRequest,
    req_http: Request,
    current_user: APIUserProfile = Depends(get_current_user)
) -> AuditResponse:
    """
    Exécute l'audit contractuel complet :
    1. Validation de l'authentification (X-API-Key)
    2. Contrôle d'accès RBAC selon le pilier demandé
    3. Retrieval vectoriel sémantique bilingue
    4. Application du seuil d'abstention stricte
    5. Scoring mathématique du risque
    """
    # Vérification des habilitations RBAC
    check_pillar_permission(current_user, request.target_pillar)

    engine: Optional[LexiAuditEngine] = getattr(req_http.app.state, "engine", None)
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le moteur d'audit n'est pas prêt."
        )

    try:
        response = engine.auditer_document(
            document_title=request.document_title or "Contrat_Analyse",
            clauses=request.clauses,
            target_pillar=request.target_pillar,
            similarity_threshold=request.similarity_threshold
        )
        metrics_registry.record_audit_result(
            pillar=request.target_pillar.value,
            verdicts={
                "CONFORME": response.summary.compliant_count,
                "NON_CONFORME": response.summary.non_compliant_count,
                "INDETERMINE": response.summary.undetermined_count,
            },
        )
        return response
    except HTTPException:
        raise
    except Exception:
        raise _erreur_interne("Erreur durant l'exécution de l'audit juridique", req_http)


@router.post(
    "/audit",
    response_model=AuditResponse,
    summary="Alias de /predict (v1)",
    status_code=status.HTTP_200_OK
)
async def audit_alias_v1(
    request: AuditRequest,
    req_http: Request,
    current_user: APIUserProfile = Depends(get_current_user)
) -> AuditResponse:
    """Alias direct vers /predict."""
    return await predict_v1(request, req_http, current_user)


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Assistant Juridique Conversationnel & Vision Multimodale (Style ChatGPT/Claude)",
    status_code=status.HTTP_200_OK
)
async def chat_v1(
    request: ChatRequest,
    req_http: Request,
    current_user: APIUserProfile = Depends(get_current_user)
) -> ChatResponse:
    """
    Endpoint conversationnel multimodal :
    - Prend du texte ou une photo de contrat (Base64)
    - Extrait et audite les clauses automatiquement
    - Répond sous forme de dialogue fluide et motivé juridiquement
    """
    check_pillar_permission(current_user, request.target_pillar)

    engine: Optional[LexiAuditEngine] = getattr(req_http.app.state, "engine", None)
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le moteur d'audit n'est pas prêt."
        )

    try:
        return engine.traiter_message_chat(
            message=request.message,
            image_base64=request.image_base64,
            target_pillar=request.target_pillar,
            similarity_threshold=request.similarity_threshold
        )
    except HTTPException:
        raise
    except Exception:
        raise _erreur_interne("Erreur lors du traitement conversationnel", req_http)


@router.get(
    "/metrics",
    summary="Métriques d'observabilité JSON protégées par RBAC (TP 6)",
    status_code=status.HTTP_200_OK,
)
async def get_metrics_v1(
    current_user: APIUserProfile = Depends(get_current_user),
) -> Dict[str, Any]:
    """Renvoie l'instantané JSON des métriques HTTP et RAG (réservé ADMIN / AUDITEUR_GLOBAL)."""
    require_metrics_access(current_user)
    return metrics_registry.snapshot()

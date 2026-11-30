"""
========================================================================================
LEXIAUDIT MAROC - ROUTEUR VERSIONNÉ API V1 (API/V1/ROUTER.PY)
========================================================================================
Architecture : FastAPI APIRouter versionné (/api/v1), protégé par RBAC et X-API-Key.
========================================================================================
"""

import time
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Request

from api.schemas import AuditRequest, AuditResponse, ChatRequest, ChatResponse
from api.auth import get_current_user, check_pillar_permission, APIUserProfile, UserRole
from src.auditor import LexiAuditEngine
from src.config import settings
from src.monitoring import metrics_registry

router = APIRouter(prefix="", tags=["LexiAudit v1 (Protected)"])


@router.get(
    "/health",
    summary="Bilan de santé du système et métriques de conformité (v1)",
    status_code=status.HTTP_200_OK
)
async def health_check_v1(request: Request) -> Dict[str, Any]:
    """Endpoint public de contrôle de santé du moteur RAG et du service."""
    # Accès sécurisé au moteur d'audit depuis l'état de l'application
    engine: LexiAuditEngine = getattr(request.app.state, "engine", None)
    if not engine:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Le moteur d'audit LexiAudit n'est pas encore initialisé."
        )

    vector_count = engine.vector_store.collection.count()
    boot_time = getattr(request.app.state, "boot_time", time.time())
    uptime = round(time.time() - boot_time, 1)

    return {
        "status": "HEALTHY",
        "service": "LexiAudit Maroc Compliance API (v1)",
        "api_version": "1.0.0",
        "environment": settings.environment,
        "security": {
            "auth_scheme": "API Key (X-API-Key)",
            "rbac_enabled": True,
            "roles": ["ADMIN", "AUDITEUR_GLOBAL", "AUDITEUR_SOCIAL", "DPO_NUMERIQUE"]
        },
        "vector_store": {
            "status": "CONNECTED",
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

    engine: LexiAuditEngine = getattr(req_http.app.state, "engine", None)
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
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur durant l'exécution de l'audit juridique : {str(e)}"
        )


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

    engine: LexiAuditEngine = getattr(req_http.app.state, "engine", None)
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
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors du traitement conversationnel : {str(e)}"
        )


@router.get(
    "/metrics",
    summary="Métriques d'observabilité JSON protégées par RBAC (TP 6)",
    status_code=status.HTTP_200_OK,
)
async def get_metrics_v1(
    current_user: APIUserProfile = Depends(get_current_user),
) -> Dict[str, Any]:
    """Renvoie l'instantané JSON des métriques HTTP et RAG (réservé ADMIN / AUDITEUR_GLOBAL)."""
    if current_user.role not in (UserRole.ADMIN, UserRole.AUDITEUR_GLOBAL):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès refusé : les métriques globales sont réservées aux rôles ADMIN ou AUDITEUR_GLOBAL.",
        )
    return metrics_registry.snapshot()

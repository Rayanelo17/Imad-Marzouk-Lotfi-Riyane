"""
========================================================================================
LEXIAUDIT MAROC - MODULE D'AUTHENTIFICATION & CONTRÔLE D'ACCÈS RBAC (API/AUTH.PY)
========================================================================================
Architecture : Sécurisation par clé d'API (Header X-API-Key) et RBAC strict.
Rôles :
  - ADMIN            : Accès complet et sans restriction
  - AUDITEUR_GLOBAL  : Accès à tous les piliers d'audit
  - AUDITEUR_SOCIAL  : Accès restreint au Code du Travail (Loi 65-99)
  - DPO_NUMERIQUE    : Accès restreint à la Protection des Données (Loi 09-08)
========================================================================================
"""

import hmac
from enum import Enum
from typing import Optional, Set
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from src.config import settings
from api.schemas import PillarEnum


class UserRole(str, Enum):
    ADMIN = "ADMIN"
    AUDITEUR_GLOBAL = "AUDITEUR_GLOBAL"
    AUDITEUR_SOCIAL = "AUDITEUR_SOCIAL"
    DPO_NUMERIQUE = "DPO_NUMERIQUE"


class APIUserProfile(BaseModel):
    """Profil associé à la clé d'API validée."""
    api_key_masked: str = Field(..., description="Clé masquée pour logging")
    role: UserRole = Field(..., description="Rôle RBAC attribué")
    description: str = Field(..., description="Description des habilitations")
    allowed_pillars: Set[str] = Field(..., description="Ensemble des piliers autorisés")


# En-tête HTTP officiel pour la clé d'API
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


def get_api_profile(api_key: Optional[str]) -> APIUserProfile:
    """Valide la clé d'API et renvoie le profil utilisateur correspondant."""
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentification requise : L'en-tête 'X-API-Key' est manquant.",
            headers={"WWW-Authenticate": "ApiKey"}
        )

    # Cartographie des clés d'API configurées vers les rôles
    key_mapping = {
        settings.api_key_admin: (
            UserRole.ADMIN,
            "Administrateur Système LexiAudit (Tous droits réservés)",
            {"all", "droit_social", "droit_numerique", "droit_civil"}
        ),
        settings.api_key_global: (
            UserRole.AUDITEUR_GLOBAL,
            "Auditeur Juridique Senior (Accès multirisque global)",
            {"all", "droit_social", "droit_numerique", "droit_civil"}
        ),
        settings.api_key_social: (
            UserRole.AUDITEUR_SOCIAL,
            "Auditeur RH (Accès restreint au Code du Travail - Loi 65-99)",
            {"droit_social"}
        ),
        settings.api_key_numerique: (
            UserRole.DPO_NUMERIQUE,
            "Délégué à la Protection des Données (Accès restreint Loi 09-08 / CNDP)",
            {"droit_numerique"}
        ),
    }

    # Comparaison à temps constant : évite de deviner une clé caractère par caractère
    # en mesurant le temps de réponse (attaque temporelle).
    matched = None
    for configured_key, profile_data in key_mapping.items():
        if configured_key and hmac.compare_digest(api_key.encode("utf-8"), configured_key.encode("utf-8")):
            matched = profile_data
    if matched is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentification échouée : Clé d'API invalide ou révoquée.",
            headers={"WWW-Authenticate": "ApiKey"}
        )

    role, desc, pillars = matched
    masked = api_key[:4] + "..." + api_key[-4:] if len(api_key) >= 8 else "****"

    return APIUserProfile(
        api_key_masked=masked,
        role=role,
        description=desc,
        allowed_pillars=pillars
    )


async def get_current_user(
    api_key: Optional[str] = Security(API_KEY_HEADER)
) -> APIUserProfile:
    """Dépendance FastAPI principale pour authentifier chaque requête."""
    return get_api_profile(api_key)


def require_metrics_access(profile: APIUserProfile) -> None:
    """Réserve les métriques d'observabilité aux rôles ADMIN et AUDITEUR_GLOBAL."""
    if profile.role not in (UserRole.ADMIN, UserRole.AUDITEUR_GLOBAL):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès refusé : les métriques globales sont réservées aux rôles ADMIN ou AUDITEUR_GLOBAL.",
        )


def check_pillar_permission(profile: APIUserProfile, requested_pillar: PillarEnum) -> None:
    """
    Vérifie si le profil de l'utilisateur possède l'habilitation RBAC pour auditer le pilier demandé.
    Lève un HTTP 403 Forbidden en cas de violation d'accès.
    """
    if profile.role in (UserRole.ADMIN, UserRole.AUDITEUR_GLOBAL):
        return  # Accès total

    req_value = requested_pillar.value

    # Si l'utilisateur demande "all", il doit avoir accès à tous les piliers
    if req_value == "all":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Accès refusé (RBAC) : Le rôle '{profile.role.value}' n'est pas autorisé à auditer tous les piliers "
                f"en mode global. Piliers autorisés : {list(profile.allowed_pillars)}."
            )
        )

    if req_value not in profile.allowed_pillars:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                f"Accès refusé (RBAC) : Le rôle '{profile.role.value}' n'a pas l'habilitation pour auditer le pilier "
                f"'{req_value}'. Piliers autorisés : {list(profile.allowed_pillars)}."
            )
        )

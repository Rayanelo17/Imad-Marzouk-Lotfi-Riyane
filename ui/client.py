"""
========================================================================================
LEXIAUDIT MAROC - CLIENT API DÉDIÉ (UI/CLIENT.PY)
========================================================================================
Rôle : Encapsule les appels HTTP asynchrones et synchrones vers l'API FastAPI.
Standard Larhlimi (Slide 65) :
  "La page Streamlit n’interprète jamais un code HTTP,
   elle consomme une Réponse propre via un client dédié."
========================================================================================
"""

import os
import httpx
import logging
from typing import Dict, Any, Optional

from api.schemas import AuditResponse

# Messages d'erreur standardisés
MSG_INJOIGNABLE = "API injoignable : vérifiez que le serveur FastAPI tourne sur le port 8000."
MSG_TIMEOUT = "Délai d'attente dépassé (Timeout) : l'analyse a pris plus de 90s. Veuillez réduire le nombre de clauses."
MSG_REFUSE = "Requête refusée : le texte est trop court ou mal formaté."
MSG_NON_AUTORISE = "Accès refusé : votre clé API est invalide."
MSG_INTERDIT = "Droit insuffisant : votre rôle ne vous permet pas d'auditer ce pilier (Violation RBAC)."
MSG_ERREUR_INTERNE = "Erreur interne du moteur d'audit (Ollama/ChromaDB)."


class LexiAuditClient:
    """Client HTTP dédié consommant l'API LexiAudit sans exposer de codes HTTP bruts."""

    def __init__(self, base_url: Optional[str] = None, api_key: str = "lexi-admin-secret-key-2026"):
        resolved_url = base_url or os.getenv("LEXIAUDIT_API_URL", "http://127.0.0.1:8000")
        self.base_url = resolved_url.rstrip("/")
        self.headers = {"X-API-Key": api_key}

    def update_key(self, new_key: str) -> None:
        """Met à jour la clé API pour le contrôle d'accès RBAC."""
        self.headers["X-API-Key"] = new_key.strip()

    async def verifier_sante(self) -> Dict[str, Any]:
        """Interroge la route de santé /api/v1/health (ou /health)."""
        async with httpx.AsyncClient(timeout=5.0) as client:
            try:
                response = await client.get(f"{self.base_url}/api/v1/health")
                if response.status_code == 200:
                    return {"ok": True, "data": response.json()}
                elif response.status_code == 401:
                    return {"ok": False, "message": MSG_NON_AUTORISE}
                return {"ok": False, "message": f"Erreur API ({response.status_code})"}
            except httpx.RequestError:
                return {"ok": False, "message": MSG_INJOIGNABLE}

    async def verifier_profil(self) -> Dict[str, Any]:
        """Récupère le profil et les droits RBAC de la clé courante via /api/v1/me."""
        async with httpx.AsyncClient(timeout=5.0) as client:
            try:
                response = await client.get(f"{self.base_url}/api/v1/me", headers=self.headers)
                if response.status_code == 200:
                    return {"ok": True, "profil": response.json()}
                elif response.status_code == 401:
                    return {"ok": False, "message": MSG_NON_AUTORISE}
                return {"ok": False, "message": "Clé d'API non reconnue"}
            except httpx.RequestError:
                return {"ok": False, "message": MSG_INJOIGNABLE}

    async def lancer_audit(
        self,
        document_title: str,
        texte: str,
        pillar: str = "all",
        similarity_threshold: float = 0.65
    ) -> Dict[str, Any]:
        """Envoie une requête d'audit à l'API (/api/v1/predict) et renvoie un résultat typé."""
        clean_text = texte.strip()
        if len(clean_text) < 5:
            return {"ok": False, "message": MSG_REFUSE}

        # Découpage en paragraphes/clauses si l'utilisateur soumet plusieurs stipulations
        paragraphs = [p.strip() for p in clean_text.split("\n\n") if len(p.strip()) >= 5]
        if not paragraphs:
            paragraphs = [clean_text]

        clauses_payload = [{"id": f"clause_{idx+1}", "text": p} for idx, p in enumerate(paragraphs)]

        payload = {
            "document_title": document_title or "Contrat_Streamlit",
            "clauses": clauses_payload,
            "target_pillar": pillar,
            "similarity_threshold": similarity_threshold
        }

        async with httpx.AsyncClient(timeout=90.0) as client:
            try:
                response = await client.post(
                    f"{self.base_url}/api/v1/predict",
                    json=payload,
                    headers=self.headers
                )

                if response.status_code == 200:
                    data = response.json()
                    return {"ok": True, "resultat": AuditResponse(**data)}
                
                # Gestion fine des erreurs selon le code HTTP (Standard Larhlimi)
                elif response.status_code == 401:
                    return {"ok": False, "message": MSG_NON_AUTORISE}
                elif response.status_code == 403:
                    err_json = response.json().get("detail", MSG_INTERDIT)
                    return {"ok": False, "message": f"{MSG_INTERDIT}\n({err_json})"}
                elif response.status_code == 422:
                    return {"ok": False, "message": MSG_REFUSE}
                else:
                    return {"ok": False, "message": MSG_ERREUR_INTERNE}

            except httpx.ConnectError:
                return {"ok": False, "message": MSG_INJOIGNABLE}
            except httpx.TimeoutException:
                return {"ok": False, "message": MSG_TIMEOUT}
            except httpx.RequestError as exc:
                logging.error(f"Erreur de connexion : {exc}")
                return {"ok": False, "message": MSG_INJOIGNABLE}

    # Version synchrone simplifiée pour Streamlit
    def lancer_audit_sync(
        self,
        document_title: str,
        texte: str,
        pillar: str = "all",
        similarity_threshold: float = 0.65
    ) -> Dict[str, Any]:
        """Version synchrone native pour exécution directe dans le flux Streamlit."""
        import asyncio
        return asyncio.run(self.lancer_audit(document_title, texte, pillar, similarity_threshold))

    def verifier_sante_sync(self) -> Dict[str, Any]:
        """Version synchrone pour healthcheck dans Streamlit."""
        import asyncio
        return asyncio.run(self.verifier_sante())

    def verifier_profil_sync(self) -> Dict[str, Any]:
        """Version synchrone pour profil RBAC dans Streamlit."""
        import asyncio
        return asyncio.run(self.verifier_profil())

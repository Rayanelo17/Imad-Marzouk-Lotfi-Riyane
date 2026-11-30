"""
========================================================================================
LEXIAUDIT MAROC - SERVEUR D'EXPOSITION REST API (FASTAPI)
========================================================================================
Architecture : FastAPI v0.100+, Versioning v1, Sécurité RBAC, Client Web Statique.
Endpoints :
  - /api/v1/health   : Diagnostic système, Vector Store, modèles et disponibilité
  - /api/v1/me       : Profil et habilitations de la clé d'API
  - /api/v1/predict  : Audit juridique protégé par RBAC
  - /api/v1/audit    : Alias direct de /predict
  - / (Web Client)   : Interface Web interactive pour auditeurs
========================================================================================
"""

import sys
import os
import time
import uuid
from contextlib import asynccontextmanager
from typing import Dict, Any

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

from src.config import settings
from src.auditor import LexiAuditEngine
from src.monitoring import metrics_registry, log_http_event
from api.schemas import AuditRequest, AuditResponse
from api.auth import get_current_user, APIUserProfile
from api.v1.router import router as v1_router


# =====================================================================
# GESTION DU CYCLE DE VIE (LIFESPAN) - CHARGEMENT UNIQUE AU BOOT
# =====================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise le moteur d'audit et ChromaDB une seule fois au boot."""
    print("\n" + "=" * 70)
    print("🚀 DÉMARRAGE DE L'API LEXIAUDIT MAROC (LEGAL COMPLIANCE ENGINE)")
    print("=" * 70)
    start_time = time.time()
    
    engine = LexiAuditEngine(
        persist_directory=settings.chroma_persist_directory,
        master_json_path=settings.master_legal_json,
        ollama_url=settings.ollama_url,
        ollama_model=settings.ollama_model,
        ollama_timeout_seconds=settings.ollama_timeout_seconds
    )
    # Stockage propre sur app.state (conforme aux bonnes pratiques FastAPI)
    app.state.engine = engine
    app.state.boot_time = time.time()
    
    elapsed = round(time.time() - start_time, 2)
    print(f"✅ Moteur d'audit initialisé et opérationnel en {elapsed}s.")
    print(f"🛡️  Sécurité RBAC activée sur le préfixe {settings.api_v1_prefix}")
    print("=" * 70 + "\n")
    
    yield
    
    print("🛑 Arrêt de l'API LexiAudit. Libération des ressources.")


# =====================================================================
# INITIALISATION FASTAPI
# =====================================================================

app = FastAPI(
    title=settings.project_name,
    description=(
        "API d'audit de conformité contractuelle bilingue (Français/Arabe) pour le droit marocain. "
        "Intègre le Code du Travail (Loi 65-99), la Protection des Données (Loi 09-08) et le D.O.C. "
        "Versionnée (/api/v1), sécurisée par RBAC (X-API-Key) et 100% souveraine (Loi 09-08)."
    ),
    version="1.0.0",
    lifespan=lifespan
)

# Configuration CORS dynamique depuis .env
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    """Middleware TP 6 : traçabilité X-Request-ID, latence, métriques et logs JSON."""
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000.0

    metrics_registry.record_http_request(
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms,
    )
    log_http_event(
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status_code=response.status_code,
        duration_ms=duration_ms,
    )
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = f"{duration_ms:.2f}"
    return response


# =====================================================================
# MONTAGE DU ROUTEUR VERSIONNÉ (/api/v1)
# =====================================================================

app.include_router(v1_router, prefix=settings.api_v1_prefix)


# =====================================================================
# ROUTES RACINES (RÉTROCOMPATIBILITÉ & DIAGNOSTIC)
# =====================================================================

@app.get(
    "/metrics",
    summary="Exposition des métriques Prometheus (TP 6)",
    tags=["Observability"],
    response_class=PlainTextResponse,
)
async def prometheus_metrics() -> PlainTextResponse:
    """Expose les métriques système et RAG au format Prometheus text v0.0.4."""
    return PlainTextResponse(
        content=metrics_registry.to_prometheus(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


@app.get(
    "/health",
    summary="Bilan de santé (Redirection racine)",
    tags=["Root Diagnostic"]
)
async def health_check_root(request: Request) -> Dict[str, Any]:
    """Accès direct au diagnostic système."""
    from api.v1.router import health_check_v1
    return await health_check_v1(request)


@app.post(
    "/predict",
    response_model=AuditResponse,
    summary="Auditer un contrat (Redirection protégée)",
    tags=["Root Diagnostic"]
)
async def predict_root(
    request: AuditRequest,
    req_http: Request,
    current_user: APIUserProfile = Depends(get_current_user)
) -> AuditResponse:
    """Accès racine protégé redirigeant vers l'implémentation v1."""
    from api.v1.router import predict_v1
    return await predict_v1(request, req_http, current_user)


@app.post(
    "/audit",
    response_model=AuditResponse,
    summary="Alias de /predict",
    tags=["Root Diagnostic"]
)
async def audit_root(
    request: AuditRequest,
    req_http: Request,
    current_user: APIUserProfile = Depends(get_current_user)
) -> AuditResponse:
    return await predict_root(request, req_http, current_user)


# =====================================================================
# SERVICE DU CLIENT WEB (HTML/JS/CSS STATIQUES)
# =====================================================================

from fastapi.responses import RedirectResponse

@app.get("/", summary="Redirection vers le Client Web", include_in_schema=False)
async def root_redirect():
    """Redirige la racine vers l'interface Web d'audit."""
    return RedirectResponse(url="/client/")

web_dir = os.path.join(ROOT_DIR, "web")
if os.path.exists(web_dir):
    app.mount("/client", StaticFiles(directory=web_dir, html=True), name="web_client")


# =====================================================================
# POINTS D'ENTRÉE DU PACKAGE (CLI & PACKAGING PYPROJECT.TOML)
# =====================================================================

def start_server():
    """Point d'entrée CLI 'lexiaudit-server' : Démarre le serveur API FastAPI."""
    import uvicorn
    print("=" * 70)
    print("🚀 DÉMARRAGE DU SERVEUR LEXIAUDIT API (PORT 8000)")
    print("=" * 70)
    uvicorn.run("api.main:app", host="127.0.0.1", port=8000, reload=False)


def start_cli():
    """Point d'entrée CLI principal 'lexiaudit' : Audit direct en ligne de commande."""
    import argparse
    from src.auditor import LexiAuditEngine
    from api.schemas import ClauseToAudit

    parser = argparse.ArgumentParser(
        prog="lexiaudit",
        description="🏛️ LexiAudit Maroc - Moteur d'Audit Juridique Bilingue (Droit Marocain)"
    )
    parser.add_argument("clause", nargs="?", help="Clause contractuelle à auditer")
    parser.add_argument("--server", action="store_true", help="Démarrer le serveur API FastAPI (port 8000)")
    parser.add_argument("--ui", action="store_true", help="Démarrer l'interface utilisateur Streamlit (port 8501)")
    parser.add_argument("--pillar", default="all", choices=["droit_social", "droit_numerique", "droit_civil", "all"], help="Pilier cible")
    args = parser.parse_args()

    if args.server:
        start_server()
        return

    if args.ui:
        from ui.app import start_ui
        start_ui()
        return

    if not args.clause:
        print("=" * 70)
        print("🏛️ LEXIAUDIT MAROC - OUTIL D'AUDIT EN LIGNE DE COMMANDE (CLI)")
        print("=" * 70)
        print("Usage:")
        print("  lexiaudit \"En contrepartie, le salarié percevra 2200 MAD net.\"")
        print("  lexiaudit --server     (Démarre l'API FastAPI)")
        print("  lexiaudit --ui         (Démarre l'interface Streamlit)")
        print("=" * 70)
        return

    print("🧠 Analyse de la clause selon la législation marocaine...")
    engine = LexiAuditEngine()
    res = engine.auditer_document("CLI_Audit", [ClauseToAudit(id="cli_1", text=args.clause)])
    finding = res.findings[0]

    icon = "✅" if finding.verdict.value == "CONFORME" else "🚨"
    print(f"\n{icon} VERDICT : {finding.verdict.value} (Sévérité : {finding.severity.value})")
    if finding.legal_basis:
        lb = finding.legal_basis
        print(f"🏛️ BASE LÉGALE : {lb.law_name} ({lb.canonical_id}) — Pertinence : {lb.similarity_score*100:.1f}%")
        print(f"🇫🇷 {lb.title_fr} : {lb.text_fr[:160]}...")
        if lb.text_ar:
            print(f"🇲🇦 {lb.title_ar} : {lb.text_ar[:160]}...")
    print(f"\n⚖️ MOTIVATION : {finding.explanation}")
    print(f"💡 RECOMMANDATION : {finding.recommendation}\n")


if __name__ == "__main__":
    start_server()

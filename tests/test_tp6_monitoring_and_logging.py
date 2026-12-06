"""
========================================================================================
BANC DE TESTS AUTOMATISÉS TP 6 : OBSERVABILITÉ, LOGS JSON & MONITORING (+6 TESTS)
========================================================================================
Validation du TP 6 :
  1. Headers de traçabilité et latence (X-Request-ID, X-Process-Time-Ms)
  2. Propagation d'un X-Request-ID fourni par le client
  3. Exposition des métriques au format Prometheus (GET /metrics)
  4. Contrôle d'accès RBAC sur GET /api/v1/metrics (401, 403, 200)
  5. Suivi des métriques métier RAG après un audit (verdicts & abstention)
  6. Formatage JSON structuré des logs d'observabilité
========================================================================================
"""

import json
import logging
import os
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.main import app
from src.config import settings
from src.monitoring import JsonLogFormatter


def test_01_observability_headers_present():
    """Vérifie que chaque réponse contient X-Request-ID et X-Process-Time-Ms."""
    with TestClient(app) as client:
        resp = client.get("/health")
        assert resp.status_code == 200
        assert "X-Request-ID" in resp.headers
        assert len(resp.headers["X-Request-ID"]) >= 8
        assert "X-Process-Time-Ms" in resp.headers
        assert float(resp.headers["X-Process-Time-Ms"]) >= 0.0


def test_02_request_id_propagation():
    """Vérifie la propagation d'un X-Request-ID fourni par l'appelant."""
    custom_id = "trace-tp6-lexi-2026"
    with TestClient(app) as client:
        resp = client.get("/health", headers={"X-Request-ID": custom_id})
        assert resp.status_code == 200
        assert resp.headers.get("X-Request-ID") == custom_id


def test_03_prometheus_metrics_endpoint():
    """Vérifie l'exposition Prometheus text/plain sur GET /metrics."""
    with TestClient(app) as client:
        client.get("/health")
        resp = client.get("/metrics", headers={"X-API-Key": settings.api_key_admin})
        assert resp.status_code == 200
        assert "text/plain" in resp.headers.get("content-type", "")
        body = resp.text
        assert "lexiaudit_uptime_seconds" in body
        assert "lexiaudit_http_requests_total" in body
        assert "lexiaudit_http_request_duration_ms_avg" in body
        assert "lexiaudit_audit_clauses_total" in body
        assert "lexiaudit_rag_abstention_rate" in body


def test_03b_prometheus_metrics_requires_privileged_key():
    """/metrics n'est pas public par défaut : 401 sans clé, 403 pour un rôle restreint."""
    with TestClient(app) as client:
        assert client.get("/metrics").status_code == 401
        resp = client.get("/metrics", headers={"X-API-Key": settings.api_key_social})
        assert resp.status_code == 403


def test_04_v1_metrics_rbac_protection():
    """Vérifie la protection RBAC sur GET /api/v1/metrics."""
    with TestClient(app) as client:
        resp_unauth = client.get("/api/v1/metrics")
        assert resp_unauth.status_code == 401

        resp_social = client.get(
            "/api/v1/metrics",
            headers={"X-API-Key": settings.api_key_social},
        )
        assert resp_social.status_code == 403

        resp_admin = client.get(
            "/api/v1/metrics",
            headers={"X-API-Key": settings.api_key_admin},
        )
        assert resp_admin.status_code == 200
        data = resp_admin.json()
        assert "http" in data
        assert "audit_rag" in data


def test_05_audit_updates_rag_metrics():
    """Vérifie que POST /api/v1/predict incrémente les métriques RAG."""
    with TestClient(app) as client:
        before = client.get(
            "/api/v1/metrics",
            headers={"X-API-Key": settings.api_key_admin},
        ).json()["audit_rag"]["total_clauses_audited"]

        payload = {
            "document_title": "Test_TP6_Metrics",
            "target_pillar": "all",
            "similarity_threshold": 0.65,
            "clauses": [
                {
                    "id": "c1",
                    "text": "Le salarié percevra un salaire mensuel de 2200 MAD net.",
                },
                {
                    "id": "c2",
                    "text": "Recette de cuisine : mélanger la farine et le lait.",
                },
            ],
        }
        resp = client.post(
            "/api/v1/predict",
            json=payload,
            headers={"X-API-Key": settings.api_key_admin},
        )
        assert resp.status_code == 200

        after = client.get(
            "/api/v1/metrics",
            headers={"X-API-Key": settings.api_key_admin},
        ).json()["audit_rag"]["total_clauses_audited"]

        assert after >= before + 2


def test_06_json_log_formatter_output():
    """Vérifie que JsonLogFormatter produit du JSON valide avec les champs attendus."""
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="lexiaudit.observability",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="http_request",
        args=(),
        exc_info=None,
    )
    record.extra_fields = {
        "request_id": "req-123",
        "method": "GET",
        "path": "/health",
        "status_code": 200,
        "latency_ms": 1.23,
    }
    formatted = formatter.format(record)
    parsed = json.loads(formatted)
    assert parsed["message"] == "http_request"
    assert parsed["request_id"] == "req-123"
    assert parsed["status_code"] == 200
    assert "timestamp" in parsed

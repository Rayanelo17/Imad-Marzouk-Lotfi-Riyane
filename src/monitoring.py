"""
========================================================================================
LEXIAUDIT MAROC - MODULE D'OBSERVABILITÉ, JOURNALISATION & MÉTRIQUES (SRC/MONITORING.PY)
========================================================================================
TP 6 : Monitoring, journalisation structurée JSON et exposition métriques Prometheus.
Permet de suivre :
  - La latence des requêtes HTTP (X-Process-Time-Ms) et la traçabilité (X-Request-ID)
  - Le volume de requêtes par route et statut HTTP
  - Les métriques métier RAG : verdicts CONFORME / NON_CONFORME / INDETERMINE (abstention)
========================================================================================
"""

import json
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional


class JsonLogFormatter(logging.Formatter):
    """Formateur de logs structurés au format JSON (une ligne par événement)."""

    def format(self, record: logging.LogRecord) -> str:
        log_entry: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            log_entry.update(extra_fields)
        return json.dumps(log_entry, ensure_ascii=False)


def get_structured_logger(name: str = "lexiaudit.observability") -> logging.Logger:
    """Retourne un logger configuré avec sortie JSON structurée."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(JsonLogFormatter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


class MetricsRegistry:
    """Registre thread-safe de métriques HTTP et métier RAG (compatible Prometheus)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._start_time = time.time()
        self.http_requests_total: Dict[str, int] = {}
        self.http_errors_total: int = 0
        self.duration_ms_sum: float = 0.0
        self.duration_ms_count: int = 0
        self.duration_ms_max: float = 0.0
        self.audit_requests_by_pillar: Dict[str, int] = {}
        self.audit_verdicts_total: Dict[str, int] = {
            "CONFORME": 0,
            "NON_CONFORME": 0,
            "INDETERMINE": 0,
        }

    def record_http_request(
        self,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float,
    ) -> None:
        """Enregistre une requête HTTP et sa latence."""
        key = f'{method.upper()}:{path}:{status_code}'
        with self._lock:
            self.http_requests_total[key] = self.http_requests_total.get(key, 0) + 1
            if status_code >= 400:
                self.http_errors_total += 1
            self.duration_ms_sum += duration_ms
            self.duration_ms_count += 1
            if duration_ms > self.duration_ms_max:
                self.duration_ms_max = duration_ms

    def record_audit_result(self, pillar: str, verdicts: Dict[str, int]) -> None:
        """Enregistre les métriques métier d'un audit contractuel."""
        with self._lock:
            self.audit_requests_by_pillar[pillar] = (
                self.audit_requests_by_pillar.get(pillar, 0) + 1
            )
            for verdict, count in verdicts.items():
                if count > 0:
                    self.audit_verdicts_total[verdict] = (
                        self.audit_verdicts_total.get(verdict, 0) + count
                    )

    def snapshot(self) -> Dict[str, Any]:
        """Retourne un instantané JSON des métriques courantes."""
        with self._lock:
            total_requests = sum(self.http_requests_total.values())
            avg_latency = (
                round(self.duration_ms_sum / self.duration_ms_count, 2)
                if self.duration_ms_count > 0
                else 0.0
            )
            total_clauses = sum(self.audit_verdicts_total.values())
            abstention_rate = (
                round(self.audit_verdicts_total.get("INDETERMINE", 0) / total_clauses, 4)
                if total_clauses > 0
                else 0.0
            )
            return {
                "uptime_seconds": round(time.time() - self._start_time, 1),
                "http": {
                    "total_requests": total_requests,
                    "total_errors": self.http_errors_total,
                    "avg_latency_ms": avg_latency,
                    "max_latency_ms": round(self.duration_ms_max, 2),
                    "by_route": dict(self.http_requests_total),
                },
                "audit_rag": {
                    "total_clauses_audited": total_clauses,
                    "verdicts": dict(self.audit_verdicts_total),
                    "abstention_rate": abstention_rate,
                    "requests_by_pillar": dict(self.audit_requests_by_pillar),
                },
            }

    def to_prometheus(self) -> str:
        """Exporte les métriques au format texte Prometheus (v0.0.4)."""
        snap = self.snapshot()
        lines = [
            "# HELP lexiaudit_uptime_seconds Temps de fonctionnement du service en secondes",
            "# TYPE lexiaudit_uptime_seconds gauge",
            f"lexiaudit_uptime_seconds {snap['uptime_seconds']}",
            "# HELP lexiaudit_http_requests_total Nombre total de requetes HTTP par route",
            "# TYPE lexiaudit_http_requests_total counter",
        ]
        for key, count in snap["http"]["by_route"].items():
            method, path, code = key.split(":", 2)
            lines.append(
                f'lexiaudit_http_requests_total{{method="{method}",path="{path}",status="{code}"}} {count}'
            )

        lines.extend([
            "# HELP lexiaudit_http_errors_total Nombre total d'erreurs HTTP (4xx/5xx)",
            "# TYPE lexiaudit_http_errors_total counter",
            f"lexiaudit_http_errors_total {snap['http']['total_errors']}",
            "# HELP lexiaudit_http_request_duration_ms_avg Latence moyenne des requetes HTTP en ms",
            "# TYPE lexiaudit_http_request_duration_ms_avg gauge",
            f"lexiaudit_http_request_duration_ms_avg {snap['http']['avg_latency_ms']}",
            "# HELP lexiaudit_audit_clauses_total Nombre de clauses auditees par verdict RAG",
            "# TYPE lexiaudit_audit_clauses_total counter",
        ])
        for verdict, count in snap["audit_rag"]["verdicts"].items():
            lines.append(f'lexiaudit_audit_clauses_total{{verdict="{verdict}"}} {count}')

        lines.extend([
            "# HELP lexiaudit_rag_abstention_rate Taux d'abstention stricte (INDETERMINE)",
            "# TYPE lexiaudit_rag_abstention_rate gauge",
            f"lexiaudit_rag_abstention_rate {snap['audit_rag']['abstention_rate']}",
        ])
        return "\n".join(lines) + "\n"


# Instances globales partagées par l'API
metrics_registry = MetricsRegistry()
observability_logger = get_structured_logger()


def log_http_event(
    request_id: str,
    method: str,
    path: str,
    status_code: int,
    duration_ms: float,
    extra: Optional[Dict[str, Any]] = None,
) -> None:
    """Émet un log structuré pour une requête HTTP."""
    fields: Dict[str, Any] = {
        "request_id": request_id,
        "method": method,
        "path": path,
        "status_code": status_code,
        "latency_ms": round(duration_ms, 2),
    }
    if extra:
        fields.update(extra)
    observability_logger.info("http_request", extra={"extra_fields": fields})

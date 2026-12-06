"""
Test de réception TP6 : 9 contrôles sur la pile Docker Compose démarrée.

  python scripts/smoke_test.py            (démarre la pile avec docker compose up -d --wait)
  python scripts/smoke_test.py --no-up    (la pile est déjà démarrée)

La clé API_KEY_ADMIN est lue dans l'environnement ou dans .env (jamais affichée).
Code de retour : 0 si 9/9, 1 sinon.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

API = os.getenv("SMOKE_API_URL", "http://localhost:8000")
UI = os.getenv("SMOKE_UI_URL", "http://localhost:8501")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cle_admin() -> str:
    if os.getenv("API_KEY_ADMIN"):
        return os.environ["API_KEY_ADMIN"]
    env_path = os.path.join(ROOT, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith("API_KEY_ADMIN="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def http(method: str, url: str, body: Optional[Dict[str, Any]] = None, timeout: int = 120) -> Tuple[int, Any]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Content-Type": "application/json", "X-API-Key": cle_admin(),
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8")
            return r.status, (json.loads(raw) if raw.strip().startswith(("{", "[")) else raw)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def compose(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["docker", "compose", *args], cwd=ROOT, capture_output=True, text=True)


def audit(texte: str) -> str:
    code, res = http("POST", f"{API}/api/v1/predict", {"document_title": "smoke", "clauses": [{"text": texte}]})
    if code != 200 or not isinstance(res, dict):
        return f"HTTP {code}"
    findings = res.get("findings") or res.get("results") or []
    return str(findings[0].get("verdict")) if findings else "aucun résultat"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-up", action="store_true")
    args = parser.parse_args()

    checks: List[Tuple[str, Callable[[], Tuple[bool, str]]]] = []

    def up() -> Tuple[bool, str]:
        if args.no_up:
            ps = compose("ps", "--format", "json")
            return ("healthy" in ps.stdout), "pile déjà démarrée"
        r = compose("up", "-d", "--wait", "api", "ui")
        return r.returncode == 0, (r.stderr.strip().splitlines() or ["api et ui healthy"])[-1]

    def health() -> Tuple[bool, str]:
        code, res = http("GET", f"{API}/health")
        return code == 200, f"HTTP {code}, statut {res.get('status') if isinstance(res, dict) else '?'}"

    def model_loaded() -> Tuple[bool, str]:
        code, res = http("GET", f"{API}/api/v1/health")
        ok = code == 200 and isinstance(res, dict) and res.get("model_loaded") is True
        m = res.get("model", {}) if isinstance(res, dict) else {}
        return ok, f"index chargé={res.get('model_loaded') if isinstance(res, dict) else '?'}, champion v{m.get('version')}"

    def non_conforme() -> Tuple[bool, str]:
        v = audit("Le salarié percevra un salaire mensuel net de 1 500 MAD.")
        return v == "NON_CONFORME", f"verdict {v}"

    def conforme() -> Tuple[bool, str]:
        v = audit("Le salarié percevra un salaire mensuel brut de 6 000 MAD.")
        return v == "CONFORME", f"verdict {v}"

    def texte_vide() -> Tuple[bool, str]:
        code, _ = http("POST", f"{API}/api/v1/predict", {"document_title": "smoke", "clauses": [{"text": ""}]})
        return code == 422, f"HTTP {code}"

    def streamlit() -> Tuple[bool, str]:
        code, _ = http("GET", f"{UI}/_stcore/health")
        return code == 200, f"HTTP {code}"

    def non_root() -> Tuple[bool, str]:
        r = compose("exec", "-T", "api", "id", "-u")
        uid = r.stdout.strip()
        return r.returncode == 0 and uid not in ("", "0"), f"uid {uid or '?'}"

    def pas_de_env() -> Tuple[bool, str]:
        r = compose("exec", "-T", "api", "sh", "-c", "test ! -e /app/.env && test ! -d /app/.venv")
        return r.returncode == 0, "ni .env ni .venv dans /app" if r.returncode == 0 else ".env ou .venv présent"

    checks = [
        ("compose up --wait (api, ui healthy)", up),
        ("GET /health = 200", health),
        ("index vectoriel et champion chargés", model_loaded),
        ("clause sous le SMIG -> NON_CONFORME", non_conforme),
        ("clause au-dessus du SMIG -> CONFORME", conforme),
        ("texte vide -> 422", texte_vide),
        ("Streamlit /_stcore/health = 200", streamlit),
        ("conteneur api non-root", non_root),
        ("pas de .env ni .venv dans l'image", pas_de_env),
    ]
    reussis = 0
    for i, (nom, fn) in enumerate(checks, 1):
        try:
            ok, detail = fn()
        except Exception as e:  # un contrôle en échec ne doit pas interrompre les suivants
            ok, detail = False, f"{type(e).__name__}: {e}"
        reussis += ok
        print(f"[{'OK' if ok else 'ÉCHEC':5s}] {i}. {nom} - {detail}")
    print(f"\nRésultat : {reussis}/{len(checks)}")
    return 0 if reussis == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())

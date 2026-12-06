"""
Tests de conformité TP6 (repris des contrôles d'appliquer_tp6.py) : Dockerfile en deux étapes,
ordre des couches, absence de secrets, Compose (volumes, MODEL_PATH, env_file, profil tracking).
"""

import os
import re

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _lire(nom: str) -> str:
    with open(os.path.join(ROOT, nom), "r", encoding="utf-8") as f:
        return f.read()


DOCKERFILE = _lire("Dockerfile")
INSTRUCTIONS = [ligne.strip() for ligne in DOCKERFILE.splitlines() if ligne.strip() and not ligne.strip().startswith("#")]
COMPOSE = yaml.safe_load(_lire("docker-compose.yml"))


def test_from_slim_avec_version_figee():
    froms = [i for i in INSTRUCTIONS if i.startswith("FROM ")]
    assert froms and all(re.match(r"FROM python:\d+\.\d+\.\d+-slim", f) for f in froms)


def test_deux_etapes_avec_copy_from():
    assert len([i for i in INSTRUCTIONS if i.startswith("FROM ")]) >= 2
    assert any(i.startswith("COPY --from=builder") for i in INSTRUCTIONS)


def test_aucun_secret_dans_env_ou_arg():
    for i in INSTRUCTIONS:
        if i.startswith(("ENV", "ARG")):
            assert not re.search(r"(KEY|SECRET|TOKEN|PASSWORD)", i, re.IGNORECASE), i


def test_ordre_requirements_pip_puis_code():
    idx_req = next(n for n, i in enumerate(INSTRUCTIONS) if "COPY requirements.txt" in i)
    idx_pip = next(n for n, i in enumerate(INSTRUCTIONS) if "pip install" in i)
    idx_code = next(n for n, i in enumerate(INSTRUCTIONS) if re.match(r"COPY .*src/", i))
    assert idx_req < idx_pip < idx_code


def test_pip_sans_cache_utilisateur_non_root_healthcheck_cmd_exec():
    assert "--no-cache-dir" in DOCKERFILE
    users = [i for i in INSTRUCTIONS if i.startswith("USER ")]
    assert users and users[-1] != "USER root"
    assert any(i.startswith("HEALTHCHECK") for i in INSTRUCTIONS)
    assert 'CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]' in INSTRUCTIONS


def test_compose_services_volumes_et_configuration():
    services = COMPOSE["services"]
    api, ui = services["api"], services["ui"]
    assert "./models:/models:ro" in api["volumes"]
    assert "8000:8000" in api["ports"]
    assert "MODEL_PATH=/models/champion.json" in api["environment"]
    assert api["env_file"]
    assert ui["depends_on"]["api"]["condition"] == "service_healthy"
    assert "API_URL=http://api:8000" in ui["environment"]


def test_service_mlflow_sous_profil_tracking():
    assert COMPOSE["services"]["mlflow"]["profiles"] == ["tracking"]


def test_dockerignore_et_gitignore():
    dockerignore = _lire(".dockerignore").splitlines()
    for motif in (".git/", ".venv/", ".env", "__pycache__/", "chroma_db/", "models/"):
        assert motif in dockerignore, motif
    assert ".env" in _lire(".gitignore").splitlines()


def test_etapes_intermediaires_et_image_autonome_presentes():
    for nom in ("etapes/Dockerfile.v1", "etapes/Dockerfile.v2", "Dockerfile.autonome", "Dockerfile.autonome.dockerignore"):
        assert os.path.exists(os.path.join(ROOT, nom)), nom
    assert "models/" not in _lire("Dockerfile.autonome.dockerignore").splitlines()


def test_dependances_figees():
    lignes = [ligne for ligne in _lire("requirements.txt").splitlines() if ligne and not ligne.startswith(("#", "--"))]
    assert lignes and all("==" in ligne for ligne in lignes)

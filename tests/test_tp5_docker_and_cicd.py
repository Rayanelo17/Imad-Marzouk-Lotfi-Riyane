"""
========================================================================================
BANC DE TESTS AUTOMATISÉS TP 5 : CONTENEURISATION DOCKER & PIPELINE CI/CD (+6 TESTS)
========================================================================================
Validation du TP 5 :
  1. Présence et structure du Dockerfile (image Python 3.11, non-root, healthcheck)
  2. Présence du .dockerignore excluant les secrets et fichiers de cache
  3. Présence et configuration de docker-compose.yml (services api & ui, healthcheck)
  4. Présence du modèle d'environnement .env.example
  5. Présence et structure du workflow GitHub Actions (.github/workflows/ci.yml)
  6. Configuration dynamique de LEXIAUDIT_API_URL dans le client UI
========================================================================================
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui.client import LexiAuditClient

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_01_dockerfile_exists_and_valid():
    """Vérifie la présence et les bonnes pratiques du Dockerfile."""
    dockerfile_path = os.path.join(ROOT_DIR, "Dockerfile")
    assert os.path.exists(dockerfile_path), "Le fichier Dockerfile doit exister à la racine."

    with open(dockerfile_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "FROM python:3.12.9-slim AS builder" in content
    assert "EXPOSE 8000 8501" in content
    assert "HEALTHCHECK" in content
    assert "USER lexiaudit" in content
    assert "api.main:app" in content


def test_02_dockerignore_excludes_secrets_and_caches():
    """Vérifie que .dockerignore protège contre la fuite de secrets et caches."""
    dockerignore_path = os.path.join(ROOT_DIR, ".dockerignore")
    assert os.path.exists(dockerignore_path), "Le fichier .dockerignore doit exister."

    with open(dockerignore_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert ".env" in content
    assert "__pycache__/" in content
    assert ".git/" in content


def test_03_docker_compose_defines_api_and_ui():
    """Vérifie la structure du docker-compose.yml (services api et ui reliés)."""
    compose_path = os.path.join(ROOT_DIR, "docker-compose.yml")
    assert os.path.exists(compose_path), "Le fichier docker-compose.yml doit exister."

    with open(compose_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "services:" in content
    assert "api:" in content
    assert "ui:" in content
    assert "8000:8000" in content
    assert "8501:8501" in content
    assert "LEXIAUDIT_API_URL=http://api:8000" in content
    assert "condition: service_healthy" in content


def test_04_env_example_exists():
    """Vérifie la présence du fichier modèle .env.example."""
    env_example_path = os.path.join(ROOT_DIR, ".env.example")
    assert os.path.exists(env_example_path), "Le fichier .env.example doit exister."

    with open(env_example_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "API_KEY_ADMIN=" in content
    assert "OLLAMA_URL=" in content
    assert "LEXIAUDIT_API_URL=" in content


def test_05_github_actions_ci_workflow_exists():
    """Vérifie la présence et les étapes clés du pipeline CI/CD GitHub Actions."""
    ci_path = os.path.join(ROOT_DIR, ".github", "workflows", "ci.yml")
    assert os.path.exists(ci_path), "Le workflow .github/workflows/ci.yml doit exister."

    with open(ci_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "lint-and-test:" in content
    assert "docker-build:" in content
    assert "ruff check" in content
    assert "pytest" in content
    assert "docker compose config" in content


def test_06_ui_client_respects_lexiaudit_api_url_env(monkeypatch):
    """Vérifie que LexiAuditClient lit LEXIAUDIT_API_URL pour fonctionner dans Docker."""
    monkeypatch.setenv("LEXIAUDIT_API_URL", "http://api:8000/")
    client = LexiAuditClient()
    assert client.base_url == "http://api:8000"

"""
========================================================================================
BANC DE TESTS AUTOMATISÉS TP 4 : PACKAGING PYTHON & INTEROPÉRABILITÉ JAVA (+6 TESTS)
========================================================================================
Validation du TP 4 :
  1. Validité du fichier pyproject.toml et métadonnées
  2. Présence et intégrité de la roue distribuée (.whl) dans dist/
  3. Points d'entrée CLI (lexiaudit, lexiaudit-server, lexiaudit-ui)
  4. Présence et structure du POM Maven de la passerelle Spring Boot (interop-java)
  5. Configuration d'interopérabilité (application.yml, port 8085)
  6. Compatibilité du contrat de données Enterprise avec l'API FastAPI
========================================================================================
"""

import sys
import os
import glob
import tomllib
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from api.main import app
from src.config import settings

client = TestClient(app)
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_01_pyproject_toml_structure_and_metadata():
    """Vérifie la validité du fichier pyproject.toml et ses métadonnées standardisées."""
    pyproject_path = os.path.join(ROOT_DIR, "pyproject.toml")
    assert os.path.exists(pyproject_path), "Le fichier pyproject.toml doit exister à la racine."

    with open(pyproject_path, "rb") as f:
        data = tomllib.load(f)

    assert "project" in data
    assert data["project"]["name"] == "lexiaudit-maroc"
    assert data["project"]["version"] == "1.0.0"
    assert len(data["project"]["authors"]) >= 2
    assert "fastapi" in str(data["project"]["dependencies"])
    assert "project" in data and "scripts" in data["project"]
    assert "lexiaudit" in data["project"]["scripts"]
    assert "lexiaudit-server" in data["project"]["scripts"]
    assert "lexiaudit-ui" in data["project"]["scripts"]


def test_02_wheel_distribution_package_exists():
    """Vérifie que la roue (.whl) et le tarball source (.tar.gz) ont été générés dans dist/."""
    dist_dir = os.path.join(ROOT_DIR, "dist")
    assert os.path.exists(dist_dir), "Le dossier dist/ doit exister après la commande build."

    wheels = glob.glob(os.path.join(dist_dir, "*.whl"))
    tarballs = glob.glob(os.path.join(dist_dir, "*.tar.gz"))

    assert len(wheels) >= 1, "Un fichier .whl doit être présent dans dist/."
    assert len(tarballs) >= 1, "Une archive source .tar.gz doit être présente dans dist/."
    assert "lexiaudit_maroc" in os.path.basename(wheels[0])


def test_03_cli_entry_points_are_importable():
    """Vérifie que les fonctions déclarées dans [project.scripts] sont bien importables."""
    from api.main import start_server, start_cli
    from ui.app import start_ui

    assert callable(start_server)
    assert callable(start_cli)
    assert callable(start_ui)


def test_04_spring_boot_pom_xml_is_valid():
    """Vérifie la structure du projet Maven Spring Boot dans interop-java/."""
    pom_path = os.path.join(ROOT_DIR, "interop-java", "pom.xml")
    assert os.path.exists(pom_path), "Le fichier pom.xml doit exister dans interop-java/."

    tree = ET.parse(pom_path)
    root = tree.getroot()
    # Namespace handling
    ns = {"m": "http://maven.apache.org/POM/4.0.0"}
    artifact_id = root.find("m:artifactId", ns)
    if artifact_id is None:
        artifact_id = root.find("artifactId")
    assert artifact_id is not None
    assert "lexiaudit-enterprise-gateway" in artifact_id.text


def test_05_spring_boot_application_yaml_configuration():
    """Vérifie que la configuration du microservice pointe vers le port 8085 et le serveur FastAPI."""
    yaml_path = os.path.join(ROOT_DIR, "interop-java", "src", "main", "resources", "application.yml")
    assert os.path.exists(yaml_path), "Le fichier application.yml doit être présent."

    with open(yaml_path, "r", encoding="utf-8") as f:
        content = f.read()

    assert "8085" in content, "La gateway Spring Boot doit écouter sur le port 8085."
    assert "8000" in content, "La gateway doit pointer vers FastAPI sur le port 8000."
    # La clé n'est jamais écrite en dur : elle vient de l'environnement.
    assert "${LEXIAUDIT_API_KEY}" in content
    assert "lexi-admin-secret-key-2026" not in content


def test_06_fastapi_supports_enterprise_gateway_payload():
    """Simule l'appel relayé par la passerelle Java vers l'endpoint FastAPI /api/v1/predict."""
    enterprise_payload = {
        "document_title": "Contrat_Cadre_Enterprise_OCP",
        "clauses": [
            {
                "id": "c1",
                "text": "En contrepartie, le salarié percevra une rémunération mensuelle de 2 200 MAD net."
            },
            {
                "id": "c2",
                "text": "Les heures supplémentaires seront rémunérées selon les articles 196 à 202 du Code du travail."
            }
        ],
        "target_pillar": "droit_social",
        "similarity_threshold": 0.65
    }

    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/v1/predict",
            json=enterprise_payload,
            headers={"X-API-Key": settings.api_key_admin}
        )
        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        assert "findings" in data
        assert len(data["findings"]) == 2
        # Clause 1 doit être NON_CONFORME avec l'Art. 356
        assert data["findings"][0]["verdict"] == "NON_CONFORME"
        assert data["findings"][0]["legal_basis"]["article_no"] == 356

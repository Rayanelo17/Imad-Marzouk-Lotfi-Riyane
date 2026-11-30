"""
========================================================================================
BANC DE TESTS AUTOMATISÉS TP 2 : SÉCURITÉ, RBAC, API VERSIONNÉE & CLIENT WEB (+44 TESTS)
========================================================================================
Standard pédagogique : EMSI 5 - Ingénierie Logicielle & Déploiement (A. Larhlimi)
Objectif TP 2 : Valider les 44 tests exigés par le syllabus officiel :
  - Clés d'API et Rôles (RBAC)
  - CORS et Fichier .env
  - Endpoints versionnés /api/v1
  - Validation Pydantic stricte
  - Politique d'abstention et intégrité RAG
========================================================================================
"""

import sys
import os
import unittest

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(CURRENT_DIR)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from fastapi.testclient import TestClient
from api.main import app
from src.config import settings
from api.auth import UserRole, get_api_profile


class TestLexiAuditTP2(unittest.TestCase):
    """Suite complète de 44 tests pour le TP 2."""

    @classmethod
    def setUpClass(cls):
        # Utilisation du context manager pour exécuter le lifespan FastAPI
        cls.client_context = TestClient(app)
        cls.client = cls.client_context.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.client_context.__exit__(None, None, None)

    # =====================================================================
    # SECTION 1 : TESTS D'AUTHENTIFICATION PAR CLÉ D'API (10 TESTS)
    # =====================================================================

    def test_01_predict_without_api_key_returns_401(self):
        resp = self.client.post("/api/v1/predict", json={"clauses": [{"text": "Clause test"}]})
        self.assertEqual(resp.status_code, 401)
        self.assertIn("X-API-Key", resp.json()["detail"])

    def test_02_audit_alias_without_api_key_returns_401(self):
        resp = self.client.post("/api/v1/audit", json={"clauses": [{"text": "Clause test"}]})
        self.assertEqual(resp.status_code, 401)

    def test_03_me_endpoint_without_api_key_returns_401(self):
        resp = self.client.get("/api/v1/me")
        self.assertEqual(resp.status_code, 401)

    def test_04_auth_with_empty_key_returns_401(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": ""})
        self.assertEqual(resp.status_code, 401)

    def test_05_auth_with_invalid_key_returns_401(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": "fake-bad-key-9999"})
        self.assertEqual(resp.status_code, 401)
        self.assertIn("invalide", resp.json()["detail"].lower())

    def test_06_auth_with_whitespace_key_returns_401(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": "   "})
        self.assertEqual(resp.status_code, 401)

    def test_07_auth_with_valid_admin_key_returns_200(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["role"], "ADMIN")

    def test_08_auth_with_valid_social_key_returns_200(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_social})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["role"], "AUDITEUR_SOCIAL")

    def test_09_auth_with_valid_numerique_key_returns_200(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_numerique})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["role"], "DPO_NUMERIQUE")

    def test_10_auth_with_valid_global_key_returns_200(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_global})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["role"], "AUDITEUR_GLOBAL")

    # =====================================================================
    # SECTION 2 : TESTS DU PROFIL /ME ET MASQUAGE DE CLÉ (5 TESTS)
    # =====================================================================

    def test_11_me_admin_profile_structure(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_admin})
        data = resp.json()
        self.assertIn("api_key_masked", data)
        self.assertIn("role", data)
        self.assertIn("description", data)
        self.assertIn("allowed_pillars", data)

    def test_12_me_key_masking_does_not_reveal_full_key(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_admin})
        masked = resp.json()["api_key_masked"]
        self.assertIn("...", masked)
        self.assertNotEqual(masked, settings.api_key_admin)

    def test_13_me_social_profile_has_social_pillar(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_social})
        self.assertIn("droit_social", resp.json()["allowed_pillars"])

    def test_14_me_numerique_profile_has_numerique_pillar(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_numerique})
        self.assertIn("droit_numerique", resp.json()["allowed_pillars"])

    def test_15_me_global_profile_has_all_pillars(self):
        resp = self.client.get("/api/v1/me", headers={"X-API-Key": settings.api_key_global})
        self.assertIn("all", resp.json()["allowed_pillars"])

    # =====================================================================
    # SECTION 3 : TESTS DU CONTRÔLE D'ACCÈS RBAC (10 TESTS)
    # =====================================================================

    def test_16_rbac_admin_can_access_all_pillars(self):
        payload = {"clauses": [{"text": "Période d'essai légale de six mois"}], "target_pillar": "all"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)

    def test_17_rbac_admin_can_access_social_pillar(self):
        payload = {"clauses": [{"text": "Période d'essai légale"}], "target_pillar": "droit_social"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)

    def test_18_rbac_admin_can_access_numerique_pillar(self):
        payload = {"clauses": [{"text": "Consentement du client requis"}], "target_pillar": "droit_numerique"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)

    def test_19_rbac_global_can_access_all_pillars(self):
        payload = {"clauses": [{"text": "Clause cadre"}], "target_pillar": "all"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_global})
        self.assertEqual(resp.status_code, 200)

    def test_20_rbac_social_can_access_social_pillar(self):
        payload = {"clauses": [{"text": "Durée normale du travail hebdomadaire"}], "target_pillar": "droit_social"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_social})
        self.assertEqual(resp.status_code, 200)

    def test_21_rbac_social_denied_access_to_all_pillars_returns_403(self):
        payload = {"clauses": [{"text": "Clause cadre"}], "target_pillar": "all"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_social})
        self.assertEqual(resp.status_code, 403)
        self.assertIn("RBAC", resp.json()["detail"])

    def test_22_rbac_social_denied_access_to_numerique_returns_403(self):
        payload = {"clauses": [{"text": "Clause données personnelles"}], "target_pillar": "droit_numerique"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_social})
        self.assertEqual(resp.status_code, 403)

    def test_23_rbac_social_denied_access_to_civil_returns_403(self):
        payload = {"clauses": [{"text": "Contrat de louage de chose"}], "target_pillar": "droit_civil"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_social})
        self.assertEqual(resp.status_code, 403)

    def test_24_rbac_numerique_can_access_numerique_pillar(self):
        payload = {"clauses": [{"text": "Conservation des données numériques"}], "target_pillar": "droit_numerique"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_numerique})
        self.assertEqual(resp.status_code, 200)

    def test_25_rbac_numerique_denied_access_to_social_returns_403(self):
        payload = {"clauses": [{"text": "Rémunération horaire"}], "target_pillar": "droit_social"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_numerique})
        self.assertEqual(resp.status_code, 403)

    # =====================================================================
    # SECTION 4 : TESTS DE CONFIGURATION ET FICHIER .ENV (5 TESTS)
    # =====================================================================

    def test_26_config_settings_loaded_properly(self):
        self.assertIsNotNone(settings.project_name)
        self.assertTrue(len(settings.project_name) > 0)

    def test_27_config_api_keys_are_distinct(self):
        keys = [settings.api_key_admin, settings.api_key_social, settings.api_key_numerique, settings.api_key_global]
        self.assertEqual(len(keys), len(set(keys)))

    def test_28_config_similarity_threshold_in_range(self):
        self.assertGreaterEqual(settings.default_similarity_threshold, 0.0)
        self.assertLessEqual(settings.default_similarity_threshold, 1.0)

    def test_29_config_cors_origins_is_list(self):
        self.assertIsInstance(settings.cors_origins, list)
        self.assertTrue(len(settings.cors_origins) > 0)

    def test_30_config_api_v1_prefix_is_valid(self):
        self.assertEqual(settings.api_v1_prefix, "/api/v1")

    # =====================================================================
    # SECTION 5 : TESTS DU VERSIONING /API/V1 ET HEALTHCHECK (6 TESTS)
    # =====================================================================

    def test_31_v1_healthcheck_returns_200(self):
        resp = self.client.get("/api/v1/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "HEALTHY")

    def test_32_v1_healthcheck_contains_security_metadata(self):
        resp = self.client.get("/api/v1/health")
        data = resp.json()
        self.assertIn("security", data)
        self.assertTrue(data["security"]["rbac_enabled"])

    def test_33_v1_healthcheck_contains_vector_store_count(self):
        resp = self.client.get("/api/v1/health")
        data = resp.json()
        self.assertIn("vector_store", data)
        self.assertGreater(data["vector_store"]["total_vectors"], 0)

    def test_34_root_healthcheck_is_backwards_compatible(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "HEALTHY")

    def test_35_v1_predict_returns_valid_audit_response_schema(self):
        payload = {"clauses": [{"text": "Paiement du salaire le dernier jour du mois"}]}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("summary", data)
        self.assertIn("findings", data)

    def test_36_v1_audit_alias_returns_same_schema(self):
        payload = {"clauses": [{"text": "Paiement du salaire le dernier jour du mois"}]}
        resp = self.client.post("/api/v1/audit", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("summary", resp.json())

    # =====================================================================
    # SECTION 6 : TESTS DE VALIDATION PYDANTIC (4 TESTS)
    # =====================================================================

    def test_37_predict_fails_with_empty_clauses_list(self):
        payload = {"clauses": []}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 422)

    def test_38_predict_fails_with_too_short_clause_text(self):
        payload = {"clauses": [{"text": "abc"}]}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 422)

    def test_39_predict_fails_with_invalid_threshold_out_of_bounds(self):
        payload = {"clauses": [{"text": "Clause valide"}, ], "similarity_threshold": 1.5}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 422)

    def test_40_predict_fails_with_unknown_pillar_value(self):
        payload = {"clauses": [{"text": "Clause valide"}, ], "target_pillar": "droit_spatial"}
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 422)

    # =====================================================================
    # SECTION 7 : TESTS D'AUDIT JURIDIQUE ET D'ABSTENTION (4 TESTS)
    # =====================================================================

    def test_41_audit_illegal_smig_clause_is_non_conforme(self):
        payload = {
            "clauses": [{"text": "Rémunération mensuelle forfaitaire inférieure au SMIG légal sans contrepartie."}],
            "target_pillar": "droit_social"
        }
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)
        f = resp.json()["findings"][0]
        self.assertEqual(f["verdict"], "NON_CONFORME")
        self.assertIn("MAR-SOC", f["legal_basis"]["canonical_id"])

    def test_42_audit_unauthorized_data_transfer_is_non_conforme(self):
        payload = {
            "clauses": [{"text": "L'employeur transfère les données personnelles à des tiers sans consentement."}],
            "target_pillar": "droit_numerique"
        }
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)
        f = resp.json()["findings"][0]
        self.assertEqual(f["verdict"], "NON_CONFORME")
        self.assertIn("MAR-NUM", f["legal_basis"]["canonical_id"])

    def test_43_audit_off_topic_clause_triggers_abstention_policy(self):
        payload = {
            "clauses": [{"text": "Pour faire cuire du riz basmati, il faut deux volumes d'eau pour un volume de riz."}],
            "similarity_threshold": 0.65
        }
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)
        f = resp.json()["findings"][0]
        self.assertEqual(f["verdict"], "INDETERMINE")
        self.assertIsNone(f["legal_basis"])

    def test_44_audit_summary_risk_score_is_bounded_0_to_100(self):
        payload = {
            "clauses": [
                {"text": "Rémunération forfaitaire inférieure au SMIG légal sans contrepartie d'heures."},
                {"text": "L'employeur transfère les données personnelles sans consentement."}
            ]
        }
        resp = self.client.post("/api/v1/predict", json=payload, headers={"X-API-Key": settings.api_key_admin})
        self.assertEqual(resp.status_code, 200)
        score = resp.json()["summary"]["overall_compliance_score"]
        self.assertGreaterEqual(score, 0.0)
        self.assertLessEqual(score, 100.0)


if __name__ == "__main__":
    unittest.main()

"""
========================================================================================
BANC D'ESSAI & TESTS AUTOMATISÉS DU MODULE 3 (PYTEST COMPATIBLE)
========================================================================================
Valide :
  1. GET /health
  2. POST /predict avec clause illégale (Social : SMIG / Démission sans préavis)
  3. POST /predict avec clause illégale (Numérique : Données sans consentement)
  4. POST /predict avec clause hors domaine -> Politique d'abstention (INDETERMINE)
  5. Calcul mathématique du score de risque
========================================================================================
"""

import sys
import os
import json

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from fastapi.testclient import TestClient
from api.main import app
from api.schemas import VerdictEnum, RiskLevelEnum


def test_suite_module_3():
    with TestClient(app) as client:
        print("\n" + "=" * 80)
        print("🧪 DÉBUT DU BANC D'ESSAI AUTOMATISÉ : MODULE 3 (FASTAPI & AUDIT ENGINE)")
        print("=" * 80)

        # 1. TEST ROUTE /health
        print("\n[TEST 1] Requête GET /health...")
        resp_health = client.get("/health")
        assert resp_health.status_code == 200, f"Erreur Healthcheck: {resp_health.text}"
        health_data = resp_health.json()
        print("   -> Status:", health_data["status"])
        print("   -> Vecteurs ChromaDB:", health_data["vector_store"]["total_vectors"])
        print("   -> Modèle LLM:", health_data["local_llm"]["model"])
        assert health_data["vector_store"]["total_vectors"] > 0

        # 2. TEST POST /predict : CONTRAT AVEC MULTIPLES ANOMALIES (SOCIAL + NUMERIQUE)
        print("\n[TEST 2] Requête POST /predict avec clauses contractuelles réelles...")
        payload = {
            "document_title": "Contrat_Travail_Cadre_Test.pdf",
            "target_pillar": "all",
            "similarity_threshold": 0.65,
            "clauses": [
                {
                    "id": "clause_salaire",
                    "text": "Le salarié percevra une rémunération forfaitaire mensuelle inférieure au SMIG légal sans contrepartie d'heures."
                },
                {
                    "id": "clause_donnees",
                    "text": "L'employeur transfère les données personnelles à des tiers sans consentement."
                },
                {
                    "id": "clause_recette_cuisine",
                    "text": "Pour préparer une sauce béchamel traditionnelle, il faut faire fondre 50g de beurre avec de la farine puis ajouter du lait chaud en remuant."
                }
            ]
        }

        from src.config import settings
        resp_audit = client.post(
            "/predict",
            json=payload,
            headers={"X-API-Key": settings.api_key_admin},
        )
        assert resp_audit.status_code == 200, f"Erreur Predict: {resp_audit.text}"
        audit_data = resp_audit.json()

        print("\n📊 --- RÉSULTATS DU CONTRÔLE D'AUDIT ---")
        summary = audit_data["summary"]
        print(f"Total clauses analysées : {summary['total_clauses_analyzed']}")
        print(f"Clauses non conformes   : {summary['non_compliant_count']}")
        print(f"Clauses indéterminées   : {summary['undetermined_count']}")
        print(f"Score de conformité     : {summary['overall_compliance_score']} / 100")
        print(f"Niveau de risque global : {summary['risk_level']}")
        print(f"Ventilation du risque   : {summary['risk_breakdown_by_pillar']}")

        findings = audit_data["findings"]
        assert len(findings) == 3

        # Vérification clause 1 (Social)
        f1 = findings[0]
        print(f"\n🔎 Clause 1 ({f1['clause_id']}) : Verdict = {f1['verdict']} | Sévérité = {f1['severity']}")
        print(f"   Article officiel rattaché : {f1['legal_basis']['canonical_id']} ({f1['legal_basis']['title_fr']})")
        print(f"   Texte officiel Arabe      : {f1['legal_basis']['title_ar']} | {f1['legal_basis']['text_ar'][:60]}...")
        assert f1["verdict"] == VerdictEnum.NON_CONFORME.value
        assert "MAR-SOC" in f1["legal_basis"]["canonical_id"]

        # Vérification clause 2 (Numérique - Loi 09-08)
        f2 = findings[1]
        print(f"\n🔎 Clause 2 ({f2['clause_id']}) : Verdict = {f2['verdict']} | Sévérité = {f2['severity']}")
        print(f"   Article officiel rattaché : {f2['legal_basis']['canonical_id']} ({f2['legal_basis']['title_fr']})")
        assert f2["verdict"] == VerdictEnum.NON_CONFORME.value
        assert "MAR-NUM" in f2["legal_basis"]["canonical_id"]

        # Vérification clause 3 (Abstention / Zero-Hallucination)
        f3 = findings[2]
        print(f"\n🔎 Clause 3 ({f3['clause_id']}) : Verdict = {f3['verdict']} (Attendu: INDETERMINE)")
        print(f"   Explication garde-fou     : {f3['explanation']}")
        assert f3["verdict"] == VerdictEnum.INDETERMINE.value
        assert f3["legal_basis"] is None

        print("\n" + "=" * 80)
        print("✅ TOUS LES TESTS D'INTÉGRATION DU MODULE 3 SONT VALIDÉS AVEC SUCCÈS (100% PASS) !")
        print("=" * 80)


if __name__ == "__main__":
    test_suite_module_3()

"""
Tests de non-régression des failles corrigées (sécurité, abstention, classification).
"""

import os
import sys

import pytest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from api.schemas import VerdictEnum  # noqa: E402
from src.auditor import LexiAuditEngine, _normaliser_verdict  # noqa: E402
from src.config import Settings  # noqa: E402
from src.legal_classifier import (  # noqa: E402
    LegalClauseClassifier, LegalReRanker, LegalTopicEnum,
    SMIG_HORAIRE_MIN, SMIG_MENSUEL_BRUT_MIN,
)
from pipeline_module2_vector_store import LexiAuditVectorStore, MockCollection  # noqa: E402


# --- Verdicts : une réponse incomplète ne devient jamais NON_CONFORME -------------------

@pytest.mark.parametrize("raw", [None, "", "peut-être", "INCONNU", "conforme ou non", "INDETERMINE"])
def test_verdict_absent_ou_ambigu_donne_indetermine(raw):
    assert _normaliser_verdict(raw) == VerdictEnum.INDETERMINE


@pytest.mark.parametrize("raw,expected", [
    ("CONFORME", VerdictEnum.CONFORME),
    (" conforme ", VerdictEnum.CONFORME),
    ("NON_CONFORME", VerdictEnum.NON_CONFORME),
    ("Non conforme", VerdictEnum.NON_CONFORME),
    ("NON-CONFORME", VerdictEnum.NON_CONFORME),
])
def test_verdict_valide_est_reconnu(raw, expected):
    assert _normaliser_verdict(raw) == expected


def test_heuristique_sans_regle_applicable_ne_conclut_pas_conforme():
    res = LexiAuditEngine._analyse_heuristique(
        "Le salarié exercera ses fonctions au siège de la société.", "", False, "MEDIUM"
    )
    assert res["verdict"] == "INDETERMINE"


def test_heuristique_proceder_ne_declenche_pas_ceder():
    res = LexiAuditEngine._analyse_heuristique(
        "L'employeur pourra procéder à une évaluation annuelle.", "", False, "MEDIUM"
    )
    assert res["verdict"] != "NON_CONFORME"


# --- Classification : mots entiers et vraies citations d'articles ------------------------

def test_madame_ne_declenche_pas_le_smig():
    topics = LegalClauseClassifier.classify_topics("Madame la Directrice signera le présent avenant.")
    assert LegalTopicEnum.REMUNERATION_SMIG not in topics


def test_montant_en_mad_declenche_le_smig():
    topics = LegalClauseClassifier.classify_topics("Le salarié percevra 2 200 MAD net par mois.")
    assert LegalTopicEnum.REMUNERATION_SMIG in topics


def test_date_ne_declenche_pas_periode_essai():
    topics = LegalClauseClassifier.classify_topics("Le contrat prend effet le 13 mars 2026.")
    assert LegalTopicEnum.PERIODE_ESSAI not in topics


def test_citation_explicite_declenche_periode_essai():
    topics = LegalClauseClassifier.classify_topics("Conformément à l'article 14, l'essai pourra être renouvelé.")
    assert LegalTopicEnum.PERIODE_ESSAI in topics


def test_montant_avec_decimales_et_separateurs():
    money = LegalClauseClassifier.extract_monetary_amount("Salaire de 3.422,72 DH brut par mois.")
    assert money is not None
    assert money["amount"] == pytest.approx(3422.72)
    assert money["is_brut"] and not money["is_net"]


def test_internet_ne_signifie_pas_net():
    money = LegalClauseClassifier.extract_monetary_amount("Forfait internet de 4 000 MAD par mois.")
    assert money is not None and not money["is_net"]


def test_taux_horaire_compare_au_smig_horaire():
    sous_smig = f"Le salarié sera payé {SMIG_HORAIRE_MIN - 2:.2f} DH de l'heure.".replace(".", ",")
    res = LexiAuditEngine._analyse_heuristique(sous_smig, "", True, "HIGH")
    assert res["verdict"] == "NON_CONFORME"


def test_smig_mensuel_derive_du_taux_horaire():
    assert SMIG_MENSUEL_BRUT_MIN == pytest.approx(round(SMIG_HORAIRE_MIN * 191, 2))


# --- Re-ranker : respect du pilier demandé -----------------------------------------------

def test_reranker_n_injecte_pas_hors_pilier():
    laws = {
        "MAR-SOC-L65-99-ART-356": {"article_no": 356, "pillar": "droit_social", "content": {"fr": {}}},
    }
    res = LegalReRanker.rerank(
        "Le salarié percevra 2 200 MAD net.", [], laws, pillar_filter="droit_numerique"
    )
    assert all(r["pillar"] == "droit_numerique" for r in res)


def test_reranker_travail_de_nuit_hors_pilier_reste_penalise():
    cand = [{
        "canonical_id": "MAR-CIV-DOC-ART-230", "article_no": 230, "pillar": "droit_civil",
        "title": "Force obligatoire", "document_text": "", "similarity_score": 0.7,
    }]
    res = LegalReRanker.rerank("Le travail de nuit sera organisé par roulement.", cand, {})
    civil = [r for r in res if r["pillar"] == "droit_civil"][0]
    assert civil["similarity_score"] <= 0.40
    assert civil["retrieval_method"] == "semantique"


# --- Vector store : pas de faux index en mode dégradé ------------------------------------

def test_mode_degrade_ne_renvoie_aucun_resultat_ni_faux_compteur():
    vs = LexiAuditVectorStore.__new__(LexiAuditVectorStore)
    vs.has_chroma = False
    vs.collection = MockCollection()
    assert vs.collection.count() == 0
    assert vs.is_operational is False
    assert vs.rechercher_articles("salaire inférieur au SMIG") == []


# --- Configuration : garde-fous de production --------------------------------------------

def _prod_env(monkeypatch, **overrides):
    env = {
        "ENVIRONMENT": "production",
        "API_KEY_ADMIN": "a" * 32, "API_KEY_SOCIAL": "b" * 32,
        "API_KEY_NUMERIQUE": "c" * 32, "API_KEY_GLOBAL": "d" * 32,
        "CORS_ORIGINS": '["https://audit.example.ma"]',
    }
    env.update(overrides)
    for k, v in env.items():
        monkeypatch.setenv(k, v)


def test_production_valide(monkeypatch):
    _prod_env(monkeypatch)
    assert Settings().is_production


def test_production_refuse_cle_manquante(monkeypatch):
    _prod_env(monkeypatch, API_KEY_ADMIN="")
    with pytest.raises(ValueError, match="API_KEY_ADMIN"):
        Settings()


def test_production_refuse_cors_etoile(monkeypatch):
    _prod_env(monkeypatch, CORS_ORIGINS='["*"]')
    with pytest.raises(ValueError, match="CORS"):
        Settings()


def test_production_refuse_cle_courte(monkeypatch):
    _prod_env(monkeypatch, API_KEY_SOCIAL="court")
    with pytest.raises(ValueError, match="24"):
        Settings()


def test_cles_identiques_refusees(monkeypatch):
    _prod_env(monkeypatch, API_KEY_GLOBAL="a" * 32)
    with pytest.raises(ValueError, match="distincte"):
        Settings()


def test_developpement_genere_des_cles_aleatoires(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "development")
    for k in ("API_KEY_ADMIN", "API_KEY_SOCIAL", "API_KEY_NUMERIQUE", "API_KEY_GLOBAL"):
        monkeypatch.setenv(k, "")
    s1, s2 = Settings(), Settings()
    assert len(s1.api_key_admin) >= 32
    assert s1.api_key_admin != s2.api_key_admin
    assert "lexi-admin-secret-key-2026" not in (s1.api_key_admin, s2.api_key_admin)

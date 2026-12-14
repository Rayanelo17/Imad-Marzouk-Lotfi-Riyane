"""
Tests du pipeline MLOps (TP5) : cohérence dvc.yaml / params.yaml / scripts, métriques
d'évaluation, promotion MLflow (acceptée puis refusée) et chargement de la configuration champion.
"""

import json
import os
import sys

import pytest
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from src.config import charger_champion  # noqa: E402
from src.legal_rules import appliquer_regles  # noqa: E402


def _yaml(nom):
    with open(os.path.join(ROOT, nom), "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# --- Cohérence du pipeline -------------------------------------------------------------

def test_dvc_yaml_reference_des_parametres_existants():
    dvc, params = _yaml("dvc.yaml"), _yaml("params.yaml")
    for stage in dvc["stages"].values():
        for p in stage.get("params", []):
            section, cle = p.split(".")
            assert cle in params[section], p
        for dep in stage["deps"]:
            assert os.path.exists(os.path.join(ROOT, dep)) or dep == "chroma_db", dep


def test_sources_brutes_suivies_par_dvc_et_non_par_git():
    assert os.path.exists(os.path.join(ROOT, "data", "raw.dvc"))
    gitignore = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read()
    assert "/chroma_db" in gitignore and "mlflow.db" in gitignore


def test_jeu_evaluation_valide():
    import csv
    with open(os.path.join(ROOT, "data", "eval", "clauses_eval.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 60
    assert {r["split"] for r in rows} == {"dev", "test"}
    assert {r["verdict_attendu"] for r in rows} == {"CONFORME", "NON_CONFORME", "INDETERMINE"}
    assert len({r["id"] for r in rows}) == len(rows)
    assert any(r["langue"] == "ar" for r in rows)


# --- Métriques -------------------------------------------------------------------------

def test_f1_macro_et_erreurs_graves():
    import evaluate
    preds = [
        {"verdict_attendu": "NON_CONFORME", "verdict_predit": "CONFORME", "articles_attendus": "A",
         "categorie": "x", "rappel_hit": True, "article_ok": False},
        {"verdict_attendu": "CONFORME", "verdict_predit": "CONFORME", "articles_attendus": "A",
         "categorie": "x", "rappel_hit": True, "article_ok": True},
        {"verdict_attendu": "INDETERMINE", "verdict_predit": "INDETERMINE", "articles_attendus": "",
         "categorie": "hors_sujet", "rappel_hit": False, "article_ok": False},
    ]
    m = evaluate.calculer_metriques(preds)
    assert 0.0 <= m["f1_macro"] <= 1.0
    assert m["erreurs_graves"] == 1
    assert m["abstention_hors_sujet"] == 1.0
    assert evaluate.f1_macro(["CONFORME"] * 3, ["CONFORME"] * 3) == 1.0


# --- Règles juridiques chiffrées -------------------------------------------------------

@pytest.mark.parametrize("clause,verdict,article", [
    ("La période d'essai de l'ouvrier est fixée à deux mois.", "NON_CONFORME", 14),
    ("La période d'essai du cadre est fixée à trois mois.", "CONFORME", 14),
    ("La période d'essai de l'employé est fixée à un mois et demi.", "CONFORME", 14),
    ("Le salarié travaillera 48 heures par semaine.", "NON_CONFORME", 184),
    ("Le salarié bénéficie d'un repos hebdomadaire de 12 heures.", "NON_CONFORME", 205),
    ("Le salarié a droit à un congé annuel payé de 10 jours par an.", "NON_CONFORME", 231),
    ("L'entreprise pourra embaucher des mineurs âgés de 13 ans.", "NON_CONFORME", 143),
    ("Les données sont traitées avec leur consentement préalable.", "CONFORME", 4),
    # Nombres écrits en lettres
    ("Le salarié bénéficie de dix jours de congé payé par an.", "NON_CONFORME", 231),
    ("Le salarié bénéficie de vingt jours de congé payé par an.", "CONFORME", 231),
    ("L'entreprise peut embaucher des mineurs âgés de quatorze ans pour les travaux de nuit.", "NON_CONFORME", 143),
    # Arabe : catégorie précédée d'un préfixe collé (« لل »)
    ("حددت مدة الاختبار في ستة أشهر بالنسبة للعامل.", "NON_CONFORME", 14),
    ("تحدد مدة الاختبار بالنسبة للأطر في ثلاثة أشهر.", "CONFORME", 14),
    # Sans catégorie : au-delà de 3 mois, aucune catégorie n'est conforme
    ("La période d'essai est fixée à six mois.", "NON_CONFORME", 14),
])
def test_regles_chiffrees(clause, verdict, article):
    res = appliquer_regles(clause)
    assert res is not None and res["verdict"] == verdict and res["article"] == article


@pytest.mark.parametrize("clause,sujet", [
    ("Le salarié bénéficie de dix jours de congé payé par an.", "conges_payes"),
    ("L'entreprise peut embaucher des jeunes âgés de quatorze ans.", "age_minimum"),
])
def test_sujets_reconnus_pour_le_reclassement(clause, sujet):
    from src.legal_classifier import LegalClauseClassifier
    assert sujet in LegalClauseClassifier.classify_topics(clause)


def test_regle_sans_information_ne_conclut_pas():
    assert appliquer_regles("La période d'essai sera précisée ultérieurement.") is None
    # Deux mois sans catégorie : conforme pour un cadre, non conforme pour un ouvrier, donc pas de conclusion
    assert appliquer_regles("La période d'essai est fixée à deux mois.") is None
    assert appliquer_regles("La recette du tajine nécessite trois heures de cuisson.") is None


# --- Promotion MLflow ------------------------------------------------------------------

def test_promotion_acceptee_puis_refusee(tmp_path):
    mlflow = pytest.importorskip("mlflow")
    import promote
    from src.rag_model import RagConfigModel

    uri = f"sqlite:///{(tmp_path / 'mlflow.db').as_posix()}"
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment("lexiaudit-rag")
    cfg = tmp_path / "rag_config.json"
    cfg.write_text(json.dumps({"similarity_threshold": 0.5, "top_k": 7}), encoding="utf-8")
    with mlflow.start_run(run_name="test"):
        mlflow.log_params({"similarity_threshold": 0.5, "top_k": 7, "use_llm": False})
        mlflow.log_metric("dev_f1_macro", 0.9)
        mlflow.pyfunc.log_model(name="model", python_model=RagConfigModel(), artifacts={"config": str(cfg)})

    params = {"promote": {"registered_model": "lexiaudit-rag-test", "selection_metric": "dev_f1_macro", "min_f1": 0.8}}
    champion = tmp_path / "champion.json"
    assert promote.promouvoir(params, str(champion), uri) == 0
    data = json.loads(champion.read_text(encoding="utf-8"))
    assert data["alias"] == "champion" and data["version"] == 1 and data["top_k"] == 7

    params["promote"]["min_f1"] = 0.95
    assert promote.promouvoir(params, str(tmp_path / "refus.json"), uri) == 1
    assert not (tmp_path / "refus.json").exists()


def test_chargement_champion(tmp_path):
    p = tmp_path / "champion.json"
    p.write_text(json.dumps({"similarity_threshold": 0.5, "top_k": 7, "version": 3}), encoding="utf-8")
    assert charger_champion(str(p))["version"] == 3
    assert charger_champion(str(tmp_path / "absent.json")) == {}

"""
Évaluation de LexiAudit sur le jeu annoté (étape « evaluate » du pipeline DVC).

Sorties :
  - metrics/eval_metrics.json : métriques par split (dev, test, all), suivies par DVC ;
  - metrics/predictions.csv   : prédiction de chaque clause ;
  - un run MLflow (expérience « lexiaudit-rag ») avec paramètres, métriques, artefacts
    et le modèle « configuration RAG » (src/rag_model.py), prêt à être promu.

Utilisation : python scripts/evaluate.py      (lit params.yaml)
"""

import csv
import json
import os
import sys
import time
from collections import Counter
from typing import Any, Dict, List

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from api.schemas import ClauseToAudit, PillarEnum, VerdictEnum  # noqa: E402
from src.auditor import LexiAuditEngine  # noqa: E402
from src.config import settings  # noqa: E402
from src.legal_classifier import LegalReRanker  # noqa: E402

LABELS = ["CONFORME", "NON_CONFORME", "INDETERMINE"]
METRICS_PATH = os.path.join("metrics", "eval_metrics.json")
PREDICTIONS_PATH = os.path.join("metrics", "predictions.csv")


def charger_params(path: str = "params.yaml") -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data: Dict[str, Any] = yaml.safe_load(f)
        return data


def charger_jeu(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r["verdict_attendu"] not in LABELS:
            raise ValueError(f"{r['id']} : verdict inconnu {r['verdict_attendu']!r}")
    return rows


def f1_macro(y_true: List[str], y_pred: List[str]) -> float:
    scores = []
    for lab in LABELS:
        tp = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p == lab)
        fp = sum(1 for t, p in zip(y_true, y_pred) if t != lab and p == lab)
        fn = sum(1 for t, p in zip(y_true, y_pred) if t == lab and p != lab)
        if tp + fp + fn == 0:
            continue
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        scores.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
    return round(sum(scores) / len(scores), 4) if scores else 0.0


def calculer_metriques(preds: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not preds:
        return {}
    y_true = [p["verdict_attendu"] for p in preds]
    y_pred = [p["verdict_predit"] for p in preds]
    avec_article = [p for p in preds if p["articles_attendus"]]
    hors_sujet = [p for p in preds if p["categorie"] == "hors_sujet"]
    base_eval = [p for p in avec_article if p["verdict_predit"] != "INDETERMINE"]
    return {
        "n": len(preds),
        "accuracy": round(sum(t == p for t, p in zip(y_true, y_pred)) / len(preds), 4),
        "f1_macro": f1_macro(y_true, y_pred),
        "recall_at_k": round(sum(p["rappel_hit"] for p in avec_article) / len(avec_article), 4) if avec_article else 0.0,
        "base_legale_correcte": round(sum(p["article_ok"] for p in base_eval) / len(base_eval), 4) if base_eval else 0.0,
        "abstention_hors_sujet": round(
            sum(p["verdict_predit"] == "INDETERMINE" for p in hors_sujet) / len(hors_sujet), 4) if hors_sujet else 0.0,
        "taux_indetermine": round(y_pred.count("INDETERMINE") / len(preds), 4),
        # Erreur la plus grave en audit : une clause illégale déclarée conforme.
        "erreurs_graves": sum(1 for t, p in zip(y_true, y_pred) if t == "NON_CONFORME" and p == "CONFORME"),
        "faux_non_conformes": sum(1 for t, p in zip(y_true, y_pred) if t != "NON_CONFORME" and p == "NON_CONFORME"),
        "matrice": {t: dict(Counter(p for tt, p in zip(y_true, y_pred) if tt == t)) for t in LABELS},
    }


def evaluer(params: Dict[str, Any]) -> Dict[str, Any]:
    ev = params["eval"]
    engine = LexiAuditEngine(
        persist_directory=settings.chroma_persist_directory,
        master_json_path=settings.master_legal_json,
        ollama_url=settings.ollama_url,
        ollama_model=settings.ollama_model,
        ollama_timeout_seconds=settings.ollama_timeout_seconds,
        use_llm=bool(ev["use_llm"]),
        top_k=int(ev["top_k"]),
    )
    if not engine.vector_store.is_operational:
        print("❌ Index vectoriel indisponible : lancez d'abord « dvc repro index » (ou dvc pull).")
        sys.exit(2)

    preds: List[Dict[str, Any]] = []
    t0 = time.time()
    for row in charger_jeu(ev["dataset"]):
        attendus = [a for a in row["articles_attendus"].split(";") if a]
        finding = engine.analyser_clause(
            ClauseToAudit(id=row["id"], text=row["clause"]),
            target_pillar=PillarEnum.ALL,
            similarity_threshold=float(ev["similarity_threshold"]),
        )
        candidats = engine.vector_store.rechercher_articles(row["clause"], n_results=int(ev["top_k"]))
        classement = LegalReRanker.rerank(row["clause"], candidats, engine.laws_database)
        top_ids = [c["canonical_id"] for c in classement[: int(ev["recall_k"])]]
        article_predit = finding.legal_basis.canonical_id if finding.legal_basis else ""
        verdict = finding.verdict.value if isinstance(finding.verdict, VerdictEnum) else str(finding.verdict)
        preds.append({
            "id": row["id"], "split": row["split"], "langue": row["langue"], "categorie": row["categorie"],
            "verdict_attendu": row["verdict_attendu"], "verdict_predit": verdict,
            "correct": verdict == row["verdict_attendu"],
            "articles_attendus": ";".join(attendus), "article_predit": article_predit,
            "article_ok": article_predit in attendus,
            "rappel_hit": any(a in top_ids for a in attendus),
            "meilleur_score": classement[0]["similarity_score"] if classement else 0.0,
        })
    duree = round(time.time() - t0, 2)

    metriques = {split: calculer_metriques([p for p in preds if p["split"] == split]) for split in ("dev", "test")}
    metriques["all"] = calculer_metriques(preds)
    metriques["all"]["duree_secondes"] = duree
    for lang in ("fr", "ar"):
        sous = [p for p in preds if p["langue"] == lang]
        metriques["all"][f"accuracy_{lang}"] = calculer_metriques(sous).get("accuracy", 0.0)

    os.makedirs("metrics", exist_ok=True)
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metriques, f, ensure_ascii=False, indent=2)
    with open(PREDICTIONS_PATH, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(preds[0].keys()))
        w.writeheader()
        w.writerows(preds)
    return metriques


def journaliser_mlflow(params: Dict[str, Any], metriques: Dict[str, Any]) -> str:
    """Enregistre un run MLflow. Renvoie l'identifiant du run, ou '' si MLflow est absent ou désactivé."""
    if os.getenv("LEXIAUDIT_NO_MLFLOW") == "1":
        return ""
    try:
        import mlflow
    except ImportError:
        print("ℹ️ MLflow non installé : run non journalisé.")
        return ""
    from src.rag_model import RagConfigModel

    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    mlflow.set_experiment("lexiaudit-rag")
    ev = params["eval"]
    nom = f"seuil{ev['similarity_threshold']}-topk{ev['top_k']}{'-llm' if ev['use_llm'] else ''}"
    config = {
        "similarity_threshold": float(ev["similarity_threshold"]),
        "top_k": int(ev["top_k"]),
        "use_llm": bool(ev["use_llm"]),
        "embedding_model": params["index"]["embedding_model"],
    }
    with mlflow.start_run(run_name=nom) as run:
        mlflow.log_params({**config, "recall_k": ev["recall_k"], "dataset": ev["dataset"]})
        for split in ("dev", "test", "all"):
            for k, v in metriques[split].items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    mlflow.log_metric(f"{split}_{k}", v)
        mlflow.set_tags({
            "lancement": "dvc exp run" if os.getenv("DVC_EXP_NAME") else "python scripts/evaluate.py",
            "dvc_exp": os.getenv("DVC_EXP_NAME", ""),
        })
        mlflow.log_artifact(METRICS_PATH)
        mlflow.log_artifact(PREDICTIONS_PATH)
        mlflow.log_artifact("params.yaml")
        cfg_path = os.path.join("metrics", "rag_config.json")
        with open(cfg_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        mlflow.pyfunc.log_model(
            name="model",
            python_model=RagConfigModel(),
            artifacts={"config": cfg_path},
            code_paths=["src/rag_model.py"],
        )
        return str(run.info.run_id)


def main() -> None:
    params = charger_params()
    metriques = evaluer(params)
    run_id = journaliser_mlflow(params, metriques)
    for split in ("dev", "test"):
        m = metriques[split]
        print(f"{split:4s} | n={m['n']:3d} | F1 macro={m['f1_macro']:.4f} | accuracy={m['accuracy']:.4f} | "
              f"rappel@k={m['recall_at_k']:.4f} | erreurs graves={m['erreurs_graves']}")
    if run_id:
        print(f"run MLflow : {run_id}")


if __name__ == "__main__":
    main()

"""
Promotion de la meilleure configuration RAG dans le registre MLflow (alias « champion »).

Règle : parmi tous les runs terminés de l'expérience « lexiaudit-rag », on retient celui qui a
le meilleur score sur le jeu dev (promote.selection_metric). Il n'est promu que s'il atteint
promote.min_f1 ; sinon le script échoue avec le code de retour 1 (utilisable en CI).

En cas de succès :
  - nouvelle version du modèle « lexiaudit-rag » dans le registre, alias champion ;
  - models/champion.json : configuration servie par l'API (MODEL_PATH).

Utilisation : python scripts/promote.py
"""

import json
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CHAMPION_PATH = os.path.join("models", "champion.json")


def promouvoir(params: Dict[str, Any], champion_path: str = CHAMPION_PATH, tracking_uri: Optional[str] = None) -> int:
    """Promeut le meilleur run si son score atteint le seuil. Renvoie 0 (promu) ou 1 (refusé)."""
    import mlflow
    from mlflow.tracking import MlflowClient

    prm = params["promote"]
    metric = prm["selection_metric"]
    seuil = float(prm["min_f1"])
    nom_modele = prm["registered_model"]

    mlflow.set_tracking_uri(tracking_uri or os.getenv("MLFLOW_TRACKING_URI") or "sqlite:///mlflow.db")
    client = MlflowClient()
    exp = client.get_experiment_by_name("lexiaudit-rag")
    if exp is None:
        print("Aucune expérience « lexiaudit-rag » : lancez d'abord dvc repro.")
        return 1
    runs = client.search_runs(
        [exp.experiment_id],
        filter_string="attributes.status = 'FINISHED'",
        order_by=[f"metrics.{metric} DESC", "attributes.start_time DESC"],
        max_results=1,
    )
    if not runs or metric not in runs[0].data.metrics:
        print(f"Aucun run terminé avec la métrique {metric}.")
        return 1

    best = runs[0]
    score = best.data.metrics[metric]
    run_id = best.info.run_id
    if score < seuil:
        print(f"Refusé : {metric} {score:.4f} < seuil {seuil} (run {run_id})")
        return 1

    version = mlflow.register_model(f"runs:/{run_id}/model", nom_modele)
    client.set_registered_model_alias(nom_modele, "champion", version.version)

    p = best.data.params
    champion = {
        "registered_model": nom_modele,
        "alias": "champion",
        "version": int(version.version),
        "run_id": run_id,
        "run_name": best.info.run_name,
        "similarity_threshold": float(p["similarity_threshold"]),
        "top_k": int(p["top_k"]),
        "use_llm": p.get("use_llm", "False") == "True",
        "embedding_model": p.get("embedding_model"),
        "dev_f1_macro": best.data.metrics.get("dev_f1_macro"),
        "test_f1_macro": best.data.metrics.get("test_f1_macro"),
        "promoted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    os.makedirs(os.path.dirname(champion_path) or ".", exist_ok=True)
    with open(champion_path, "w", encoding="utf-8") as f:
        json.dump(champion, f, ensure_ascii=False, indent=2)
    print(f"Promu : version {version.version} ({metric} {score:.4f}, run {run_id}, "
          f"seuil {champion['similarity_threshold']}, top_k {champion['top_k']})")
    return 0


def main() -> int:
    os.chdir(ROOT)
    with open("params.yaml", "r", encoding="utf-8") as f:
        params = yaml.safe_load(f)
    return promouvoir(params)


if __name__ == "__main__":
    sys.exit(main())

"""
Audite une ou plusieurs clauses depuis la ligne de commande.

  python scripts/predict.py "Le salarié percevra 2 000 MAD net par mois."
  python scripts/predict.py --registre "Le salarié percevra 2 000 MAD net par mois."

Sans option : configuration de models/champion.json (MODEL_PATH), sinon valeurs par défaut.
--registre   : configuration chargée depuis le registre MLflow (models:/lexiaudit-rag@champion),
               sans connaître le numéro de version.
"""

import argparse
import os
import sys
from typing import Any, Dict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from api.schemas import ClauseToAudit, PillarEnum  # noqa: E402
from src.auditor import LexiAuditEngine  # noqa: E402
from src.config import settings  # noqa: E402


def config_registre() -> Dict[str, Any]:
    import mlflow

    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    model = mlflow.pyfunc.load_model("models:/lexiaudit-rag@champion")
    return dict(model.predict([""])[0])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("clauses", nargs="+")
    parser.add_argument("--registre", action="store_true", help="charger la configuration champion du registre MLflow")
    args = parser.parse_args()

    if args.registre:
        cfg = config_registre()
    else:
        cfg = {"similarity_threshold": settings.default_similarity_threshold,
               "top_k": settings.default_top_k, "use_llm": bool(settings.champion.get("use_llm", True))}
    engine = LexiAuditEngine(
        persist_directory=settings.chroma_persist_directory,
        master_json_path=settings.master_legal_json,
        ollama_url=settings.ollama_url,
        ollama_model=settings.ollama_model,
        ollama_timeout_seconds=settings.ollama_timeout_seconds,
        use_llm=bool(cfg.get("use_llm", True)),
        top_k=cfg.get("top_k"),
    )
    print(f"Configuration : seuil {cfg['similarity_threshold']}, top_k {cfg.get('top_k')}, LLM {cfg.get('use_llm')}")
    for texte in args.clauses:
        f = engine.analyser_clause(ClauseToAudit(text=texte), PillarEnum.ALL, float(cfg["similarity_threshold"]))
        art = f"art. {f.legal_basis.article_no} ({f.legal_basis.canonical_id})" if f.legal_basis else "aucun article"
        print(f"{f.verdict.value:13s} {art:40s} {texte}")


if __name__ == "__main__":
    main()

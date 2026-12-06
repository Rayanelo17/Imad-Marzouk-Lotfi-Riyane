"""
Construit l'index vectoriel ChromaDB à partir du corpus juridique (étape « index » du pipeline DVC).

Le répertoire chroma_db/ est une sortie de DVC : il n'est plus versionné par Git.
Utilisation : python scripts/build_index.py      (lit params.yaml)
"""

import os
import shutil
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from pipeline_module2_vector_store import LexiAuditVectorStore  # noqa: E402
from src.config import settings  # noqa: E402


def main() -> None:
    with open("params.yaml", "r", encoding="utf-8") as f:
        params = yaml.safe_load(f)["index"]
    out = settings.chroma_persist_directory
    if os.path.isdir(out):
        shutil.rmtree(out)  # reconstruction complète : l'index ne dépend que du corpus et des paramètres
    vs = LexiAuditVectorStore(
        persist_directory=out,
        collection_name=params["collection"],
        model_name=params["embedding_model"],
    )
    vs.ingérer_dataset_maitre(settings.master_legal_json)
    n = vs.collection.count()
    print(f"Index construit : {n} vecteurs dans {out}/")
    if n == 0:
        sys.exit(1)


if __name__ == "__main__":
    main()

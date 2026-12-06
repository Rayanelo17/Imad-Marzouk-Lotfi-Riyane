"""
Modèle MLflow « configuration RAG ».

LexiAudit n'entraîne pas de poids : ce qui est versionné, comparé et promu, c'est la
configuration du moteur (seuil d'abstention, top_k, usage du LLM, modèle d'embedding),
évaluée sur le jeu annoté data/eval/clauses_eval.csv. Ce wrapper permet de l'enregistrer
dans le registre MLflow et de la charger via models:/lexiaudit-rag@champion.
"""

import json
from typing import Any, Dict, List

try:
    import mlflow.pyfunc

    _Base: Any = mlflow.pyfunc.PythonModel
except ImportError:  # MLflow n'est pas requis à l'exécution de l'API
    _Base = object


class RagConfigModel(_Base):  # type: ignore[misc, valid-type]
    """predict() renvoie la configuration à appliquer au moteur d'audit."""

    config: Dict[str, Any] = {}

    def load_context(self, context: Any) -> None:
        with open(context.artifacts["config"], "r", encoding="utf-8") as f:
            self.config = json.load(f)

    def predict(self, context: Any, model_input: List[Any], params: Any = None) -> List[Dict[str, Any]]:
        return [dict(self.config)]

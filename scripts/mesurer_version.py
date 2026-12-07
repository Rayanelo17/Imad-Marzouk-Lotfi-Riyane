"""Mesure une version passée du moteur sur le jeu annoté actuel (progression L2 -> L3).

La version à mesurer est extraite dans un worktree Git ; le moteur y est appelé sans LLM
(Ollama pointé sur un port fermé), dans les mêmes conditions que la mesure finale.

Exemple (PowerShell, depuis la racine du dépôt) :
    git worktree add --detach ..\\wt_l2 7ff095d
    $env:PYTHONUTF8 = "1"
    python scripts/mesurer_version.py ..\\wt_l2 data/eval/clauses_eval.csv 0.65 docs/mesures/eval_l2.json
    git worktree remove ..\\wt_l2

Le worktree doit contenir l'index ChromaDB de la version (les commits d'avant DVC l'ont dans Git ;
pour une version récente, copier chroma_db/ dans le worktree).
"""

import csv
import json
import os
import sys
from typing import Any

VERDICTS = ["CONFORME", "NON_CONFORME", "INDETERMINE"]


def f1_macro(y_true: list[str], y_pred: list[str]) -> float:
    scores = []
    for c in VERDICTS:
        tp = sum(1 for a, b in zip(y_true, y_pred, strict=False) if a == c and b == c)
        fp = sum(1 for a, b in zip(y_true, y_pred, strict=False) if a != c and b == c)
        fn = sum(1 for a, b in zip(y_true, y_pred, strict=False) if a == c and b != c)
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        scores.append(2 * p * r / (p + r) if p + r else 0.0)
    return sum(scores) / len(scores)


def metriques(preds: list[dict[str, Any]]) -> dict[str, Any]:
    y_true = [p["attendu"] for p in preds]
    y_pred = [p["predit"] for p in preds]
    # Mêmes définitions que scripts/evaluate.py : base légale mesurée sur les clauses avec article attendu
    # et verdict rendu (hors INDETERMINE) ; abstention mesurée sur la catégorie « hors_sujet ».
    base_eval = [p for p in preds if p["article_ok"] is not None and p["predit"] != "INDETERMINE"]
    hors_sujet = [p for p in preds if p["categorie"] == "hors_sujet"]
    return {
        "n": len(preds),
        "f1_macro": round(f1_macro(y_true, y_pred), 3),
        "accuracy": round(sum(a == b for a, b in zip(y_true, y_pred, strict=False)) / len(preds), 3),
        "erreurs_graves": sum(1 for p in preds if p["attendu"] == "NON_CONFORME" and p["predit"] == "CONFORME"),
        "base_legale_correcte": round(sum(p["article_ok"] for p in base_eval) / len(base_eval), 3) if base_eval else 0.0,
        "abstention_hors_sujet": round(sum(p["predit"] == "INDETERMINE" for p in hors_sujet) / len(hors_sujet), 3),
        "taux_indetermine": round(y_pred.count("INDETERMINE") / len(preds), 3),
        "repartition_predite": {c: y_pred.count(c) for c in VERDICTS},
    }


def main() -> None:
    worktree, jeu, seuil, sortie = sys.argv[1], os.path.abspath(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    sortie = os.path.abspath(sortie)
    os.chdir(worktree)
    sys.path.insert(0, os.path.abspath(worktree))
    from api.schemas import ClauseToAudit, PillarEnum, VerdictEnum
    from src.auditor import LexiAuditEngine

    engine = LexiAuditEngine(persist_directory="chroma_db",
                             master_json_path="data/lexiaudit_master_legal_corpus.json",
                             ollama_url="http://127.0.0.1:9")  # port fermé : repli déterministe, sans LLM
    with open(jeu, encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))

    preds: list[dict[str, Any]] = []
    for row in lignes:
        attendus = [a for a in row["articles_attendus"].split(";") if a]
        finding = engine.analyser_clause(ClauseToAudit(id=row["id"], text=row["clause"]),
                                         target_pillar=PillarEnum.ALL, similarity_threshold=seuil)
        verdict = finding.verdict.value if isinstance(finding.verdict, VerdictEnum) else str(finding.verdict)
        article = finding.legal_basis.canonical_id if finding.legal_basis else ""
        preds.append({"id": row["id"], "split": row["split"], "langue": row["langue"],
                      "categorie": row["categorie"], "attendu": row["verdict_attendu"], "predit": verdict, "article": article,
                      "article_ok": (article in attendus) if attendus else None})

    resultat = {"seuil": seuil, "test": metriques([p for p in preds if p["split"] == "test"]),
                "all": metriques(preds), "predictions": preds}
    os.makedirs(os.path.dirname(sortie), exist_ok=True)
    with open(sortie, "w", encoding="utf-8") as f:
        json.dump(resultat, f, ensure_ascii=False, indent=2)
    print(json.dumps(resultat["test"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

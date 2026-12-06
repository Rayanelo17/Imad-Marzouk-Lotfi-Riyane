"""
Porte de qualité de la CI : échoue (code 1) si le F1 macro du jeu dev est sous promote.min_f1,
ou si une clause illégale du jeu dev est déclarée CONFORME (erreur grave).

Utilisation : python scripts/evaluate.py && python scripts/quality_gate.py
"""

import json
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


def main() -> int:
    with open("params.yaml", "r", encoding="utf-8") as f:
        seuil = float(yaml.safe_load(f)["promote"]["min_f1"])
    with open(os.path.join("metrics", "eval_metrics.json"), "r", encoding="utf-8") as f:
        dev = json.load(f)["dev"]
    f1, graves = float(dev["f1_macro"]), int(dev["erreurs_graves"])
    if f1 < seuil:
        print(f"Échec : F1 macro dev {f1:.4f} < seuil {seuil}")
        return 1
    if graves > 0:
        print(f"Échec : {graves} clause(s) non conforme(s) déclarée(s) CONFORME sur le jeu dev")
        return 1
    print(f"Porte de qualité franchie : F1 macro dev {f1:.4f} >= {seuil}, aucune erreur grave")
    return 0


if __name__ == "__main__":
    sys.exit(main())

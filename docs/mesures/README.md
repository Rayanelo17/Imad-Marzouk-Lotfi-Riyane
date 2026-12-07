# Mesures de progression L2 → L3

Les trois versions du moteur sont mesurées sur le même jeu test (`data/eval/clauses_eval.csv`, 34 clauses `test`),
avec le même script (`scripts/mesurer_version.py`), sans LLM, et avec les définitions de `scripts/evaluate.py`.

| Fichier | Version | Commit | Seuil | F1 macro test | Erreurs graves |
|---|---|---|---|---|---|
| `eval_l2.json` | L2 · MVP du 30 novembre | `7ff095d` | 0,65 (défaut du MVP) | 0,577 | 8 / 17 |
| `eval_etape1.json` | Étape 1 · sécurité et abstention | `73b2a3e` | 0,45 | 0,351 | 0 / 17 |
| `eval_l3.json` | L3 · version rendue | `7059fd8` | 0,45 | 0,960 | 0 / 17 |

Chaque fichier contient les métriques du jeu test (`test`), de l'ensemble (`all`) et la prédiction de chaque clause.
Une erreur grave est une clause illégale déclarée conforme. Pour reproduire une mesure, voir l'en-tête de
`scripts/mesurer_version.py`.

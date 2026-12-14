# Tableau de conformité : LexiAudit Maroc face aux exigences du module

Module « Développement et déploiement d'applications intelligentes » (IA-DEV-G3).
Sources : Fiche de suivi (barème sur 100), livrable.md, rappel TP5 (MLflow, DVC), sujet TP5, énoncé TP6, appliquer_tp6.py.
État : branche `feat/conformite-pfa`, 6 décembre 2026.

Légende : ✅ conforme · ⚠️ partiel ou à faire par l'équipe · ❌ absent

## 1. Barème de la fiche de suivi (100 points)

| Critère | Pts | État | Preuve |
|---|---|---|---|
| A1 Problème et cas d'usage | 3 | ✅ | `fiche-cadrage-projet.md`, README |
| A2 Application fonctionnelle | 7 | ✅ | API, UI, RAG, verdicts motivés par article |
| A3 Qualité mesurée | 6 | ✅ | `data/eval/clauses_eval.csv` (68 clauses), `metrics/eval_metrics.json` : F1 test 0,96, 0 erreur grave |
| A4 Limites et robustesse | 4 | ✅ | Section « Limites » du README, abstention, mode dégradé |
| D1 Tests, couverture, typage | 6 | ✅ | 137 tests, couverture 75 %, mypy 0 erreur et bloquant en CI |
| D2 Docker, CI, une commande, dépendances figées | 5 | ✅ | Dockerfile en deux étapes, `docker compose up --build --wait`, `requirements*.txt` en `==` |
| D3 README, schéma, limites | 4 | ✅ | Schéma Mermaid, démarrage, MLOps, résultats, limites |
| D4 Commits réguliers, PR relues | 5 | ⚠️ | Commits par étape, PR #1 et #2 avec CI verte ; **aucun commit ni relecture d'Imad** |
| S1 Cadrage et squelette | 5 | ✅ | Fiche de cadrage, dossier de lancement |
| S2 MVP mesuré | 10 | ✅ | Évaluation reproductible (`dvc repro`) |
| S3 Déployé, évalué, soutenu | 10 | ⚠️ | Pile Docker vérifiée (smoke test 9/9), progression L2 → L3 mesurée (`docs/mesures/`) ; soutenance à faire |
| Soutenance (démo conteneurisée) | 20 | ⚠️ | Diapositives `docs/soutenance/LexiAudit_Maroc_soutenance.pptx` et `.pdf` (8 diapositives, sommaire et remerciements inclus, S1 à S5), discours (`discours.md`) et déroulé minuté avec démo et questions probables (`deroule_soutenance.md`) ; démo à répéter |
| Compte rendu (30 pages max) | 15 | ✅ | `Rapport_LexiAudit_Maroc.pdf` (21 pages, source `docs/rapport/rapport.html`) : R1 écarts avec la fiche de cadrage (ch. 3) et parcours d'une requête réelle (ch. 5), R2 choix comparés à une alternative écartée (ch. 6), R3 progression L2 → étape 1 → L3 chiffrée, matrices de confusion, résultats par catégorie et erreurs typiques de chaque version (ch. 11), R4 limites et pistes classées (ch. 13), R5 figures commentées et références |

## 2. TP5 : MLflow, DVC, MLOps

| Exigence | État | Preuve |
|---|---|---|
| DVC initialisé, données suivies | ✅ | `.dvc/config`, `data/raw.dvc` |
| Remote DVC + `dvc push` | ✅ | `monstockage` (`C:\dvc-remote`) |
| `dvc.yaml`, `dvc.lock`, `params.yaml` | ✅ | étapes `index` et `evaluate` |
| Runs MLflow (paramètres, métriques, artefacts, modèle) | ✅ | expérience `lexiaudit-rag` |
| Essais comparés (`dvc exp run`) | ✅ | seuils 0,35 / 0,45 / 0,55 / 0,75 |
| Promotion, alias `champion`, seuil, code 0/1 | ✅ | `scripts/promote.py`, registre `lexiaudit-rag` v1 |
| Service qui charge le champion | ✅ | `MODEL_PATH`, `predict.py --registre` |
| Tests automatisés | ✅ | `tests/test_mlops_pipeline.py` |
| Réponses aux questions | ✅ | `REPONSES.md` |
| Captures `mlflow ui` | ✅ | `docs/captures/` : essais, F1 par seuil, comparaison, registre `champion` |

## 3. TP6 : conteneurisation

| Contrôle | État | Preuve |
|---|---|---|
| FROM slim à version figée, deux étapes, `COPY --from` | ✅ | `python:3.12.9-slim AS builder` / `runtime` |
| Aucun secret dans ENV/ARG, ordre requirements → pip → code, `--no-cache-dir` | ✅ | `tests/test_tp6_conformite_docker.py` |
| USER non-root, HEALTHCHECK, CMD exec `uvicorn api.main:app --host 0.0.0.0` | ✅ | Dockerfile |
| Compose api/ui, port 8000, `env_file`, `MODEL_PATH`, `./models:/models:ro` | ✅ | `docker-compose.yml` |
| `ui` après `api` healthy, `API_URL=http://api:8000` | ✅ | `docker-compose.yml` |
| Service `mlflow` sous le profil `tracking` | ✅ | `docker-compose.yml` |
| `.dockerignore`, `.gitignore` | ✅ | |
| `etapes/Dockerfile.v1`, `v2`, `Dockerfile.autonome` (bonus) | ✅ | |
| Smoke test 9 contrôles | ✅ | 9/9, sortie dans `docs/RAPPORT_TP6.md` |
| Rapport TP6, questions Q1 à Q5 | ✅ | `docs/RAPPORT_TP6.md` : mesures v1/v2/v3 (cache, tailles, contexte) et réponses |
| Tags `tp5`, `tp6` | ⚠️ | poussés ; `tp6` pointe sur le commit d'avant les mesures, à déplacer sur le dernier commit |

## 4. Reste à faire par l'équipe

1. Imad ajoute au moins un commit, par exemple 20 à 30 clauses de test rédigées sans regarder les règles, pour
   une mesure indépendante. Les PR #1 et #2 ont été fusionnées sans sa relecture.
2. Relire le rapport, en particulier la section 14.2 (rôles et contributions), et l'ajuster si besoin.
3. Déplacer le tag `tp6` sur le dernier commit (`git tag -f -a tp6` puis `git push -f origin refs/tags/tp6`).
4. Répéter la démo de soutenance en suivant `docs/soutenance/deroule_soutenance.md` (12 minutes de présentation et de démo, 8 minutes de questions ; chacun répond seul à au moins une question).
5. Régénérer les clés d'API de `.env` avant la démo.

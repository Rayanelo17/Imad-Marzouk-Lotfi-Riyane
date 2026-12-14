# 🏛️ LexiAudit Maroc — Moteur d'Audit Juridique Bilingue

[![CI](https://github.com/Rayanelo17/Imad-Marzouk-Lotfi-Riyane/actions/workflows/ci.yml/badge.svg)](https://github.com/Rayanelo17/Imad-Marzouk-Lotfi-Riyane/actions/workflows/ci.yml)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688.svg)](https://fastapi.tiangolo.com/)
[![DVC](https://img.shields.io/badge/data-DVC-945DD6.svg)](https://dvc.org/)
[![MLflow](https://img.shields.io/badge/tracking-MLflow-0194E2.svg)](https://mlflow.org/)

> **Audit de conformité de clauses contractuelles au droit marocain, en français et en arabe.**
> Code du travail (loi 65-99), protection des données personnelles (loi 09-08) et D.O.C.
> Projet de fin de module EMSI 5 — Développement et déploiement d'applications intelligentes (A. Larhlimi).

LexiAudit reçoit une clause (« Le salarié percevra 2 500 MAD net par mois »), retrouve l'article de loi
applicable dans un corpus officiel de 1 896 articles, puis rend un verdict **CONFORME**, **NON_CONFORME** ou
**INDETERMINE** motivé par l'article cité. Quand aucun texte ne correspond avec assez de certitude,
il s'abstient au lieu d'inventer une réponse.

---

## Démarrage en une commande (Docker)

```bash
cp .env.example .env          # puis renseigner les 4 clés API_KEY_* (une par rôle)
python -c "import secrets; print(secrets.token_urlsafe(32))"
dvc pull                      # récupère chroma_db/ et data/raw/ (ou : dvc repro)
docker compose up --build --wait
python scripts/smoke_test.py  # test de réception : 9/9 attendu
```

| Service | URL | Rôle |
|---|---|---|
| API FastAPI | http://localhost:8000/docs | audit, RBAC `X-API-Key`, `/health`, `/metrics` |
| UI Streamlit | http://localhost:8501 | tableau de bord d'audit |
| MLflow (profil `tracking`) | http://localhost:5000 | `docker compose --profile tracking up -d mlflow` |

## Architecture

```mermaid
flowchart LR
    subgraph Client
        UI[UI Streamlit :8501]
        WEB[Client web]
        JAVA[Passerelle Spring Boot :8085]
    end
    subgraph API["API FastAPI :8000 (conteneur non-root)"]
        AUTH[RBAC X-API-Key] --> ENG[LexiAuditEngine]
        ENG --> RET[Recherche vectorielle top_k]
        RET --> RR[Re-ranker juridique]
        RR --> ABS{Score >= seuil ?}
        ABS -- non --> IND[INDETERMINE]
        ABS -- oui --> RULES[Règles chiffrées art. 14, 143, 184, 205, 231, 356, loi 09-08]
        RULES --> LLM[LLM local Ollama, facultatif]
    end
    UI & WEB & JAVA --> AUTH
    RET --- CHROMA[(chroma_db<br/>volume, sortie DVC)]
    ENG --- CHAMP[/models/champion.json<br/>volume :ro/]
    subgraph MLOps
        RAW[data/raw PDF officiels<br/>DVC] --> CORPUS[corpus JSON 1 896 articles]
        CORPUS -->|dvc stage index| CHROMA
        CHROMA -->|dvc stage evaluate| EVAL[metrics/eval_metrics.json + run MLflow]
        EVAL -->|scripts/promote.py| REG[(Registre MLflow<br/>lexiaudit-rag@champion)]
        REG --> CHAMP
    end
```

| Dossier | Contenu |
|---|---|
| `src/` | moteur d'audit (`auditor.py`), re-ranker (`legal_classifier.py`), règles chiffrées (`legal_rules.py`), configuration, monitoring |
| `api/` | API FastAPI versionnée `/api/v1`, schémas Pydantic, authentification |
| `ui/` | interface Streamlit et client HTTP découplé |
| `scripts/` | `build_index.py`, `evaluate.py`, `promote.py`, `predict.py`, `quality_gate.py`, `smoke_test.py`, `mesurer_version.py` |
| `data/` | corpus juridique JSON (Git), `raw/` (DVC), `eval/clauses_eval.csv` (jeu annoté) |
| `etapes/` | Dockerfile v1 et v2 (versions intermédiaires du TP6) |
| `interop-java/` | passerelle Spring Boot |
| `docs/` | rapport de projet complet (`rapport/`, PDF `Rapport_LexiAudit_Maroc.pdf`, 21 pages), logo de l'école (`assets/`), rapport TP6, tableau de conformité, mesures L2 → L3 (`mesures/`), diapositives PowerPoint et PDF (8 diapositives), discours et déroulé de soutenance (`soutenance/`) |

## MLOps : DVC + MLflow (TP5)

LexiAudit n'entraîne pas de poids : ce qui est versionné, comparé et promu est la **configuration du moteur RAG**
(seuil d'abstention, `top_k`, usage du LLM, modèle d'embedding), évaluée sur un jeu annoté.

```bash
pip install -r requirements-dev.txt
dvc pull                                   # données brutes + index depuis le remote (C:\dvc-remote)
dvc repro                                  # index -> evaluate (rien n'est rejoué si rien n'a changé)
dvc exp run --set-param eval.similarity_threshold=0.75
dvc exp show --only-changed
python scripts/promote.py                  # registre lexiaudit-rag, alias champion (code 1 si refusé)
python scripts/predict.py --registre "La période d'essai de l'ouvrier est fixée à deux mois."
mlflow ui --backend-store-uri sqlite:///mlflow.db
```

| Fichier | Rôle |
|---|---|
| `params.yaml` | seuil, `top_k`, `recall_k`, `use_llm`, seuil de promotion `promote.min_f1` |
| `dvc.yaml` / `dvc.lock` | étapes `index` et `evaluate`, empreintes figées |
| `data/raw.dvc` | empreinte des textes officiels (PDF, DOCX) |
| `metrics/eval_metrics.json` | métriques suivies par DVC |
| `models/champion.json` | configuration promue, lue par l'API via `MODEL_PATH` |

## Résultats (jeu annoté, mode déterministe sans LLM)

68 clauses annotées (`data/eval/clauses_eval.csv`) : 32 non conformes, 23 conformes, 13 où l'abstention est
attendue (hors sujet et pièges), dont 8 en arabe ; 34 en `dev` (réglages), 34 en `test` (score final).

| Seuil d'abstention | F1 macro dev | F1 macro test | Taux INDETERMINE |
|---|---|---|---|
| 0,35 | 1,000 | 0,960 | 20,6 % |
| **0,45 (champion)** | **1,000** | **0,960** | 20,6 % |
| 0,55 | 1,000 | 0,960 | 20,6 % |
| 0,75 | 1,000 | 0,931 | 22,1 % |

Sur le jeu test : exactitude 97,1 %, rappel@5 des articles 100 %, abstention correcte sur 100 % des textes
hors sujet, **0 clause illégale déclarée conforme**. Exactitude : 100 % en français, 87,5 % en arabe.

Progression mesurée sur le même jeu test, avec `scripts/mesurer_version.py` et sans LLM (détails dans `docs/mesures/`) :

| Version | F1 macro test | Clauses illégales déclarées conformes |
|---|---|---|
| L2 · MVP du 30 novembre (`7ff095d`) | 0,577 | 8 / 17 |
| Étape 1 · sécurité et abstention (`73b2a3e`) | 0,351 | 0 / 17 |
| L3 · version rendue (`7059fd8`) | 0,960 | 0 / 17 |

## Limites

- **Score optimiste** : les règles et le jeu d'évaluation ont été écrits par la même équipe. Un jeu de test
  rédigé à l'aveugle par une autre personne est nécessaire pour une mesure indépendante.
- **Couverture juridique partielle** : les règles chiffrées couvrent SMIG, période d'essai (CDI), durée du travail,
  repos hebdomadaire, congé annuel, âge minimum et quelques obligations de la loi 09-08. Hors de ces sujets,
  sans LLM, la réponse est INDETERMINE.
- **Arabe** : la morphologie (préfixes comme « لل ») n'est pas analysée ; exemple d'échec : E064.
- **LLM local** : le mode avec Ollama n'est pas évalué (non déterministe, lent sur CPU) ; le champion actuel le désactive.
- **SMIG** : valeurs configurables (`SMIG_HORAIRE`, `SMIG_MENSUEL_NET`) à vérifier au Bulletin officiel.
- Outil d'aide à la décision : il ne remplace pas l'avis d'un juriste.

## Configuration

- **Clés d'API** : aucune clé en dur. En `development`, des clés aléatoires sont générées si elles manquent ;
  en `production`, l'API refuse de démarrer sans 4 clés distinctes d'au moins 24 caractères.
- **CORS** : liste explicite d'origines (`"*"` refusé en production).
- **`/metrics`** : clé ADMIN ou AUDITEUR_GLOBAL requise, sauf `METRICS_PUBLIC=true`.
- **Champion** : `MODEL_PATH` (seuil, `top_k`, LLM) ; `DEFAULT_SIMILARITY_THRESHOLD`, `TOP_K`, `USE_LLM` l'emportent s'ils sont définis.
- **Mode dégradé** : sans index vectoriel, `/health` renvoie `DEGRADED` et les clauses non couvertes sont INDETERMINE.

## Développement

```bash
python -m venv .venv && .venv\Scripts\activate
pip install -r requirements-dev.txt && pip install --no-deps -e .
pytest -q --cov=src --cov=api --cov=ui        # 137 tests, couverture 75 %
ruff check src api ui tests scripts && mypy --explicit-package-bases --ignore-missing-imports src api ui scripts
```

Arrêter la pile Docker (`docker compose stop`) avant de lancer les tests : l'API conteneurisée et les tests
ouvrent le même index `./chroma_db`, et deux processus qui l'écrivent en même temps peuvent le corrompre
(`no such table: collections`). Réparation : `dvc checkout --force chroma_db`.

La CI GitHub Actions exécute ruff, mypy (bloquant), les tests avec couverture, reconstruit l'index, évalue le jeu
annoté et échoue si le F1 macro dev passe sous `promote.min_f1` ou si une clause illégale est déclarée conforme.
Elle valide ensuite `docker-compose.yml` et construit l'image.

## 👥 Auteurs
- **Riyane Abdelkader** (`rayanelotfi021@gmail.com`)
- **Imad** — EMSI Casablanca 2026

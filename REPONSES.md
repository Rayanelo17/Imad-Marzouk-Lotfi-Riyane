# Réponses aux questions du TP5, transposées à LexiAudit

Dans sentiment-app, le pipeline entraîne un modèle TF-IDF + régression logistique. Dans LexiAudit, aucun poids
n'est entraîné : le « modèle » versionné et promu est la **configuration du moteur RAG** (seuil d'abstention,
`top_k`, usage du LLM, modèle d'embedding), évaluée sur `data/eval/clauses_eval.csv` (68 clauses, splits dev et test).
Le paramètre que l'on fait varier est `eval.similarity_threshold` (au lieu de `train.ngram_max`).

## 1. Les essais

| Run MLflow | Seuil | F1 macro dev | F1 macro test | Taux INDETERMINE |
|---|---|---|---|---|
| seuil0.35-topk10 (`dvc exp run`) | 0,35 | 1,000 | 0,960 | 20,6 % |
| seuil0.45-topk10 (référence, `dvc repro`) | 0,45 | 1,000 | 0,960 | 20,6 % |
| seuil0.55-topk10 (`dvc exp run`) | 0,55 | 1,000 | 0,960 | 20,6 % |
| seuil0.75-topk10 (`dvc exp run`) | 0,75 | 1,000 | 0,931 | 22,1 % |

**Q1. Quel run est promu, et pourquoi ?** `promote.py` trie les runs terminés de l'expérience `lexiaudit-rag`
par `dev_f1_macro` décroissant, puis par date décroissante. Les seuils 0,35, 0,45 et 0,55 sont à égalité (1,000)
sur dev : c'est le run de référence 0,45, le plus récent, qui est promu (version 1, alias champion).
La sélection se fait sur dev et jamais sur test, pour que le score test reste une mesure non biaisée.

**Q2. Pourquoi le score baisse-t-il avec un seuil de 0,75 ?** Après re-ranking, les clauses juridiques
obtiennent des scores entre 0,73 et 0,98. Avec un seuil de 0,75, la clause E042 du jeu test (« Le salarié
s'interdit de contester toute sanction disciplinaire », score 0,73) passe sous le seuil : le moteur s'abstient
(INDETERMINE) au lieu de signaler la violation du droit de se défendre (article 62). L'abstention protège contre les
réponses inventées, mais un seuil trop haut fait perdre des réponses justes.

**Q3. Pourquoi un paramètre plus strict ne gagne-t-il pas toujours ?** Le seuil arbitre entre deux erreurs :
répondre sans base légale (seuil trop bas) et se taire alors qu'un article s'applique (seuil trop haut). Entre 0,35
et 0,55, le résultat ne change pas, car les textes hors sujet obtiennent au plus 0,37 et les règles chiffrées
s'abstiennent d'elles-mêmes quand elles ne trouvent pas d'information. Le seuil compte surtout quand le LLM est
actif, puisque le LLM répond dès qu'on lui fournit un article.

## 2. Promotion et refus

```text
> python scripts/promote.py
Promu : version 1 (dev_f1_macro 1.0000, run 00c29f2b92bd4c27b182e1b770b6b087, seuil 0.45, top_k 10)
code de retour : 0

(seuil promote.min_f1 porté à 1.01)
Refusé : dev_f1_macro 1.0000 < seuil 1.01 (run 00c29f2b92bd4c27b182e1b770b6b087)
code de retour : 1
```

**Q4. À quoi sert le code de retour 1 ?** Il permet à une chaîne automatisée (CI, script de déploiement)
de s'arrêter sans lire la sortie texte : une configuration moins bonne que le seuil n'est jamais servie.
Il sert à l'équipe qui maintient la CI et protège les utilisateurs de l'API. Dans LexiAudit,
`scripts/quality_gate.py` applique la même règle dans GitHub Actions.

## 3. Registre et prédictions

**Q5. Si l'alias champion passe à une version 2 ?** `predict.py --registre` charge
`models:/lexiaudit-rag@champion` : il utilisera la version 2 sans aucune modification de code. Côté API,
`promote.py` réécrit `models/champion.json`, monté en lecture seule dans le conteneur : un redémarrage de
l'API suffit, sans reconstruire l'image.

**Q6. Fichier local et registre peuvent-ils différer ?** Oui. `models/champion.json` n'est mis à jour que par
`promote.py`, alors que `dvc exp run` modifie `params.yaml` dans l'espace de travail. Exemple : juste après
`dvc exp run --set-param eval.similarity_threshold=0.75`, `params.yaml` contient 0,75, mais le registre sert
toujours 0,45. La clause E042 (« Le salarié s'interdit de contester toute sanction disciplinaire », meilleur
score 0,73) est NON_CONFORME avec le registre (seuil 0,45) mais devient INDETERMINE avec le seuil de l'espace
de travail (0,75).

**Q7. Run `python scripts/evaluate.py` contre run `dvc exp run` ?** Les deux s'appellent `seuil<valeur>-topk<k>`
et ont les mêmes paramètres journalisés. La différence est dans le tag `lancement` : `python scripts/evaluate.py`
pour un lancement direct, `dvc exp run` pour une expérience DVC, avec le nom de l'expérience dans le tag
`dvc_exp` (ex. `funny-rube` pour le seuil 0,55). Une expérience DVC est en plus rattachée à un commit d'expérience qui fige le code
et les données.

## 4. Tests et pipeline

**Q8. `pytest -q`** : 136 tests réussis (couverture 75 %). Ils vérifient la sécurité de l'API (RBAC, clés,
CORS), la classification et le re-ranking, les règles chiffrées (articles 14, 143, 184, 205, 231, loi 09-08),
la cohérence `dvc.yaml` / `params.yaml` / scripts, le calcul des métriques, la promotion MLflow acceptée puis
refusée (base SQLite temporaire, sans toucher à `mlflow.db`), la conformité du Dockerfile et de Compose,
le monitoring et l'interface Streamlit.

**Q9. Quelles étapes sont rejouées quand on modifie un paramètre ?** En modifiant `eval.similarity_threshold`,
seule l'étape `evaluate` est relancée : `index` ne dépend que de `index.embedding_model`, `index.collection`,
du corpus et de son script, inchangés. En modifiant `index.embedding_model`, les deux étapes sont rejouées,
car `evaluate` dépend de `chroma_db`, sortie de `index`.

**Bonus. `dvc.yaml` contre `MLproject` ?** `MLproject` décrit comment lancer un point d'entrée (environnement,
paramètres), mais ne connaît ni les dépendances entre étapes, ni les empreintes des données, ni le cache :
il relance tout à chaque fois. `dvc.yaml` décrit le graphe complet (deps, params, outs) et ne rejoue que ce qui
a changé, avec des données restituées par `dvc pull`. `MLproject` ne peut donc pas reproduire le pipeline seul.

## 5. Justification et ouverture

**Q10. Pourquoi `promote.min_f1 = 0,70` ?** C'est le seuil en dessous duquel on considère qu'un outil d'aide
à l'audit induirait plus en erreur qu'il n'aiderait : un F1 macro de 0,70 sur trois classes équilibrées
correspond environ à une erreur sur trois clauses. La porte de qualité exige en plus zéro erreur grave
(clause illégale déclarée conforme). Sans seuil, n'importe quelle configuration, même dégradée par une
régression du code ou du corpus, pourrait être promue et servie automatiquement.

**Q11. Comment une application utilise-t-elle le champion ?** L'API FastAPI lit au démarrage
`MODEL_PATH=/models/champion.json` (volume en lecture seule) et applique le seuil, le `top_k` et le mode LLM
promus ; `/health` expose la version servie. Git fixe le code, `params.yaml` et `dvc.lock` ; DVC restitue les
textes de loi et l'index vectoriel exacts ; MLflow garde l'historique des essais, le registre et l'alias.
Changer de configuration revient à déplacer l'alias et à redémarrer l'API, sans modifier le code.

## Livrable : contrôle avant rendu

- [x] Commits par étape (évaluation, DVC, MLOps, Docker, documentation).
- [x] `dvc.yaml`, `dvc.lock`, `params.yaml`, `data/raw.dvc` et `.gitignore` versionnés.
- [x] `dvc exp show --only-changed` affiche les expériences.
- [ ] Captures de `mlflow ui` (comparaison des essais, registre) à ajouter dans `docs/captures/`.

# Rapport TP6 : conteneurisation de LexiAudit

Binôme : Riyane Abdelkader, Imad. Dépôt poussé avec le tag `tp6`.

> **À compléter avec vos propres mesures.** Les cases « à mesurer » doivent être remplies en exécutant
> les commandes indiquées sur votre poste (Docker Desktop démarré). L'énoncé précise que les mesures du
> rapport doivent être les vôtres.

## 1. Fichiers rendus

| Fichier | Contenu |
|---|---|
| `etapes/Dockerfile.v1` | version naïve : `COPY . .` puis `pip install`, une seule étape, root |
| `etapes/Dockerfile.v2` | ordre des couches optimisé, non-root, HEALTHCHECK, CMD exec |
| `Dockerfile` | version finale en deux étapes (builder + runtime), modèle d'embedding préchargé |
| `Dockerfile.autonome` + `Dockerfile.autonome.dockerignore` | extension : image sans volume |
| `.dockerignore` | exclut `.git`, `.venv`, `.env`, caches, `chroma_db/`, `models/`, données brutes |
| `docker-compose.yml` | services `api`, `ui`, `mlflow` (profil `tracking`) |
| `scripts/smoke_test.py` | test de réception, 9 contrôles |
| `tests/test_tp6_conformite_docker.py` | tests de conformité (Dockerfile et Compose) |

Le chemin de la configuration servie est externalisé : `MODEL_PATH=/models/champion.json` (lu par
`src/config.py`), comme `api/model.py` dans sentiment-app. Les ports et le niveau de log (`LOG_LEVEL`) se règlent
dans `.env` sans reconstruire l'image.

## 2. Mesures

```powershell
# Contexte de construction : sans puis avec .dockerignore (T3)
Rename-Item .dockerignore .dockerignore.off
docker build -f etapes/Dockerfile.v1 -t lexiaudit-api:v1 . 2>&1 | Select-String "transferring context"
Rename-Item .dockerignore.off .dockerignore
docker build -f etapes/Dockerfile.v1 -t lexiaudit-api:v1 . 2>&1 | Select-String "transferring context"

# Cache (T4-T5) : modifier un commentaire dans api/main.py puis reconstruire
Measure-Command { docker build -f etapes/Dockerfile.v1 -t lexiaudit-api:v1 . }
Measure-Command { docker build -f etapes/Dockerfile.v2 -t lexiaudit-api:v2 . }

# Tailles (T7)
docker build -t lexiaudit-api:tp6 .
docker images lexiaudit-api --format "{{.Tag}} {{.Size}}"
docker history lexiaudit-api:tp6
```

| Mesure | v1 | v2 | v3 (finale) |
|---|---|---|---|
| Contexte envoyé sans `.dockerignore` | à mesurer | — | — |
| Contexte envoyé avec `.dockerignore` | à mesurer | à mesurer | à mesurer |
| Reconstruction après modification de `api/main.py` | à mesurer (pip relancé) | à mesurer (pip CACHED) | à mesurer |
| Taille de l'image | à mesurer | à mesurer | à mesurer |

## 3. Test de réception

```powershell
docker compose up --build --wait
python scripts/smoke_test.py --no-up
pytest -q tests/test_tp6_conformite_docker.py
```

Sortie attendue : `Résultat : 9/9`. Coller ici la sortie obtenue :

```text
à compléter
```

## 4. Questions de compréhension

**Q1. Cache.** Docker réutilise une couche tant que l'instruction et les fichiers qu'elle copie sont identiques.
Dans la v1, `COPY . .` précède `pip install` : modifier un commentaire de `api/main.py` change l'empreinte de la
couche `COPY`, ce qui invalide toutes les couches suivantes, dont l'installation des dépendances. Dans la v2 et la
version finale, seul `requirements.txt` est copié avant `pip install` ; le code est copié après. Une modification du
code n'invalide que les couches de code, et l'installation reste `CACHED`. Si l'on modifie `requirements.txt`,
la couche `pip install` et toutes les suivantes sont reconstruites, ce qui est voulu.

**Q2. Réseau.** (a) Dans un conteneur, `127.0.0.1` désigne le conteneur lui-même : un serveur qui n'écoute que
sur cette adresse est injoignable depuis l'hôte via le port publié. `0.0.0.0` écoute sur toutes les interfaces,
dont celle du réseau Docker. (b) Dans le service `ui`, `localhost` désignerait le conteneur `ui`, où aucune API ne
tourne. Compose crée un réseau où chaque service est joignable par son nom : `http://api:8000`.

**Q3. Multi-étapes.** Tailles : à mesurer (v2 et v3). L'essentiel de l'image est occupé par PyTorch, transformers,
ChromaDB et le modèle d'embedding (environ 470 Mo) ; l'utilisation de l'index PyTorch CPU évite déjà plusieurs Go
de bibliothèques CUDA. Le gain de la construction en deux étapes est ici limité, car presque tout ce qui est installé
sert à l'exécution. Elle réduit fortement la taille quand la construction demande des outils absents à l'exécution :
compilateurs (`gcc`, en-têtes), compilation de roues natives, front-end à bâtir, ou caches de téléchargement.

**Q4. Modèle en volume.** Avantages : changer de configuration champion ou d'index sans reconstruire l'image ;
image plus légère, réutilisable entre environnements. Inconvénients : l'image seule ne suffit pas à démarrer
(dépendance à `dvc pull` et au bon montage) ; risque de décalage entre la version du code et celle de l'index monté.
En production, on embarque plutôt l'index et la configuration dans l'image (`Dockerfile.autonome`) quand on veut un
artefact immuable et traçable, déployé sur des machines sans accès au remote DVC (Kubernetes, serverless), avec
retour arrière par simple changement de tag.

**Q5. Hygiène et secrets.** Sans `.dockerignore`, le contexte envoie `.env` (les 4 clés d'API) et `.git` dans
l'image : toute personne qui récupère l'image peut lire les clés (`docker run … cat /app/.env`) et l'historique
Git. Il envoie aussi `.venv` et les caches, ce qui alourdit le contexte et l'image (observations T3 : à compléter
avec vos mesures). Pour une clé destinée à un service externe : la fournir à l'exécution par variable
d'environnement (`env_file: .env`, non versionné, ou `environment`), ou par un secret Docker Compose monté dans
`/run/secrets` ; jamais par `ENV`, `ARG` ou `COPY` dans le Dockerfile, ni dans Git. En CI, utiliser les secrets
GitHub Actions.

## 5. Extension : image autonome

```powershell
docker build -f Dockerfile.autonome -t lexiaudit-api:autonome .
docker run -d -p 8002:8000 --env-file .env --name lexiaudit-autonome lexiaudit-api:autonome
curl http://localhost:8002/health
```

Première tentative attendue en échec : le `.dockerignore` principal exclut `chroma_db/` et `models/`, donc
`COPY chroma_db/` ne trouve rien dans le contexte. Résolution sans modifier `.dockerignore` : BuildKit utilise
en priorité `Dockerfile.autonome.dockerignore` pour ce Dockerfile, qui autorise ces deux dossiers.

## 6. Difficultés rencontrées

- `dvc exp run` restaure l'espace de travail pendant l'exécution : des fichiers modifiés pendant une expérience
  ont été écrasés. Correction : ne rien modifier pendant les expériences, puis `git checkout params.yaml` et
  `dvc repro` pour revenir à la référence.
- Le premier commit DVC a embarqué des fichiers déjà indexés (`git mv`, `git rm --cached`) : commits refaits
  avec les bons fichiers avant publication.
- À compléter avec vos propres pannes Docker (message exact, cause, correction).

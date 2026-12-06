# Rapport TP6 : conteneurisation de LexiAudit

Binôme : Riyane Abdelkader, Imad. Dépôt poussé avec le tag `tp6`.

Mesures prises le 6 décembre 2026 sur le poste de développement (Windows 11, Docker Desktop, BuildKit).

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
| Première construction | 495 s | 656 s | 604 s |
| Reconstruction après modification de `api/main.py` | **736 s**, `pip install` relancé (288 s) | **14 s**, `pip install` CACHED | **3 s**, `pip install` et modèle CACHED |
| Taille de l'image (`docker images`) | 4,07 Go | 3,07 Go | 3,96 Go |

Contexte de construction :

- avec `.dockerignore` : 24,96 Mo au premier envoi, dont 24,8 Mo pour le corpus `data/*.json`. Les envois
  suivants font 15 à 16 ko, car BuildKit ne retransmet que les fichiers modifiés ;
- sans `.dockerignore` : non construit, pour ne pas copier `.env` dans une image avec le `COPY . .` de la v1.
  Estimation par la taille des dossiers exclus : au moins 2,2 Go (`.venv` 2,1 Go, `.git` 50 Mo,
  `chroma_db/` 23 Mo, données brutes 37 Mo), soit environ 90 fois plus.

Couches de l'image finale (`docker history lexiaudit-api:tp6`) :

| Couche | Taille |
|---|---|
| Dépendances Python (`COPY --from=builder /install`), dont PyTorch CPU | 2,22 Go |
| Modèle d'embedding préchargé (`/opt/hf`) | 480 Mo |
| Corpus juridique `data/*.json` | 24,8 Mo |
| Code (`src/`, `api/`, `ui/`, `web/`) | moins de 1 Mo |
| `curl` et utilisateur non-root | 4 Mo |

Lecture des résultats :

- La v1 recopie tout le code avant `pip install` : un commentaire modifié relance toute l'installation.
  La v2 et la v3 ne recopient que les couches de code.
- La v1 pèse 1 Go de plus que la v2, surtout parce qu'elle garde le cache de pip (pas de `--no-cache-dir`).
- La v3 pèse 0,9 Go de plus que la v2 parce qu'elle embarque le modèle d'embedding (480 Mo), pour démarrer
  sans accès Internet (`HF_HUB_OFFLINE=1`). La v2 le télécharge au premier démarrage.
- Une première mesure de la v3 après modification a donné 442 s : le cache de BuildKit avait été purgé
  pendant les constructions v1 et v2 (environ 7 Go de couches). Refaite avec le cache présent : 3 s.

## 3. Test de réception

```powershell
docker compose up --build --wait
python scripts/smoke_test.py --no-up
pytest -q tests/test_tp6_conformite_docker.py
```

Pile démarrée et `healthy` en 29 s (`docker compose up --build --wait`). Sortie obtenue :

```text
[OK   ] 1. compose up --wait (api, ui healthy) - pile déjà démarrée
[OK   ] 2. GET /health = 200 - HTTP 200, statut HEALTHY
[OK   ] 3. index vectoriel et champion chargés - index chargé=True, champion v1
[OK   ] 4. clause sous le SMIG -> NON_CONFORME - verdict NON_CONFORME
[OK   ] 5. clause au-dessus du SMIG -> CONFORME - verdict CONFORME
[OK   ] 6. texte vide -> 422 - HTTP 422
[OK   ] 7. Streamlit /_stcore/health = 200 - HTTP 200
[OK   ] 8. conteneur api non-root - uid 1000
[OK   ] 9. pas de .env ni .venv dans l'image - ni .env ni .venv dans /app

Résultat : 9/9
```

Le service `mlflow` (`docker compose --profile tracking up -d mlflow`) répond aussi : `GET /health` = 200.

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

**Q3. Multi-étapes.** Tailles mesurées : v2 3,07 Go, v3 3,96 Go ; la différence vient du modèle préchargé
dans la v3 (480 Mo), pas de la construction en deux étapes. L'essentiel de l'image est occupé par PyTorch, transformers,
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
Git. Il envoie aussi `.venv` et les caches, ce qui alourdit le contexte et l'image (T3 : au moins 2,2 Go sans
`.dockerignore`, contre 25 Mo avec). Pour une clé destinée à un service externe : la fournir à l'exécution par variable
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
- `docker build` échouait depuis le terminal Git Bash avec
  `error getting credentials - err: exec: "docker-credential-desktop": executable file not found in %PATH%`.
  Cause : le dossier des binaires de Docker Desktop n'était pas dans le `PATH` de ce terminal. Correction :
  ajouter `C:\Program Files\Docker\Docker\resources\bin` au `PATH` (ou utiliser PowerShell).
- Docker Desktop ne démarrait pas au premier essai : relancé manuellement avant les mesures.
- Purge du cache BuildKit entre deux constructions (voir section 2) : mesure de cache refaite.

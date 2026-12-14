# Déroulé de la soutenance (20 minutes)

Format imposé par la fiche de suivi pour un binôme : **12 minutes de présentation et de démonstration, puis 8 minutes
de questions**. La démonstration se fait **en direct sur l'application conteneurisée** : une démo seulement
enregistrée plafonne le critère S2 au niveau « Passable ». Chaque membre doit répondre seul à au moins une question (S4).

Barème de la soutenance : S1 problème et architecture (4), S2 démonstration (6), S3 résultats et regard critique (4),
S4 réponses aux questions (5, noté par membre), S5 forme et temps (1).

Support : `docs/soutenance/LexiAudit_Maroc_soutenance.pptx` (PowerPoint, notes de l'orateur incluses) ou `docs/soutenance/presentation.pdf` (source `presentation.html`), 11 diapositives. Texte à dire, diapositive par diapositive : [discours.md](discours.md).
Version courte en 6 diapositives : `docs/soutenance/LexiAudit_Maroc_soutenance_6_diapositives.pptx`, avec son texte
[discours_6_diapositives.md](discours_6_diapositives.md) (même démonstration, même minutage total).

## Avant la séance (la veille et 15 minutes avant)

1. Régénérer les clés d'API de `.env` et garder la clé ADMIN ou AUDITEUR à portée de main pour la saisir dans l'interface.
2. Lancer la pile une fois la veille, pour que l'image soit déjà construite :
   ```powershell
   docker compose up --build --wait
   ```
3. Juste avant de passer : vérifier que la pile répond.
   ```powershell
   python scripts/smoke_test.py --no-up
   ```
   Résultat attendu : `9/9`.
4. Ouvrir trois onglets : l'interface (http://localhost:8501), http://localhost:8000/api/v1/health et, si le
   profil `tracking` est lancé, MLflow (http://localhost:5000, registre `lexiaudit-rag`).
5. Ne pas lancer `pytest` pendant que les conteneurs tournent : ils partagent `./chroma_db`.

## Minutage proposé

| Temps | Diapositive | Qui | Message à faire passer |
|---|---|---|---|
| 0:00 – 0:30 | 1. Titre | Imad | Le projet en une phrase |
| 0:30 – 1:30 | 2. Problème | Riyane | Pourquoi une PME en a besoin ; abstention plutôt qu'invention |
| 1:30 – 2:30 | 3. Périmètre et écarts | Riyane | Ce qui a changé depuis le cadrage, et pourquoi |
| 2:30 – 3:30 | 4. Architecture | Imad | Le parcours d'une requête, de l'interface à l'article cité |
| 3:30 – 8:30 | 5. Démonstration en direct | Imad (clavier), Riyane (commente) | Voir ci-dessous |
| 8:30 – 9:15 | 6. Résultats | Riyane | 0,96 de F1 et 0 erreur grave sur un jeu test séparé |
| 9:15 – 10:00 | 7. Progression L2 → L3 | Riyane | La progression est mesurée, pas affirmée |
| 10:00 – 10:45 | 8. Erreurs typiques | Riyane | Chaque erreur a mené à un correctif |
| 10:45 – 11:20 | 9. Déploiement et MLOps | Imad | Une commande, des mesures, une CI qui bloque |
| 11:20 – 11:50 | 10. Limites et pistes | Imad | Regard critique, pistes classées |
| 11:50 – 12:00 | 11. Questions | les deux | |

La répartition « Qui » est une proposition : adaptez-la, mais gardez la règle de la fiche, chacun doit présenter et
répondre.

## Démonstration (5 minutes)

| Étape | Action | Résultat attendu |
|---|---|---|
| 1 | Montrer le terminal : `docker compose ps` puis `python scripts/smoke_test.py --no-up` | api et ui `healthy`, `9/9` |
| 2 | Interface : saisir la clé, bouton « Salaire sous SMIG », lancer l'audit | `NON_CONFORME`, article 356 |
| 3 | Coller : `La période d'essai de l'employé est fixée à quatre mois.` | `NON_CONFORME`, article 14, limite de 45 jours |
| 4 | Coller : `يتقاضى الأجير أجرا شهريا قدره 2000 درهم.` | `NON_CONFORME`, article 356 en arabe |
| 5 | Bouton « Clause Hors Sujet » (ou `La recette du tajine nécessite trois heures de cuisson à feu doux.`) | `INDETERMINE` : le moteur s'abstient |
| 6 | Onglet `/api/v1/health` | statut `HEALTHY`, index chargé, configuration champion v1 |

Plan B si quelque chose casse : la pile fonctionne sans Internet (modèle embarqué dans l'image). Si l'interface ne
répond pas, montrer la même requête sur http://localhost:8000/docs (`POST /api/v1/predict`). Ne pas passer sur une
vidéo : elle plafonne la note de démonstration.

## Questions probables et éléments de réponse

**Pourquoi ne pas utiliser un LLM pour décider ?** Un LLM seul peut inventer un article ou rendre un verdict différent
d'une exécution à l'autre. Les plafonds légaux (SMIG, 45 jours d'essai, 44 heures…) se vérifient mieux en code. Le LLM
local reste disponible, mais il est désactivé dans la configuration promue.

**Comment être sûr qu'il n'invente pas d'article ?** L'article cité vient toujours de la base de 1 896 articles,
jamais d'un texte généré. Si le meilleur score est sous 0,45, la réponse est `INDETERMINE`.

**Pourquoi le seuil de 0,45 ?** Quatre seuils ont été comparés dans MLflow (0,35, 0,45, 0,55, 0,75). Les clauses
juridiques obtiennent des scores d'au moins 0,93 et les textes hors sujet au plus 0,37 ; entre 0,35 et 0,55 rien ne
change, à 0,75 une clause bascule en `INDETERMINE` (E042). 0,45 a été promu.

**Votre score n'est-il pas optimiste ?** Oui, c'est notre première limite : les règles et le jeu de test ont été écrits
par la même équipe. Les réglages ont été faits sur la moitié *dev*, le score vient de la moitié *test*. La première
piste est un jeu rédigé à l'aveugle par une personne extérieure.

**Qu'est-ce que DVC et MLflow versionnent, sans entraînement ?** La configuration du moteur RAG (seuil, `top_k`,
usage du LLM, modèle d'embedding) et ses données : DVC suit les PDF sources et l'index, MLflow garde un run par essai
et le registre `lexiaudit-rag` porte l'alias `champion`. L'API lit la configuration promue via `MODEL_PATH`.

**Pourquoi l'image v3 est-elle plus grosse que la v2 ?** Elle embarque le modèle d'embedding (environ 480 Mo) pour
démarrer sans Internet. Le gain de la v3 porte sur la reconstruction (3 s) et la sécurité : utilisateur non-root, et
seul l'environnement Python déjà installé est copié de l'étape `builder` vers l'image finale.

**Pourquoi l'arabe est-il moins bon ?** Les règles détectent mal les mots précédés de préfixes collés (« لل »). La
recherche, elle, retrouve le bon article : l'erreur est une abstention, pas un faux verdict.

**Que se passe-t-il si Ollama n'est pas lancé ?** Rien de bloquant : le moteur fonctionne sans LLM, c'est même le mode
mesuré et promu.

**Comment l'API est-elle protégée ?** Clés par rôle (4 rôles), refus de démarrer en production sans quatre clés
distinctes d'au moins 24 caractères, `.env` absent de Git et de l'image, CORS sans « * ».

**Comment avez-vous mesuré la progression ?** Avec `scripts/mesurer_version.py`, sur le même jeu test et sans LLM :
le MVP du 30 novembre (`7ff095d`), la version après l'abstention (`73b2a3e`) et la version finale (`7059fd8`).

# Dossier de lancement (semaine 1) – LexiAudit Maroc

Binôme : Imad Marzouk, Riyane Abdelkader Lotfi · Projet : LexiAudit Maroc, agent IA de pré-audit de conformité des contrats de travail · Coordinateur : Imad Marzouk · Projet du 16 novembre au 11 décembre 2026

## Mode d'emploi

La semaine 1 est décisive : sur un projet de 4 semaines, un cadrage flou ou des données indisponibles ne se rattrapent pas. Ce dossier permet à l'enseignant de valider, faire reprendre ou refuser le projet sous 48 heures.

Le dossier comporte quatre livrables. **L'équipe se les répartit : chaque membre rédige seul le ou les livrables dont il est responsable, puis un autre membre le relit.** Le nom du rédacteur et du relecteur figure en tête de chaque livrable ; c'est une preuve de contribution pour la note individuelle.

**Répartition selon la taille de l'équipe**

| Taille | Membre A | Membre B | Membre C | Membre D |
| :---- | :---- | :---- | :---- | :---- |
| 2 étudiants | 1\. Descriptif \+ 3\. Maquette | 2\. Dataset \+ 4\. Pipeline |  |  |
| 3 étudiants | 1\. Descriptif \+ 4\. Pipeline (consolidation) | 2\. Dataset | 3\. Maquette |  |
| 4 étudiants | 1\. Descriptif | 2\. Dataset | 3\. Maquette | 4\. Pipeline (consolidation) |

Le pipeline des tâches (livrable 4\) est consolidé par un seul membre, mais **chaque membre y ajoute lui-même ses propres tâches**.

**Notre répartition**

| Livrable | Rédacteur | Relecteur | Fichier dans le dépôt |
| :---- | :---- | :---- | :---- |
| 1\. Descriptif du projet | Imad Marzouk | Riyane abdelkader Lotfi | `docs/semaine1/1-descriptif.md` |
| 2\. Dataset | Riyane abdelkader Lotfi | Imad Marzouk | `docs/semaine1/2-dataset.md` \+ `data/sample/` |
| 3\. Maquette globale | Imad Marzouk | Riyane abdelkader Lotfi | `docs/semaine1/3-maquette.md` \+ `docs/semaine1/img/` |
| 4\. Pipeline des tâches | Riyane abdelkader Lotfi (consolidation) | Imad Marzouk | `docs/semaine1/4-pipeline.md` |

**Circuit GitHub**

1. Le coordinateur crée le dossier `docs/semaine1/` avec un `README.md` qui reprend le tableau « Notre répartition ».  
2. Chaque rédacteur copie la section de son livrable dans le fichier indiqué, travaille sur sa propre branche (`semaine1/dataset`, par exemple) et ouvre une pull request.  
3. Le relecteur vérifie les critères d'acceptation du livrable, commente dans la pull request, puis l'approuve.  
4. Une pull request n'est fusionnée qu'après approbation. Les quatre livrables sont fusionnés sur la branche principale avant la date limite.  
5. Le coordinateur pose l'étiquette `semaine1-remis` sur le dernier commit et en informe l'enseignant.

Répartition retenue : modèle « 2 étudiants » (membre A = Imad Marzouk, livrables 1 et 3 ; membre B = Riyane Lotfi, livrables 2 et 4).

## Livrable 1 : descriptif du projet mis à jour

Rédacteur : Imad Marzouk   Relecteur : Riyane Lotfi   Fichier : `docs/semaine1/1-descriptif.md`

### 1.1 Contexte et problème

Au Maroc, les TPE et PME rédigent ou reprennent elles-mêmes leurs contrats de travail et leurs clauses sur les données personnelles des salariés. Faire relire chaque contrat par un avocat coûte cher et prend plusieurs jours ; beaucoup de contrats sont donc signés sans vérification. Les erreurs courantes (période d'essai trop longue, CDD sans motif autorisé, durée du travail ou congés non conformes, traitement des données sans consentement) exposent l'employeur à des litiges ou à une sanction de la CNDP. Les assistants IA généralistes, eux, confondent souvent droit français et droit marocain et ne citent pas leurs sources.

### 1.2 Objectif

Permettre à un responsable RH de déposer un contrat de travail et d'obtenir en moins de 2 minutes la liste de ses clauses non conformes, chacune justifiée par l'article de loi marocain cité mot pour mot.

### 1.3 Utilisateurs cibles et scénario d'usage principal

**Utilisateurs** : responsable RH ou gérant de TPE/PME, juriste d'entreprise qui veut un pré-audit avant sa propre relecture.

**Scénario principal** (recrutement d'un nouveau salarié) :

1. Le responsable RH ouvre l'application et dépose le contrat de travail (PDF texte ou Word).
2. L'agent extrait le texte, le découpe en clauses et les affiche ; l'utilisateur corrige au besoin la catégorie du salarié (cadre, employé, ouvrier) et le type de contrat (CDI, CDD).
3. Il lance l'audit. Pour chaque clause, l'agent cherche les articles applicables du Code du travail et de la loi 09-08, puis rend un verdict : conforme, à vérifier ou non conforme.
4. Il consulte le rapport : score global, clauses classées par couleur, article cité et correction proposée.
5. Il télécharge le rapport (JSON) pour le transmettre à son conseil ou corriger le contrat.

### 1.4 Fonctionnalités du MVP (binôme : 3 fonctionnalités)

| N° | Fonctionnalité | Ce que l'utilisateur voit ou obtient | Priorité |
| :---- | :---- | :---- | :---- |
| F1 | Import et découpage du contrat | Après dépôt d'un PDF texte ou d'un Word, la liste numérotée des clauses du contrat, avec le type de contrat et la catégorie du salarié détectés | Indispensable |
| F2 | Audit de conformité avec citations (RAG) | Pour chaque clause : verdict (conforme / à vérifier / non conforme), article de loi applicable avec son texte officiel cité, explication en 2-3 phrases et correction proposée | Indispensable |
| F3 | Rapport de risque | Un score global sur 100, un code couleur vert / orange / rouge par clause, un tri par gravité et l'export du rapport en JSON | Souhaitable |

### 1.5 Services et composants techniques

| Service ou composant | Rôle dans le projet | Technologie choisie | Pourquoi ce choix |
| :---- | :---- | :---- | :---- |
| Modèle (LLM ou ML) | Comparer une clause aux articles retrouvés et rédiger le verdict structuré | GPT-4o-mini (API OpenAI) ; embeddings `text-embedding-3-small` | Bon rapport qualité/coût sur le français juridique, sortie JSON fiable, moins de 0,01 $ par audit |
| Recherche ou mémoire (RAG, base vectorielle, SGBD) | Stocker les articles de loi découpés un par un et retrouver les plus proches d'une clause | ChromaDB (persistante, locale) | Open source, sans serveur à gérer, filtrage par métadonnées (pilier, numéro d'article) |
| Outils appelés par l'agent | `search_articles(texte, pilier)` : recherche vectorielle ; `get_article(id)` : texte exact d'un article ; `check_duree(...)` : contrôle chiffré des durées (essai, heures, congés) | Outils LangChain en Python | Les contrôles chiffrés en code évitent qu'un calcul soit laissé au LLM ; la citation vient toujours de la base, jamais du LLM |
| Orchestration | Enchaîner extraction, recherche, appel au LLM et validation de la sortie | LangChain + Pydantic | Chaîne RAG modulaire ; Pydantic rejette toute réponse mal formée ou sans article cité |
| Extraction des documents | Lire le contrat et découper les clauses ; lire les textes de loi officiels | PyMuPDF, python-docx, expressions régulières | Rapides, sans service externe ; les contrats en PDF texte et Word couvrent le scénario principal |
| API | Exposer l'import (`POST /contracts`), l'audit (`POST /audit`) et l'état (`GET /health`) | FastAPI | Imposé par le cours ; documentation OpenAPI automatique, validation par Pydantic |
| Interface | Les 3 écrans : import, clauses et audit, rapport | Streamlit | Interface web en Python, rapide à construire en binôme |
| Conteneur et intégration continue | Lancer API + interface d'une seule commande ; tests et lint à chaque push | Docker (docker compose), GitHub Actions | Imposé par le cours ; les tests de CI utilisent des réponses LLM simulées pour ne rien coûter |

### 1.6 Hors périmètre

- Contrats scannés (OCR) : seuls les PDF texte et les fichiers Word sont acceptés.
- Questions en arabe ou en darija, et corpus en arabe : l'agent travaille en français.
- Autres textes que le Code du travail (loi 65-99) et la loi 09-08 : Dahir des obligations et contrats, conventions collectives, textes sectoriels (l'agent répond « hors du corpus » au lieu d'inventer).
- Conseil juridique engageant la responsabilité : le rapport porte la mention « pré-audit, à faire valider par un professionnel ».
- Rédaction automatique d'un contrat complet, gestion des litiges.
- Comptes utilisateurs et conservation des contrats : le fichier est supprimé après l'analyse.

### 1.7 Écart avec la fiche de cadrage

| Fiche de cadrage | Version du projet | Raison |
| :---- | :---- | :---- |
| 4 fonctionnalités (extraction multimodale, audit RAG, scoring, assistance bilingue) | 3 fonctionnalités (F1 à F3) | Le dossier impose 2 à 3 fonctionnalités pour un binôme |
| Extraction des PDF scannés par OCR | Retirée (PDF texte et Word seulement) | L'OCR d'un document juridique demande un réglage long ; non indispensable au scénario principal |
| Assistance bilingue français / arabe / darija | Retirée | L'alignement des versions FR et AR article par article ne tient pas en 4 semaines ; pourra être ajouté après le cours |
| 3 piliers : Code du travail, loi 09-08, D.O.C. | 2 piliers : Code du travail et loi 09-08 | Ce sont les deux textes qui portent les règles vérifiées par le jeu de test ; le D.O.C. compte plus de 1 000 articles peu utiles pour un contrat de travail |
| Calendrier du 26/10 au 20/12 | 4 semaines, du 16/11 au 11/12 | Aligné sur le calendrier du dossier de lancement |
| Questions de suivi sur l'audit (mémoire de conversation) | Retirée du MVP | Priorité au rapport ; une clause peut être réauditée individuellement |
| Ajouté : outil de contrôle chiffré `check_duree` | — | Les règles chiffrées (durées d'essai, 44 h, congés) sont vérifiées en code pour fiabiliser le verdict |

### Critères d'acceptation (vérifiés par le relecteur)

- [ ] Le problème et l'utilisateur sont compréhensibles sans le catalogue.
- [ ] Le nombre de fonctionnalités correspond à la taille de l'équipe.
- [ ] Chaque fonctionnalité est démontrable (pas de formulation vague comme « améliorer »).
- [ ] Chaque composant technique a une justification d'une ligne.
- [ ] Le hors périmètre est rempli.

## Livrable 2 : dataset

Rédacteur : Riyane abdelkader Lotfi   Relecteur : Imad Marzouk   Fichiers : `docs/semaine1/2-dataset.md` + `data/sample/`

Le projet utilise deux jeux de données :

- **le corpus juridique** (base de connaissances du RAG) : les articles du Code du travail et de la loi 09-08, extraits des textes officiels ;
- **les contrats de test** : des contrats de travail fictifs rédigés par l'équipe, avec des non-conformités volontaires, qui servent d'entrées à l'agent et de jeu de test.

### 2.1 Description

| Rubrique | Réponse |
| :---- | :---- |
| Nom et source (lien) | **Corpus** `legal_corpus_maroc.json`, construit à partir des PDF officiels du portail Adala (ministère de la Justice) : [Code du travail, loi 65-99](https://adala.justice.gov.ma/api/uploads/2024/04/30/code%20du%20travail-1714463246806.pdf) et [loi 09-08](https://adala.justice.gov.ma/api/uploads/2024/04/30/Protection%20des%20personnes%20physiques-1714464099884.pdf). **Contrats** : `data/sample/contrats/*.pdf`, rédigés par l'équipe. |
| Producteur ou propriétaire | Textes : Royaume du Maroc (Bulletin officiel), diffusés par le ministère de la Justice (Adala). Contrats fictifs : l'équipe. |
| Volume | Corpus : environ 650 articles (589 pour le Code du travail, 67 pour la loi 09-08), 2 PDF sources d'environ 150 pages au total, JSON final < 2 Mo. Contrats : 3 contrats fictifs de 1 à 2 pages (plus une version Word du contrat A), contenant les 20 clauses du jeu de test. |
| Format et structure | Corpus en JSON, un objet par article : `canonical_id` (ex. `MAR-SOC-L65-99-ART-014`), `pillar` (`SOCIAL` ou `NUMERIQUE`), `law` (`65-99` ou `09-08`), `article_number`, `title` (livre / titre / chapitre), `content_fr`, `is_public_order`, `source_url`, `source_version`. Contrats en PDF texte (et une version Word pour tester F1). |
| Langue et période couverte | Français. Code du travail : version consolidée publiée sur Adala (à jour au 26 octobre 2011 d'après le document) ; loi 09-08 du 18 février 2009. Les modifications postérieures sont listées dans 2.2. |
| Licence et droits d'usage | Textes législatifs et réglementaires officiels : non protégés par le droit d'auteur au Maroc (loi n° 2-00), réutilisation libre en citant la source. Contrats fictifs : créés par l'équipe, libres. |
| Données personnelles ou sensibles, et traitement prévu | Aucune dans le corpus. Les contrats de test sont entièrement fictifs (« Société Fictive Alpha SARL », « Salarié A »). En démonstration, aucun contrat réel n'est utilisé ; l'application supprime le fichier déposé après l'analyse et ne journalise pas le texte des clauses. |
| Emplacement des données complètes | PDF sources : liens Adala ci-dessus (non versionnés). Corpus complet : régénéré par `python scripts/extract_articles.py` dans `data/corpus/` (dans le `.gitignore`), et publié comme fichier joint à la release GitHub `corpus-v1`. Échantillon versionné : `data/sample/`. |

**Contenu de `data/sample/`**

| Fichier | Contenu |
| :---- | :---- |
| `corpus_code_travail.json`, `corpus_loi_09_08.json` | Articles 1 à 60 du Code du travail et 1 à 15 de la loi 09-08, produits par `scripts/extract_articles.py` (commande dans `data/sample/README.md`) |
| `contrats/contrat_A_cadre_CDI.pdf` et `.docx` | Contrat fictif d'un cadre en CDI (période d'essai, durée du travail, congés), en PDF et en Word |
| `contrats/contrat_B_employe_CDD.pdf` | Contrat fictif d'un employé en CDD (motif du CDD, essai) |
| `contrats/contrat_C_donnees.pdf` | Contrat fictif d'un ouvrier avec clause sur les données personnelles (loi 09-08) |
| `jeu_test.csv` | Les 20 cas du jeu de test (clause, verdict attendu, article attendu) |
| `README.md` | Origine des fichiers et commande de régénération |

### 2.2 Qualité constatée sur l'échantillon

- **Bruit de mise en page** dans les PDF officiels : en-têtes et pieds de page répétés (« Version consolidée en date du… », numéros de page), notes de bas de page renvoyant aux textes modificatifs. Le script les retire par expressions régulières.
- **Découpage des articles** : la plupart commencent par « Article N » en début de ligne, mais certains numéros sont suivis de « bis » ou d'un tiret, et les titres de livre ou de chapitre s'intercalent entre deux articles. Le script les traite comme métadonnées `title`.
- **Mots coupés et ligatures** en fin de ligne (césure) : recollés au nettoyage.
- **Version du texte** : la version consolidée du Code du travail date de 2011. Les articles modifiés depuis doivent être repérés avant l'indexation ; ils seront marqués `source_version` et signalés dans le rapport.
- **Déséquilibre** : le Code du travail compte environ 9 fois plus d'articles que la loi 09-08. Pour qu'une clause « données » ne soit pas noyée sous des articles du Code du travail, la recherche filtre d'abord par pilier.
- **Pas de doublons ni de valeurs manquantes** attendus ; le script vérifie que les numéros d'articles se suivent et liste les trous.
- **`is_public_order`** : n'existe pas dans le texte source. Il est renseigné à la main pour les articles utilisés par le jeu de test (impératifs : 13, 14, 16, 184, 231, 356…) et laissé à `null` ailleurs.

### 2.3 Justification

| Fonctionnalité | Données utilisées | En quoi elles suffisent |
| :---- | :---- | :---- |
| F1 Import et découpage | Contrats fictifs PDF et Word | Ils reproduisent la structure d'un vrai contrat (articles numérotés, préambule, signatures) et permettent de vérifier le découpage clause par clause. |
| F2 Audit avec citations | Corpus juridique JSON indexé dans ChromaDB | Chaque règle vérifiée (essai, CDD, durée du travail, congés, consentement, information, transfert des données) est un article du corpus : l'agent peut toujours citer le texte officiel exact. |
| F3 Rapport de risque | Verdicts de F2 + champ `is_public_order` | La gravité vient du verdict et du caractère impératif de l'article violé : c'est tout ce qu'il faut pour le score et les couleurs. |

### 2.4 Alternative de repli

- **Si le PDF Adala devient inaccessible ou mal extractible** : la copie officielle du Code du travail diffusée par la [CNCLT](https://cnclt.justice.gov.ma/wp-content/uploads/2023/06/Maroc-Code-travail-1.pdf) (ministère de la Justice) et, pour la loi 09-08, la [version publiée par la CNDP](https://www.cndp.ma). En dernier recours, saisie manuelle des 30 articles utilisés par le jeu de test depuis le Bulletin officiel.
- **Ce que l'on perd** : avec la saisie manuelle, l'agent ne couvre plus que les règles testées ; toute clause sur un autre sujet ressort en « hors du corpus ». La démonstration reste possible.

### 2.5 Jeu de test

- **Taille** : 20 cas (`data/sample/jeu_test.csv`), répartis sur les 3 contrats fictifs : 12 clauses non conformes, 7 clauses conformes (pour mesurer les fausses alertes) et 1 clause « à vérifier » (salaire comparé au SMIG, dont le montant n'est pas dans le corpus : l'agent doit le dire au lieu d'inventer un chiffre).
- **Origine** : clauses rédigées par l'équipe, chacune construite à partir d'un article précis.
- **Réponses attendues** : verdict et article attendu rédigés par Riyane Lotfi, relus par Imad Marzouk sur le texte officiel.
- **Mesures** :
  - taux de détection des non-conformités (rappel), objectif ≥ 90 % ;
  - taux de fausses alertes sur les clauses conformes, objectif ≤ 1 cas sur 7 ;
  - exactitude de l'article cité, objectif ≥ 85 % ;
  - temps d'audit d'un contrat, objectif < 2 minutes.
- **État** : les 20 cas sont rédigés et présents dans les contrats A, B et C. En semaine 2, l'équipe ajoute 5 cas plus difficiles (clauses reformulées, renvois entre clauses) si le premier score dépasse 90 %.

### Critères d'acceptation (vérifiés par le relecteur)

- [ ] L'échantillon est dans `data/sample/` et s'ouvre sans erreur.
- [ ] La licence autorise l'usage dans un projet de cours.
- [ ] Les données personnelles éventuelles sont anonymisées ou remplacées par des données fictives.
- [ ] Chaque fonctionnalité du MVP est couverte par la justification.
- [ ] L'alternative de repli est réellement accessible (lien vérifié).
- [ ] Le jeu de test est défini, même partiellement rédigé.

## Livrable 3 : maquette globale

Rédacteur : Imad Marzouk   Relecteur : Riyane Lotfi   Fichiers : `docs/semaine1/3-maquette.md` + `docs/semaine1/img/`

### 3.1 Schéma d'architecture

```mermaid
flowchart LR
    U[Responsable RH] -->|dépose un contrat| UI[Interface Streamlit]
    UI -->|PDF ou Word| API1[API FastAPI<br/>POST /contracts]
    API1 --> EXT[Extracteur<br/>PyMuPDF / python-docx]
    EXT -->|clauses numérotées<br/>type de contrat, catégorie| UI
    UI -->|clauses validées| API2[API FastAPI<br/>POST /audit]
    API2 --> AG[Agent d'audit<br/>LangChain]
    AG -->|search_articles| VDB[(ChromaDB<br/>articles 65-99 et 09-08)]
    AG -->|get_article| VDB
    AG -->|check_duree| CHK[Contrôles chiffrés<br/>essai, 44 h, congés]
    AG -->|clause + articles retrouvés| LLM[GPT-4o-mini]
    LLM -->|verdict JSON| VAL[Validation Pydantic]
    VAL --> SC[Calcul du score<br/>et des couleurs]
    SC -->|rapport JSON| API2
    API2 --> UI
    PDF[PDF officiels<br/>Adala] --> ING[Ingestion<br/>extract_articles.py]
    ING -->|articles JSON + embeddings| VDB
    CI[GitHub Actions<br/>lint + pytest] -.->|construit| DOCK[Docker compose<br/>conteneurs API + interface]
    DOCK -.-> UI
    DOCK -.-> API1
```

Parcours d'une requête : le contrat part de l'interface vers `POST /contracts`, revient découpé en clauses ; l'utilisateur lance l'audit, `POST /audit` confie chaque clause à l'agent, qui cherche les articles dans ChromaDB, fait les contrôles chiffrés, interroge le LLM, valide la réponse, calcule le score et renvoie le rapport à l'interface.

### 3.2 Légende du schéma

| Composant | Rôle | Fonctionnalité |
| :---- | :---- | :---- |
| Interface Streamlit | 3 écrans : import, clauses et audit, rapport | F1, F2, F3 |
| API `POST /contracts` | Reçoit le fichier, renvoie les clauses | F1 |
| Extracteur (PyMuPDF, python-docx) | Lit le PDF ou le Word, découpe en clauses, détecte CDI/CDD et catégorie | F1 |
| API `POST /audit` | Lance l'audit des clauses, renvoie le rapport | F2, F3 |
| Agent d'audit (LangChain) | Choisit le pilier, appelle les outils et le LLM pour chaque clause | F2 |
| ChromaDB | Articles de loi indexés avec métadonnées (loi, numéro, pilier) | F2 |
| Contrôles chiffrés (`check_duree`) | Compare les durées de la clause aux plafonds légaux | F2 |
| GPT-4o-mini | Rédige verdict, explication et correction à partir des articles fournis | F2 |
| Validation Pydantic | Rejette une réponse sans article cité ou mal formée (verdict « à vérifier ») | F2 |
| Calcul du score | Score sur 100 et couleur par clause selon verdict et caractère impératif | F3 |
| Ingestion (`extract_articles.py`) | Transforme les PDF officiels en JSON puis en vecteurs (hors ligne) | F2 |
| Docker compose et GitHub Actions | Lancent l'API et l'interface ensemble ; testent et construisent l'image à chaque push | F1 à F3 (déploiement) |

### 3.3 Maquette des écrans

| Écran | Image | Fonctionnalités affichées | Action principale de l'utilisateur |
| :---- | :---- | :---- | :---- |
| 1. Import | `img/ecran1-import.png` | F1 | Déposer le contrat, confirmer type et catégorie |
| 2. Clauses et audit | `img/ecran2-clauses-audit.png` | F1, F2 | Lancer l'audit, ouvrir une clause pour voir l'article cité et la correction |
| 3. Rapport | `img/ecran3-rapport.png` | F3 | Lire le score, trier par gravité, télécharger le rapport JSON |

![Écran 1 – Import](docs/semaine1/img/ecran1-import.png)

![Écran 2 – Clauses et audit](docs/semaine1/img/ecran2-clauses-audit.png)

![Écran 3 – Rapport](docs/semaine1/img/ecran3-rapport.png)

### 3.4 Parcours utilisateur

Écran 1 (Import) → dépose `contrat_A_cadre_CDI.pdf`, vérifie « CDI / Cadre », clique « Découper en clauses » → Écran 2 (Clauses et audit) → clique « Lancer l'audit », ouvre la clause 2 (période d'essai) et lit l'article 14 cité → clique « Voir le rapport » → Écran 3 (Rapport) → lit le score 38/100, trie par gravité, télécharge le rapport JSON.

### Critères d'acceptation (vérifiés par le relecteur)

- [ ] Chaque composant du livrable 1 apparaît dans le schéma, et inversement.
- [ ] Le parcours d'une requête se suit de bout en bout sur le schéma.
- [ ] Chaque fonctionnalité du MVP est visible sur au moins un écran.
- [ ] Le schéma s'affiche correctement sur GitHub (Mermaid valide ou image présente).
- [ ] Pour une équipe de 4 : sans objet (binôme).

## Livrable 4 : pipeline des tâches prévues

Consolidateur : Riyane Lotfi   Relecteur : Imad Marzouk   Fichier : `docs/semaine1/4-pipeline.md`

Semaines : S1 du 16 au 20 novembre, S2 du 23 au 27 novembre, S3 du 30 novembre au 4 décembre, S4 du 7 au 11 décembre 2026. Imad = Imad Marzouk, Riyane = Riyane Lotfi.

### 4.1 Liste des tâches

| ID | Tâche | Fonctionnalité | Responsable | Dépend de | Semaine | Durée | Terminée quand ? (critère vérifiable) |
| :---- | :---- | :---- | :---- | :---- | :---- | :---- | :---- |
| T1 | Initialiser le dépôt : structure, `requirements.txt`, `.gitignore`, `.env.example`, `docs/semaine1/README.md` | — | Imad | — | 1 | 1 j | `pip install -r requirements.txt` passe sur les deux postes ; README de répartition sur `main` |
| T2 | Extraire le Code du travail (PDF Adala) en JSON avec `extract_articles.py` et nettoyer | F2 | Riyane | T1 | 1 | 2 j | JSON valide de plus de 550 articles ; articles 13, 14, 16, 184, 231, 356 présents et relus |
| T3 | Extraire la loi 09-08 en JSON et déposer l'échantillon `data/sample/corpus_*.json` | F2 | Riyane | T2 | 1 | 1 j | Les 67 articles extraits ; échantillon (art. 1-60 et 1-15) dans `data/sample/`, < 10 Mo |
| T4 | Relire les 20 cas du jeu de test sur le texte officiel ; renseigner `is_public_order` | Test | Riyane | T2 | 1 | 1 j | Chaque `article_attendu` de `jeu_test.csv` vérifié et signé par les deux membres |
| T5 | Prototype en script : lecture PDF/Word et découpage en clauses, détection CDI/CDD et catégorie | F1 | Imad | T1 | 1 | 2 j | Sur les 3 contrats fictifs, 21 clauses sur 21 découpées et type/catégorie corrects |
| T6 | Schéma d'architecture et maquettes des 3 écrans | F1-F3 | Imad | — | 1 | 1 j | `3-maquette.md` affiché sur GitHub avec le Mermaid et les 3 images |
| T7 | Indexer les articles dans ChromaDB (embeddings, métadonnées loi/numéro/pilier) | F2 | Imad | T3 | 2 | 1 j | La requête « durée de la période d'essai d'un cadre » renvoie l'art. 14 dans les 3 premiers résultats |
| T8 | Outils de l'agent `search_articles`, `get_article` + tests unitaires | F2 | Imad | T7 | 2 | 1 j | `pytest tests/test_tools.py` vert ; filtrage par pilier vérifié |
| T9 | Chaîne d'audit LangChain : prompt, appel GPT-4o-mini, sortie Pydantic (verdict, article, citation, correction) | F2 | Riyane | T8 | 2 | 2 j | Les 7 clauses du contrat A reçoivent un verdict valide ; aucune citation absente de la base |
| T10 | Script d'évaluation sur le jeu de test (rappel, fausses alertes, article exact, temps) | Test | Riyane | T4 | 2 | 1 j | `python scripts/evaluate.py` produit un tableau des 4 mesures (avec un agent factice) |
| T11 | API FastAPI : `POST /contracts`, `POST /audit`, `GET /health` | F1, F2 | Imad | T5, T8 | 2 | 2 j | Un `curl` qui envoie le contrat A renvoie les clauses puis le rapport JSON ; docs OpenAPI à `/docs` |
| T12 | Première mesure sur les 20 cas et liste des erreurs | Test | Riyane | T9, T10 | 2 | 1 j | Résultats commités dans `docs/resultats/semaine2.md` |
| T13 | Calcul du score sur 100 et des couleurs par clause | F3 | Riyane | T9 | 3 | 1 j | Tests unitaires : score identique sur 3 rapports de référence |
| T14 | Outil `check_duree` (essai, 44 h, congés) branché dans l'agent | F2 | Riyane | T9 | 3 | 2 j | Les cas A1, A2, A5, A6, B2, C1 détectés à chaque exécution (5 exécutions) |
| T15 | Interface Streamlit : écrans 1 (import) et 2 (clauses et audit) | F1, F2 | Imad | T11 | 3 | 2 j | Parcours dépôt → audit faisable sur les 3 contrats sans erreur |
| T16 | Interface Streamlit : écran 3 (rapport, tri, export JSON) | F3 | Imad | T13, T15 | 3 | 1 j | Le JSON téléchargé est identique à celui de l'API |
| T17 | Dockerfile et `docker compose` (API + interface) | — | Imad | T11 | 3 | 1 j | `docker compose up` lance l'application sur une machine neuve |
| T18 | GitHub Actions : ruff + pytest (LLM simulé) + construction de l'image | — | Riyane | T10 | 3 | 1 j | Badge CI vert sur `main` |
| T19 | Évaluation finale sur les 20 cas et tableau des résultats | Test | Riyane | T14, T16 | 4 | 2 j | `docs/resultats/final.md` : 4 mesures comparées aux objectifs |
| T20 | Tests de bout en bout et corrections | F1-F3 | Imad | T16, T17 | 4 | 2 j | Test e2e (contrat A → rapport) vert en CI |
| T21 | Déploiement de démonstration et README utilisateur | — | Imad | T20 | 4 | 1 j | URL de démonstration accessible ; README avec captures |
| T22 | Rapport final et support de soutenance (chacun ses parties) | — | Les deux | T19, T20 | 4 | 1 j chacun | Code gelé (étiquette `v1.0`) ; support remis |

### 4.2 Jalons hebdomadaires

| Semaine | Jalon démontrable | Tâches qui y mènent |
| :---- | :---- | :---- |
| 1 | Dossier de lancement fusionné, prototype en script (découpage des contrats + corpus JSON) | T1, T2, T3, T4, T5, T6 |
| 2 | Agent exposé par l'API, premiers tests sur les 20 cas | T7, T8, T9, T10, T11, T12 |
| 3 | MVP complet (F1-F3 dans Streamlit), Docker et CI au vert | T13, T14, T15, T16, T17, T18 |
| 4 | Résultats mesurés, code gelé, soutenance | T19, T20, T21, T22 |

### 4.3 Vue chronologique

```mermaid
gantt
    dateFormat YYYY-MM-DD
    title LexiAudit Maroc – pipeline du projet
    excludes weekends
    section Semaine 1
    T1 Dépôt et environnement (Imad)        :t1, 2026-11-16, 1d
    T5 Découpage des contrats (Imad)        :t5, 2026-11-17, 2d
    T6 Maquettes et schéma (Imad)           :t6, 2026-11-19, 1d
    T2 Extraction Code du travail (Riyane)  :t2, 2026-11-17, 2d
    T3 Extraction loi 09-08 (Riyane)        :t3, 2026-11-19, 1d
    T4 Relecture jeu de test (Riyane)       :t4, 2026-11-20, 1d
    Remise du dossier                       :milestone, m1, 2026-11-20, 0d
    section Semaine 2
    T7 Indexation ChromaDB (Imad)           :t7, 2026-11-23, 1d
    T8 Outils de l'agent (Imad)             :t8, 2026-11-24, 1d
    T11 API FastAPI (Imad)                  :t11, 2026-11-25, 2d
    T10 Script d'évaluation (Riyane)        :t10, 2026-11-23, 1d
    T9 Chaîne d'audit (Riyane)              :t9, 2026-11-25, 2d
    T12 Première mesure (Riyane)            :t12, 2026-11-27, 1d
    section Semaine 3
    T15 Écrans 1 et 2 (Imad)                :t15, 2026-11-30, 2d
    T16 Écran 3 rapport (Imad)              :t16, 2026-12-02, 1d
    T17 Docker (Imad)                       :t17, 2026-12-03, 1d
    T13 Score et couleurs (Riyane)          :t13, 2026-11-30, 1d
    T14 Contrôles chiffrés (Riyane)         :t14, 2026-12-01, 2d
    T18 CI GitHub Actions (Riyane)          :t18, 2026-12-03, 1d
    MVP complet                             :milestone, m3, 2026-12-04, 0d
    section Semaine 4
    T20 Tests e2e et corrections (Imad)     :t20, 2026-12-07, 2d
    T21 Déploiement et README (Imad)        :t21, 2026-12-09, 1d
    T19 Évaluation finale (Riyane)          :t19, 2026-12-07, 2d
    T22 Rapport et soutenance (les deux)    :t22, 2026-12-10, 1d
    Soutenance                              :milestone, m4, 2026-12-11, 0d
```

### 4.4 Chemin critique et charge

- **Chemin critique** : T1 → T2 → T3 → T7 → T8 → T9 → T13 → T16 → T20 → T22. Un retard sur l'extraction du corpus (T2, T3) ou sur la chaîne d'audit (T9) décale directement la soutenance. Marge : les jours sans tâche (Imad : 20/11, 27/11, 4/12 ; Riyane : 16/11, 24/11, 4/12, 9/12) servent de tampon et à la rédaction des rapports hebdomadaires.
- **Charge par membre** : Imad Marzouk 16 jours (T1, T5, T6, T7, T8, T11, T15, T16, T17, T20, T21, T22) ; Riyane Lotfi 15 jours (T2, T3, T4, T9, T10, T12, T13, T14, T18, T19, T22). Écart : 1 jour.

### Critères d'acceptation (vérifiés par le relecteur)

- [ ] Aucune tâche ne dépasse 2 jours.
- [ ] Chaque fonctionnalité du MVP a au moins une tâche, et chaque tâche a un critère de fin vérifiable.
- [ ] Le MVP est complet au plus tard en fin de semaine 3.
- [ ] Chaque membre a saisi ses propres tâches ; l'écart de charge entre membres reste inférieur à 2 jours.
- [ ] Les tâches existent comme issues GitHub.

## Remise et décision de l'enseignant

**Checklist de remise (coordinateur)**

- [ ] `docs/semaine1/README.md` avec la répartition rédacteurs et relecteurs  
- [ ] Les quatre livrables fusionnés sur la branche principale, chacun par une pull request approuvée par son relecteur  
- [ ] Échantillon de données dans `data/sample/`  
- [ ] Schéma et écrans visibles sur GitHub  
- [ ] Issues GitHub créées pour les tâches du pipeline  
- [ ] Étiquette `semaine1-remis` posée et enseignant prévenu

**Décision de l'enseignant (sous 48 heures)**

Un seul critère bloquant suffit pour que le dossier soit à reprendre ; un dossier à reprendre est corrigé et remis sous 48 heures.

| Critère | Type | Respecté | Commentaire |
| :---- | :---- | :---- | :---- |
| Données accessibles et échantillon présent (L2) | Bloquant | ☐ |  |
| MVP réaliste en 4 semaines pour cette taille d'équipe (L1, L4) | Bloquant | ☐ |  |
| Livrables répartis, chacun avec un rédacteur et un relecteur distincts | Bloquant | ☐ |  |
| Licence et données personnelles traitées (L2) | Bloquant | ☐ |  |
| Architecture cohérente avec les fonctionnalités (L1, L3) | À améliorer | ☐ |  |
| Écrans couvrant tout le MVP (L3) | À améliorer | ☐ |  |
| Tâches courtes, critères de fin vérifiables, charge équilibrée (L4) | À améliorer | ☐ |  |
| Alternative de repli et jeu de test définis (L2) | À améliorer | ☐ |  |

**Décision** : ☐ Validé   ☐ À reprendre   ☐ Refusé (changement de sujet)

Date et visa : \_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_\_

**Lien avec l'évaluation.** Ce dossier sert de référence pour le critère P1 (respect du cadrage) et alimente P3 (jeu de test et indicateurs) et P7 (pipeline et suivi). La répartition et les pull requests de chaque membre comptent comme preuves pour le coefficient individuel.

# Fiche de cadrage du projet

**Cours** : Développement et déploiement d'applications intelligentes
**Projet d'agent IA en binôme**

> **Consignes générales**
> - Remplissez chaque section de ce document. Les consignes en italique indiquent ce qui est attendu.
> - Nommez le fichier selon la convention : `NomBinome_ProjetXX.md` (exemple : `Larhlimi-Benali_Projet07.md`).
> - Le document est à remettre avec le dataset (fichier CSV joint ou lien fonctionnel) et la maquette.
> - Les réponses courtes ou de type oui/non ne sont pas acceptées dans le questionnaire de la section 8.

---

## 1. Identification du binôme

*Indiquez les informations de chaque membre. Le groupe correspond à votre section de cours.*

| | Membre 1 | Membre 2 |
|---|---|---|
| Nom |Lotfi | Marzouk|
| Prénom |Riyane Abdelkader |Imad|
| Adresse courriel | | |
| Groupe / Section | | |

---

## 2. Projet choisi

*Reportez le numéro et l'intitulé exact du projet tel qu'il apparaît dans la liste des 40 projets (`projets-agents-ia.md`).*

- **Numéro du projet** :
- **Intitulé du projet** :LexiAudit Maroc : Agent IA d'audit de conformité juridique
- **Type** :☐ Informatique (1 à 20)  ☐ Industriel (21 à 40)
- **Catégorie** (ex. : Sécurité, Génie logiciel, Maintenance industrielle) :LegalTech / Intelligence Artificielle / Conformité

---

## 3. Descriptif proposé

*Entre 150 et 300 mots. Décrivez le problème à résoudre, les utilisateurs cibles, les fonctionnalités principales de l'agent et le périmètre retenu pour le cours. Soyez précis sur ce qui sera réalisé et sur ce qui ne le sera pas.*

**Problème à résoudre**

Au Maroc, les TPE et PME font face à une complexité législative croissante. Le recours systématique à un cabinet d'avocats pour auditer des contrats de travail ou des conventions de données est onéreux et lent. Les solutions d'IA génératives classiques (comme ChatGPT) souffrent d'hallucinations juridiques et mélangent souvent le droit français et marocain, rendant leurs conseils risqués.

**Utilisateurs cibles**

Responsables RH, gérants de petites entreprises, entrepreneurs et juristes d'entreprise cherchant à accélérer leur pré-audit de conformité.

**Fonctionnalités principales de l'agent**

1.Extraction Multimodale : Lecture et analyse de contrats aux formats PDF (natifs ou scannés via OCR) et Word.

2.Audit RAG (Retrieval-Augmented Generation) : Comparaison systématique des clauses contractuelles avec les sources officielles du SGG (Code du Travail, Loi 09-08, D.O.C).

3.Scoring de Risque : Classification visuelle des non-conformités (Vert/Orange/Rouge) avec calcul d'un score de fiabilité global.

4.Assistance Bilingue : Capacité d'interroger le système en français ou en arabe pour obtenir des justifications légales sourcées.

**Périmètre retenu pour le cours**

| Inclus dans le projet | Exclu du projet (hors périmètre) |
|---|---|
|Pipeline RAG complet sur 3 piliers de lois marocaines. |Conseils juridiques engageant la responsabilité légale. |
|Interface Web interactive (Streamlit). |Rédaction automatique de contrats complets ex-nihilo. |
|Détection des clauses abusives et non-conformités SMIG/Période d'essai. |Gestion des litiges au tribunal ou procédures judiciaires. |

---

## 4. Dataset

*Indiquez le jeu de données que l'agent utilisera (documents, logs, tickets, mesures capteurs, etc.). Joignez le fichier CSV ou fournissez un lien fonctionnel. Si les données sont générées ou simulées, expliquez la méthode de génération.*

| Élément | Réponse |
|---|---|
| Nom du fichier CSV joint ou lien |legal_corpus_maroc.json |
| Source (site, organisme, génération propre) |Secrétariat Général du Gouvernement (SGG) / Portail Adala |
| Taille approximative (lignes, colonnes, Mo) |~600 articles structurés (Code du travail, 09-08, DOC) |
| Licence ou conditions d'utilisation |Domaine Public (Textes législatifs officiels) |
| Format des données (CSV, JSON, PDF, logs, images) |JSON (structuré par article_id, pilier, et bilingue FR/AR) |

**Description des colonnes ou champs principaux**

| Colonne / Champ | Type | Description | Exemple de valeur |
|---|---|---|---|
|canonical_id |String |Identifiant unique bilingue |MAR-SOC-L65-99-ART-014 |
|pillar|String |Domaine du droit concerné |SOCIAL ou NUMERIQUE |
|content_fr |text |Texte intégral de l'article en français |"La période d'essai est fixée à..." |
|is_public_order |boolean |Indique si la règle est impérative |True |

**Si les données sont générées ou simulées, décrivez la méthode :**

_(à compléter)_

---

## 5. Proposition de maquette

*Décrivez l'interface ou le flux d'interaction avec l'agent : écrans, entrées de l'utilisateur, sorties de l'agent. Joignez un schéma ou un lien vers une maquette (Figma, image, dessin scanné). Ajoutez également un schéma d'architecture simplifié de l'agent.*

### 5.1 Interface et flux d'interaction

**Type d'interface** : x☐ Application web  ☐ Interface en ligne de commande  ☐ API  ☐ Chatbot (Slack, Teams, etc.)  ☐ Tableau de bord  ☐ Autre :

**Écrans ou étapes principales**

| Écran / Étape | Ce que l'utilisateur fait (entrée) | Ce que l'agent renvoie (sortie) |
|---|---|---|
| 1.Importation |Télécharge un contrat (PDF/Word) |Confirmation de lecture et extraction du texte. |
| 2.Analyse |Sélectionne les piliers d'audit (ex: Travail + Données) |Barre de progression et recherche vectorielle. |
| 3.Rapport |Consulte le tableau de bord des résultats |Liste des clauses à risque, articles violés et corrections proposées. |

**Lien ou fichier de la maquette** :

### 5.2 Schéma d'architecture de l'agent

*Représentez les composants principaux : utilisateur, orchestrateur ou agent, LLM, outils appelés, base de données ou base vectorielle, sources de données. Vous pouvez utiliser un bloc Mermaid, un schéma ASCII ou une image.*

```mermaid
flowchart TD
    U[Utilisateur] --> A[Agent / Orchestrateur]
    A --> L[LLM]
    A --> T[Outils]
    A --> D[(Données / Base vectorielle)]
    A --> R[Réponse]
```

**Explication du schéma**

_(à compléter)_

---

## 6. Technologies et outils

*Complétez les deux tableaux. Chaque ligne doit comporter une justification courte du choix. Les deux volets (développement et déploiement) sont obligatoires.*

### 6.1 Développement

| Catégorie | Outil ou technologie choisi | Justification du choix |
|---|---|---|
| Langage de programmation |Python 3.11 |Standard pour l'IA et le traitement de données juridiques. |
| Framework d'agents (LangChain, LlamaIndex, CrewAI, AutoGen, etc.) |LangChain |Idéal pour orchestrer les chaînes RAG complexes et bilingues. |
| Modèle LLM (fournisseur et modèle) |GPT-4o-mini |Excellent rapport performance/coût pour l'analyse sémantique. |
| Base vectorielle (si RAG) |ChromaDB |Open-source, robuste et permet un filtrage par métadonnées. |
| Bibliothèques principales |PyMuPDF, Pydantic |Pour l'extraction PDF et la validation stricte des schémas JSON. |
| Outils de test | | |
| Gestion de version (Git, plateforme) | | |

### 6.2 Déploiement

| Catégorie | Outil ou technologie choisi | Justification du choix |
|---|---|---|
| Conteneurisation (Docker, etc.) |Docker |Garantit la portabilité de l'environnement IA. |
| Hébergement (cloud, serveur, local) |Streamlit Cloud / Azure |Facilité de déploiement pour les prototypes Web IA. |
| CI/CD |GitHub Actions |Automatisation des tests de non-régression sur le moteur RAG. |
| Monitoring et journalisation | | |
| Gestion des secrets et clés API | | |
| Exposition de l'application (API, interface web) | | |

---

## 7. Répartition des tâches et calendrier

*Indiquez qui fait quoi et les principales étapes jusqu'à la remise finale.*

| Étape | Responsable (Membre 1 / Membre 2 / Les deux) | Date de début | Date de fin | Livrable |
|---|---|---|---|---|
| Cadrage et choix des données |Les deux |26/10 |30/10 | Cette fiche |
| Préparation du dataset |Membre 1 |01/11 |07/11 |legal_corpus.json |
| Développement du moteur RAG |Membre 2 |08/11 |20/11 |Pipeline Python |
| Logique d'audit et Prompts |Membre 1 |21/11 |30/11 |auditor.py |
| Interface Streamlit |Membre 2 |01/12 |10/12 |App Web |
| Tests et Documentation |Les deux |11/12 |20/12 |Rapport final

---

## 8. Questionnaire de cadrage

*Répondez à chacune des 15 questions de façon détaillée (plusieurs phrases par réponse). Ces réponses serviront de base à l'évaluation de la compréhension du projet.*

### Compréhension du besoin

**Q1. Quel problème concret votre agent résout-il, et comment ce problème est-il traité aujourd'hui sans agent IA ?**

L'agent résout l'insécurité juridique des contrats pour les non-juristes au Maroc. Aujourd'hui, soit les entreprises paient des honoraires élevés pour une vérification humaine, soit elles signent des contrats sans vérification, s'exposant à des amendes (ex: CNDP) ou des licenciements annulés pour non-respect du Code du Travail.

**Q2. Qui est l'utilisateur final de votre agent, et comment interagit-il avec lui au quotidien ?**

L'utilisateur est un gestionnaire RH ou un chef d'entreprise. Au quotidien, il télécharge les nouveaux contrats de recrutement dans l'application pour obtenir un "feu vert" avant signature. Il peut aussi poser des questions en Darija pour clarifier un point précis du règlement intérieur.

**Q3. Quelle valeur ajoutée apporte l'agent par rapport à une solution classique (script, règles fixes, recherche manuelle) ?**

Un script classique ne peut pas comprendre la sémantique d'une clause reformulée. Notre agent IA comprend l'intention juridique et peut faire le lien entre une règle en arabe (source officielle) et un contrat rédigé en français, tout en expliquant le raisonnement juridique derrière chaque alerte.

### Raisonnement et comportement de l'agent

**Q4. Quelles sont les entrées de l'agent et quelles sorties produit-il ? Donnez un exemple complet d'interaction.**

Entrée : Un fichier PDF d'un contrat de travail. Sortie : Un JSON/Rapport indiquant par exemple : "Alerte Article 14 : Votre période d'essai est de 6 mois, or pour un employé non-cadre, elle ne peut excéder 1,5 mois. Risque : Clause réputée non écrite."

**Q5. Quelles décisions l'agent prend-il de façon autonome, et quels outils externes appelle-t-il pour y parvenir (recherche, base de données, exécution de code, API) ?**

L'agent décide quel pilier de loi est pertinent pour chaque clause. Il appelle une base vectorielle ChromaDB via une recherche de similarité pour extraire le contexte légal marocain et utilise l'API OpenAI pour synthétiser l'analyse de conformité.

**Q6. Quel type de mémoire votre agent utilise-t-il (contexte de conversation, mémoire à long terme, base vectorielle) et pourquoi ?**

Il utilise une base vectorielle (mémoire à long terme) pour stocker les 600+ articles de loi. Il utilise aussi une mémoire de contexte à court terme pour permettre à l'utilisateur de poser des questions de suivi sur les résultats de l'audit.

### Données

**Q7. Décrivez la qualité de vos données : valeurs manquantes, bruit, déséquilibre, biais potentiels. Quelles étapes de préparation sont prévues ?**

Les données brutes (PDF du SGG) contiennent du bruit (pieds de page, mentions administratives). La préparation inclut un nettoyage par Regex pour isoler le texte pur des articles et un alignement manuel pour garantir que les versions FR et AR correspondent parfaitement.


**Q8. Quelles sont les limites de votre dataset, et comment ces limites influencent-elles les résultats attendus de l'agent ?**

Le dataset est limité aux trois codes principaux (Travail, 09-08, DOC). Si un contrat concerne un secteur très spécifique (ex: Mines ou Maritime), l'IA signalera qu'elle n'a pas les informations suffisantes, évitant ainsi de faux diagnostics.

### Architecture et choix techniques

**Q9. Justifiez le choix de votre framework d'agents et de votre modèle LLM. Quelles alternatives avez-vous écartées et pourquoi ?**

LangChain est choisi pour sa modularité avec ChromaDB. Nous avons écarté les modèles 100% locaux (Llama-3) pour le prototype car GPT-4o-mini offre de meilleures performances sur les nuances subtiles du français juridique marocain tout en étant très rapide.

**Q10. Comment votre architecture gère-t-elle les erreurs (outil indisponible, réponse du LLM incohérente, données manquantes) ?**

Nous utilisons des schémas Pydantic pour valider les sorties du LLM. Si une réponse est mal formatée ou si le contexte RAG est vide, l'agent renvoie un message d'erreur standard "Audit impossible : Source légale non trouvée".

### Déploiement

**Q11. Décrivez l'environnement de déploiement cible. Comment un utilisateur accède-t-il à l'agent une fois déployé ?**

L'application sera déployée dans un conteneur Docker. L'utilisateur y accède via un navigateur web sur une URL sécurisée (HTTPS). L'interface Streamlit simplifie l'accès sans nécessiter d'installation locale.

**Q12. Quels sont les coûts d'exploitation attendus (appels au LLM, hébergement, stockage) et comment comptez-vous les maîtriser ? Que se passe-t-il si le nombre d'utilisateurs augmente ?**

Le coût principal est l'API OpenAI (~0.01$ par audit). En cas d'augmentation d'utilisateurs, nous implémenterons un cache pour les requêtes identiques et envisageons de basculer vers un modèle local (Mistral) hébergé sur un serveur privé pour réduire les coûts variables.

### Évaluation

**Q13. Quelles métriques utiliserez-vous pour évaluer votre agent (exactitude, pertinence des réponses, temps de réponse, taux de résolution) et quel est votre critère de réussite ?**

Nous utiliserons la "Fidélité au contexte" (Faithfulness) : l'IA cite-t-elle le bon article ? Notre critère de réussite est un taux de détection des erreurs critiques (période d'essai, SMIG) supérieur à 95% sur notre banc d'essai de 20 faux contrats.

**Q14. Quels tests prévoyez-vous (tests unitaires, scénarios de bout en bout, jeu de questions de référence) et comment seront-ils automatisés ?**

Tests unitaires sur le parser JSON et tests d'intégration avec Pytest pour vérifier que l'envoi d'un PDF produit bien un rapport. L'automatisation sera faite via GitHub Actions à chaque "push" de code.

### Risques

**Q15. Identifiez les principaux risques de votre projet (hallucinations, sécurité, fuite de données, éthique, dépendance aux API externes) et décrivez les mesures prévues pour chacun.**

Risque majeur : Hallucination d'un article de loi. Mesure : Le RAG force l'IA à afficher le texte original extrait de la base. Risque données : Fuite de contrats confidentiels. Mesure : Option de suppression immédiate des fichiers après analyse et chiffrement des échanges.

---

## 9. Liste de vérification avant de remettre

- [x] Le fichier est nommé selon la convention `NomBinome_ProjetXX.md`
- [x] Les informations des deux membres et le groupe sont renseignés
- [x] Le numéro et l'intitulé du projet correspondent exactement à la liste officielle
- [x] Le descriptif fait entre 150 et 300 mots et précise le périmètre
- [x] Le dataset est joint (CSV) ou le lien est fonctionnel, avec description des colonnes
- [x] La maquette est incluse (lien ou image) ainsi que le schéma d'architecture
- [x] Les deux tableaux de technologies (développement et déploiement) sont remplis avec justifications
- [x] La répartition des tâches et le calendrier sont complétés
- [x] Les 15 questions ont reçu une réponse détaillée
- [x] Le document a été relu par les deux membres du binôme

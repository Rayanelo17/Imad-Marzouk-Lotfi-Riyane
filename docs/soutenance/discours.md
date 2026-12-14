# Discours de la soutenance (12 minutes, puis 8 minutes de questions)

Texte à dire avec [LexiAudit_Maroc_soutenance.pptx](LexiAudit_Maroc_soutenance.pptx) (même contenu en
[PDF](LexiAudit_Maroc_soutenance.pdf)), 8 diapositives. Ne récitez pas mot pour mot : retenez les idées et les chiffres,
et gardez vos propres mots. Les passages entre crochets sont des actions, pas du texte à dire.

| Diapositive | Contenu | Qui | Minutage |
|---|---|---|---|
| 1 | Titre et problème | Imad, puis Riyane | 0:00 – 1:00 |
| 2 | Sommaire | Imad | 1:00 – 1:15 |
| 3 | Ce que fait LexiAudit : périmètre, écarts, architecture | Riyane, puis Imad | 1:15 – 3:15 |
| 4 | Démonstration en direct | Imad au clavier, Riyane commente | 3:15 – 8:15 |
| 5 | Résultats et progression L2 → L3 | Riyane | 8:15 – 9:45 |
| 6 | Déploiement et MLOps | Imad | 9:45 – 10:30 |
| 7 | Erreurs, limites et pistes | Riyane, puis Imad | 10:30 – 11:40 |
| 8 | Remerciements | Imad, puis Riyane | 11:40 – 12:00 |

---

## Diapositive 1 – Titre et problème · 0:00 – 1:00

**Imad :**
> Bonjour. Nous sommes Imad Marzouk et Riyane Lotfi, et nous vous présentons LexiAudit Maroc : un outil de pré-audit
> des contrats de travail. On lui donne les clauses d'un contrat, en français ou en arabe, et il indique celles qui ne
> respectent pas le droit marocain, en citant l'article de loi. Quand il n'est pas sûr, il le dit.

**Riyane :**
> Pourquoi ce projet ? Au Maroc, la plupart des TPE et des PME signent leurs contrats sans les faire relire : une
> relecture coûte cher et prend des jours. Or on retrouve toujours les mêmes erreurs : un essai trop long, un salaire
> sous le SMIG, des congés sous le minimum, des données personnelles traitées sans consentement. Et les assistants d'IA
> généralistes mélangent souvent droit français et droit marocain, voire inventent des articles.

## Diapositive 2 – Sommaire · Imad · 1:00 – 1:15

> Nous allons d'abord présenter ce que fait l'outil et comment il fonctionne, puis le montrer en direct. Riyane
> présentera ensuite les résultats mesurés, je présenterai le déploiement, et nous terminerons par un regard critique
> sur nos erreurs et nos limites.

## Diapositive 3 – Ce que fait LexiAudit · 1:15 – 3:15

**Riyane :**
> À droite, ce que nous livrons : un audit clause par clause avec l'article cité en français et en arabe, une
> abstention quand aucun texte ne correspond, un score de risque sur 100, et une API sécurisée avec une interface.
> À gauche, ce qui a changé depuis la fiche de cadrage. Nous avions prévu GPT-4o-mini : nous l'avons remplacé par une
> recherche locale et des règles chiffrées. Aucun contrat ne quitte la machine, et le même contrat donne toujours le même
> verdict. Nous traitons l'arabe standard, puisque les contrats marocains sont rédigés dans les deux langues. La lecture
> des scans est restée hors périmètre.

**Imad :**
> En haut, le parcours d'une requête. Les clauses arrivent à l'API avec une clé qui fixe les droits de l'utilisateur.
> Le moteur cherche les dix articles les plus proches parmi 1 896 articles officiels ; le modèle est multilingue, donc une
> clause arabe retrouve le bon article. Un re-classement juridique remonte l'article de référence du sujet. Si le meilleur
> score reste sous 0,45, le moteur s'abstient. Sinon, des règles écrites en code comparent la clause aux plafonds légaux.
> L'article cité vient toujours de notre base, jamais d'un texte généré.

## Diapositive 4 – Démonstration en direct · 3:15 – 8:15

**Imad :**
> Passons à la démonstration, en direct sur l'application conteneurisée.

[Terminal : `docker compose ps`, puis `python scripts/smoke_test.py --no-up`.]

> Les deux conteneurs sont sains, et le test de réception vérifie neuf points de l'extérieur : neuf sur neuf.

[Interface http://localhost:8501 : saisir la clé, cliquer sur « Salaire sous SMIG », lancer l'audit.]

**Riyane :**
> Premier cas : un salaire de 2 200 dirhams net. NON_CONFORME, article 356 : c'est sous le SMIG. Le contrôle est fait par
> une règle chiffrée, donc le résultat est le même à chaque exécution.

[Coller : « La période d'essai de l'employé est fixée à quatre mois. »]

> Deuxième cas : quatre mois d'essai pour un employé. L'outil convertit en 120 jours et compare au plafond de 45 jours de
> l'article 14 : NON_CONFORME. C'est exactement l'erreur que notre premier prototype laissait passer.

[Coller : « يتقاضى الأجير أجرا شهريا قدره 2000 درهم. »]

> Troisième cas, en arabe : un salaire de 2 000 dirhams. NON_CONFORME, article 356, avec le texte de l'article en arabe.

[Bouton « Clause Hors Sujet », ou coller : « La recette du tajine nécessite trois heures de cuisson à feu doux. »]

> Enfin, un texte qui n'a rien de juridique. Le meilleur score est d'environ 0,35, sous le seuil : INDETERMINE. Aucun
> article cité. Le moteur s'abstient au lieu d'inventer.

[Onglet http://localhost:8000/api/v1/health.]

**Imad :**
> La route de santé confirme que le service sert la configuration version 1, alias champion, celle promue dans MLflow.

*Si quelque chose casse :* « La pile fonctionne sans Internet ; je refais la même requête sur la documentation de
l'API », puis `POST /api/v1/predict` sur http://localhost:8000/docs. Ne jamais passer sur une vidéo.

## Diapositive 5 – Résultats et progression · Riyane · 8:15 – 9:45

> Pour mesurer, nous avons annoté 68 clauses avec le verdict et l'article attendus : 34 pour régler le moteur, 34 pour le
> noter, jamais vues pendant les réglages.
> Sur ces 34 clauses : un F1 de 0,96 pour une cible de 0,70. Et surtout zéro : aucune clause illégale déclarée conforme.
> C'est l'erreur la plus grave pour un outil d'audit. L'article exact est cité dans 92 % des cas, et l'outil s'abstient sur
> tous les textes hors sujet.
> Ce progrès est mesuré : nous avons rejoué trois versions sur le même jeu, avec le même script. Le prototype du
> 30 novembre faisait 0,58 et déclarait conformes 8 clauses illégales sur 17. L'étape suivante a appris à s'abstenir :
> plus d'erreur grave, mais 70 % de « je ne sais pas ». La version finale ajoute les règles chiffrées : 0,96, toujours
> sans erreur grave.

## Diapositive 6 – Déploiement et MLOps · Imad · 9:45 – 10:30

> Tout démarre en une commande. Nous avons comparé trois Dockerfile : après une modification du code, la reconstruction
> passe de 736 secondes à 3 secondes, en ordonnant les couches et en construisant en deux étapes. L'image tourne sans
> droits root et embarque le modèle, pour démarrer sans Internet.
> DVC versionne les données et l'index ; MLflow garde un essai par configuration et ne promeut la meilleure que si son
> score dépasse le minimum. La CI exécute 145 tests et bloque la fusion à la moindre clause illégale déclarée conforme.

## Diapositive 7 – Erreurs, limites et pistes · 10:30 – 11:40

**Riyane :**
> Chaque version nous a appris quelque chose. Le prototype trouvait le bon article mais ne comparait aucun chiffre.
> L'étape suivante était prudente mais peu utile. Dans la version mesurée, il restait trois erreurs, aucune grave : une
> clause arabe, à cause d'un préfixe collé, et deux articles voisins cités à la place du bon.

**Imad :**
> Nos limites : le score est optimiste, car les règles et le jeu de test ont été écrits par la même équipe ; l'arabe
> reste moins bien traité ; et hors des sujets couverts, l'outil s'abstient. Notre première piste est donc un jeu de test
> rédigé à l'aveugle par une personne extérieure, puis l'analyse de l'arabe, puis la lecture des scans.
> À retenir : un F1 de 0,96, aucune clause illégale déclarée conforme, et un pré-audit qui ne remplace pas un juriste.

## Diapositive 8 – Remerciements · 11:40 – 12:00

**Imad :**
> Nous remercions le professeur Larhlimi pour son encadrement tout au long du module, et vous, membres du jury, pour
> votre attention.

**Riyane :**
> Nous sommes prêts pour vos questions.

---

## Pendant les questions (8 minutes)

- Chacun doit répondre seul à au moins une question. Laissez l'autre finir, puis complétez si besoin, sans le couper.
- Répondez d'abord en une phrase, puis donnez un chiffre ou un exemple. Si vous ne savez pas, dites-le et dites comment
  vous le vérifieriez.
- Réponses courtes aux questions probables : voir la fin du [déroulé](deroule_soutenance.md).

Questions à préparer en priorité, selon qui a fait quoi :

| Imad (moteur, API, Docker) | Riyane (corpus, règles, évaluation) |
|---|---|
| Comment fonctionne la recherche multilingue ? | Comment avez-vous construit le jeu de 68 clauses ? |
| Pourquoi l'image v3 est-elle plus grosse que la v2 ? | Pourquoi le F1 a-t-il baissé à l'étape 1 ? |
| Comment l'API est-elle protégée ? | Pourquoi votre score est-il optimiste ? |
| Avez-vous utilisé un LLM ? (réponse : non, voir le déroulé) | Pourquoi l'arabe est-il moins bon ? |

Si le jury demande pourquoi l'erreur arabe E064 n'est pas corrigée : elle l'a été après la mesure (PR #8), avec les
nombres écrits en lettres. Mais comme cette erreur avait été vue sur le jeu test, le résultat honnête reste 0,96 ; seul
un nouveau jeu rédigé à l'aveugle permettrait de mesurer le gain.

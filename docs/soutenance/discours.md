# Discours de la soutenance (12 minutes, puis 8 minutes de questions)

Texte à dire, diapositive par diapositive, avec le minutage du [déroulé](deroule_soutenance.md). Il se lit à voix
haute en environ 7 minutes, auxquelles s'ajoutent les 5 minutes de démonstration. Ne le récitez pas mot pour mot :
apprenez les idées et les chiffres, et gardez vos propres mots. Les passages entre crochets sont des actions, pas du
texte à dire.

Répartition : **Imad** ouvre, présente l'architecture, fait la démonstration au clavier, le déploiement et les limites.
**Riyane** présente le problème, le périmètre, commente la démonstration, puis les résultats, la progression et les
erreurs. Adaptez si besoin, mais chacun doit parler et répondre seul à au moins une question.

---

## Diapositive 1 – Titre · Imad · 0:00 – 0:30

> Bonjour. Nous sommes Imad Marzouk et Riyane Lotfi, et nous vous présentons LexiAudit Maroc.
> C'est un outil de pré-audit des contrats de travail : on lui donne les clauses d'un contrat, en français ou en arabe,
> et il indique celles qui ne respectent pas le droit marocain, en citant à chaque fois l'article de loi applicable.
> Et quand il n'est pas sûr, il le dit, au lieu d'inventer une réponse.

## Diapositive 2 – Problème · Riyane · 0:30 – 1:30

> Pourquoi ce projet ? Au Maroc, la plupart des TPE et des PME signent leurs contrats de travail sans les faire relire
> par un juriste : une relecture coûte cher et prend plusieurs jours.
> Or on retrouve toujours les mêmes erreurs : une période d'essai trop longue, un salaire sous le SMIG, un repos ou des
> congés inférieurs au minimum légal, ou des données personnelles traitées sans consentement. Ces clauses sont nulles,
> et elles exposent l'employeur à des litiges.
> On pourrait demander à un assistant d'IA généraliste. Le problème, c'est qu'il mélange souvent droit français et droit
> marocain, et qu'il lui arrive de citer des articles qui n'existent pas.
> Notre réponse : un pré-audit en quelques secondes, où chaque verdict est justifié par un article marocain réel, et où
> l'outil préfère s'abstenir plutôt que d'inventer.

## Diapositive 3 – Périmètre et écarts · Riyane · 1:30 – 2:30

> Concrètement, LexiAudit fait quatre choses. Il audite des clauses : verdict, gravité, article cité en français et en
> arabe, explication et recommandation. Il s'abstient avec le verdict INDETERMINE quand aucun texte ne correspond assez.
> Il calcule un score de risque sur 100, vert, orange ou rouge. Et il est exposé par une API sécurisée, avec quatre rôles.
> Le projet a évolué depuis la fiche de cadrage. Nous avions prévu GPT-4o-mini. Nous l'avons remplacé par une recherche
> locale et des règles chiffrées, avec un modèle de langage local seulement facultatif. Trois raisons : aucun contrat ne
> quitte la machine, le même contrat donne toujours le même verdict, et notre intégration continue n'a besoin d'aucune
> clé d'API. Nous traitons aussi l'arabe standard, puisque les contrats marocains sont rédigés dans les deux langues.
> En revanche, la lecture des contrats scannés est restée hors périmètre.
> Le tout repose sur 1 896 articles officiels, tirés du portail Adala : le Code du travail, la loi 09-08 sur les données
> personnelles et le Dahir des obligations et contrats.

## Diapositive 4 – Architecture · Imad · 2:30 – 3:30

> Voici le parcours d'une requête. L'interface envoie les clauses à l'API, avec une clé qui détermine ce que
> l'utilisateur a le droit d'auditer.
> Pour chaque clause, le moteur cherche les dix articles les plus proches. Le modèle d'embedding est multilingue : une
> clause en arabe retrouve le bon article comme une clause en français. Un re-classement juridique remonte ensuite
> l'article de référence du sujet, par exemple l'article 14 pour une période d'essai.
> Si le meilleur score reste sous 0,45, le moteur s'abstient. Sinon, des règles écrites en code comparent la clause aux
> plafonds légaux.
> Point important : l'article cité vient toujours de notre base, jamais d'un texte généré. L'index et la configuration
> promue sont montés dans le conteneur : on peut changer de configuration sans reconstruire l'image.

## Diapositive 5 – Démonstration en direct · Imad au clavier, Riyane commente · 3:30 – 8:30

**Imad :**
> Passons à la démonstration, en direct sur l'application conteneurisée.

[Terminal : `docker compose ps`, puis `python scripts/smoke_test.py --no-up`.]

> Les deux conteneurs, l'API et l'interface, sont sains. Le test de réception vérifie neuf points de l'extérieur : santé,
> verdicts, refus d'un texte vide, utilisateur non-root, absence de secrets dans l'image. Résultat : neuf sur neuf.

[Interface http://localhost:8501 : saisir la clé, cliquer sur « Salaire sous SMIG », lancer l'audit.]

**Riyane :**
> Premier cas : un salaire de 2 200 dirhams net par mois. Le verdict est NON_CONFORME, avec l'article 356 du Code du
> travail : le montant est inférieur au SMIG. Le contrôle est fait par une règle chiffrée, pas par le modèle : le
> résultat sera le même à chaque exécution.

[Coller : « La période d'essai de l'employé est fixée à quatre mois. »]

> Deuxième cas : une période d'essai de quatre mois pour un employé. L'outil convertit quatre mois en 120 jours et les
> compare au plafond de 45 jours fixé par l'article 14 : NON_CONFORME, avec la recommandation de ramener l'essai à
> 45 jours. C'est exactement l'erreur que notre premier prototype laissait passer.

[Coller : « يتقاضى الأجير أجرا شهريا قدره 2000 درهم. »]

> Troisième cas : la même logique en arabe. Un salaire de 2 000 dirhams : NON_CONFORME, article 356, avec le texte de
> l'article en arabe.

[Bouton « Clause Hors Sujet », ou coller : « La recette du tajine nécessite trois heures de cuisson à feu doux. »]

> Et voici ce qui nous tient le plus à cœur : un texte qui n'a rien de juridique. Le meilleur score est d'environ 0,35,
> sous le seuil de 0,45 : le moteur répond INDETERMINE. Il ne cite aucun article. Il s'abstient au lieu d'inventer.

[Onglet http://localhost:8000/api/v1/health.]

**Imad :**
> Enfin, la route de santé : le service est sain, l'index est chargé, et la configuration servie est la version 1 avec
> l'alias champion, celle que nous avons promue dans MLflow.

*Si quelque chose casse :* « La pile fonctionne sans Internet ; je refais la même requête sur la documentation de
l'API », puis `POST /api/v1/predict` sur http://localhost:8000/docs. Ne jamais passer sur une vidéo.

## Diapositive 6 – Résultats · Riyane · 8:30 – 9:15

> Pour mesurer la qualité, nous avons écrit 68 clauses annotées, avec le verdict et l'article attendus. Nous les avons
> coupées en deux : 34 pour régler le moteur, 34 pour le noter, jamais utilisées pendant les réglages.
> Sur ces 34 clauses de test : un F1 macro de 0,96, pour une cible de 0,70, et 97 % d'exactitude.
> Le chiffre le plus important est le zéro : aucune clause illégale n'est déclarée conforme. Pour un outil d'audit,
> c'est l'erreur la plus grave, puisqu'elle laisse signer une clause nulle.
> L'article exact est cité dans 92 % des cas, et le moteur s'abstient sur 100 % des textes hors sujet.

## Diapositive 7 – Progression L2 → L3 · Riyane · 9:15 – 10:00

> Ce progrès, nous l'avons mesuré, pas seulement affirmé : nous avons rejoué trois versions du moteur sur le même jeu de
> test, avec le même script.
> Le prototype du 30 novembre obtenait 0,58 de F1, et surtout il déclarait conformes 8 clauses illégales sur 17.
> Notre première correction a été d'apprendre au moteur à s'abstenir : plus aucune erreur grave, mais le F1 est tombé à
> 0,35, parce que l'outil répondait « je ne sais pas » à 70 % des clauses.
> La version finale ajoute des règles chiffrées : 0,96 de F1, et toujours zéro erreur grave.

## Diapositive 8 – Erreurs typiques · Riyane · 10:00 – 10:45

> Chaque version nous a appris quelque chose. Le prototype trouvait le bon article, mais ne comparait aucun chiffre :
> quatre mois d'essai passaient pour conformes.
> L'étape suivante était prudente mais peu utile : sans règle capable de conclure, elle ne reconnaissait plus aucune
> clause conforme.
> Il reste trois erreurs dans la version finale, et aucune n'est dangereuse. Une clause arabe conforme reçoit
> INDETERMINE, parce que nous n'analysons pas les préfixes collés comme « لل ». Et deux fois, le verdict est juste mais
> l'article cité est un article voisin.

## Diapositive 9 – Déploiement et MLOps · Imad · 10:45 – 11:20

> Côté déploiement, tout démarre en une commande. Nous avons comparé trois Dockerfile : après une modification du code,
> la reconstruction passe de 736 secondes à 3 secondes, simplement en ordonnant les couches et en séparant la
> construction en deux étapes. L'image tourne sans droits root et embarque le modèle, pour démarrer sans Internet.
> DVC versionne les données et l'index ; MLflow garde un essai par configuration et ne promeut la meilleure que si son
> score dépasse le minimum. Et la CI exécute 137 tests et bloque la fusion à la moindre clause illégale déclarée conforme.

## Diapositive 10 – Limites et pistes · Imad · 11:20 – 11:50

> Nous voulons être lucides sur nos limites. Notre score est optimiste, parce que les règles et le jeu de test ont été
> écrits par la même équipe. L'arabe reste moins bien traité, et hors des sujets couverts, l'outil s'abstient.
> Notre première piste est donc de faire rédiger un jeu de test à l'aveugle par une personne extérieure ; ensuite,
> analyser la morphologie de l'arabe, puis lire les contrats scannés.
> Et nous le rappelons : LexiAudit fait un pré-audit. Il ne remplace pas un juriste.

## Diapositive 11 – Questions · les deux · 11:50 – 12:00

**Riyane :**
> En résumé : une clause auditée en moins d'une seconde, l'article cité, un F1 de 0,96 et aucune clause illégale
> déclarée conforme.

**Imad :**
> Merci de votre attention. Nous sommes prêts pour vos questions.

---

## Pendant les questions (8 minutes)

- Chacun doit répondre seul à au moins une question. Laissez l'autre finir, puis complétez si besoin, sans le couper.
- Répondez d'abord en une phrase, puis donnez un chiffre ou un exemple. Si vous ne savez pas, dites-le et dites comment
  vous le vérifieriez.
- Réponses courtes aux questions probables (LLM, seuil de 0,45, score optimiste, DVC et MLflow sans entraînement, taille
  de l'image, arabe, sécurité) : voir la fin du [déroulé](deroule_soutenance.md).

Questions à préparer en priorité, selon qui a fait quoi :

| Imad (moteur, API, Docker) | Riyane (corpus, règles, évaluation) |
|---|---|
| Comment fonctionne la recherche multilingue ? | Comment avez-vous construit le jeu de 68 clauses ? |
| Pourquoi l'image v3 est-elle plus grosse que la v2 ? | Pourquoi le F1 a-t-il baissé à l'étape 1 ? |
| Comment l'API est-elle protégée ? | Pourquoi votre score est-il optimiste ? |
| Que se passe-t-il si Ollama n'est pas lancé ? | Pourquoi l'arabe est-il moins bon ? |

# Partie I : le contexte

# 1. Le problème et l'idée de l'architecture 1

## 1.1 Un SDD qui n'invente rien

Le **Spec-Driven Development** consiste à écrire d'abord une spécification, puis un plan, puis des tâches, et à
ne coder qu'ensuite, chaque étape découlant de la précédente. Confié à un grand modèle de langage (LLM), ce
workflow a un défaut bien connu : à chaque étape, le modèle peut **ajouter** ce qui n'a jamais été demandé
(une règle « raisonnable », une fonctionnalité « utile »), **remplacer** un texte exact par une reformulation
(un message d'erreur, un format de date) ou **oublier** une contrainte. Plus la chaîne est longue, plus ces
écarts s'accumulent, et plus il est difficile de dire d'où vient une ligne de code.

L'objectif du projet est un SDD **plus déterministe** : l'IA transforme ce qu'on lui donne, elle ne crée rien.
Tout ce qui sort du pipeline doit pouvoir être relié à une phrase de la constitution, du ticket (le *brief*) ou
d'une réponse humaine.

## 1.2 Ce que la référence (archi 0) a appris

L'architecture de référence, l'**archi 0**, répond au problème par la séparation des rôles : un **Producteur**
déroule les étapes, un **Gardien** indépendant contrôle chaque étape (contrôles en code puis un juge sémantique
LLM), un **Correcteur** applique des patchs ciblés et une **porte humaine** met le workflow en pause sur toute
alerte bloquante. Elle a été mesurée sur les trois cas de test communs (Excel des coûts, décembre 2026) :

| Cas | Appels API | Tokens | Coût si payant | Note qualité | Note Gardien |
|---|:-:|:-:|:-:|:-:|:-:|
| 1 - PI Planning | 25 | 120 571 | 0,069 $ | 6 / 10 | 3 / 10 |
| 2 - Congés payés | 27 | 95 052 | 0,056 $ | 5,5 / 10 | 4,5 / 10 |
| 3 - Réservation de salles | 31 | 109 943 | 0,057 $ | 6,5 / 10 | 6 / 10 |
| **Moyenne** | **≈ 28** | **≈ 108 500** | **≈ 0,061 $** | **6 / 10** | **4,5 / 10** |

Deux enseignements ont directement conduit à l'archi 1 :

1. **Le contrôle arrive tard.** Le Gardien vérifie une spec, un plan ou du code déjà produits ; quand il trouve
   une invention, il faut corriger un gros artefact (avec le Correcteur, puis revérifier). C'est cher en appels
   et le juge LLM est lui-même faillible.
2. **Certaines inventions passent encore.** Le rapport de l'archi 0 relève notamment un **message d'erreur
   inventé** (« Erreur : employé invalide ») et un **format de date perdu** entre la réponse humaine et la spec.
   L'archi 0 contrôle les noms de fichiers de données dans le code, mais pas les messages affichés.

## 1.3 L'idée en deux phrases

> On extrait **une seule fois** les faits des sources, chacun avec une **citation mot pour mot vérifiée par du
> code**, et l'humain relit ce registre. Ensuite, chaque étape ne peut citer **que** ces faits, et **toute la
> vérification est du code** : il n'y a aucun LLM vérificateur.

Autrement dit, on **déplace le problème des hallucinations au tout début**, là où il est le plus facile à
contrôler (des phrases courtes, comparables à leur source), puis on ne laisse plus jamais le modèle s'appuyer
sur autre chose. La consigne « n'invente rien » n'est pas vérifiable par du code ; la consigne « ne cite que des
`FAIT-xxx` existants, et recopie mot pour mot tout texte exact » l'est.

C'est le patron « *prompt chaining* avec portes programmatiques » décrit par Anthropic dans *Building effective
agents*, renforcé par la technique de l'**extraction avant génération** : on sépare « comprendre les sources »
de « produire ».

## 1.4 D'où vient la conception

L'architecture a été choisie dans le rapport de recherche « 3 architectures » (chapitre 4), puis déroulée pas à
pas sur le cas 3 dans le document « Déroulement des architectures ». Ce déroulement a fait apparaître trois
ajouts, tous intégrés à l'implémentation :

- une étape **`detect_conflicts`**, déterministe, absente du rapport de recherche : sans elle, c'est à l'humain
  de repérer en relisant le registre que le ticket demande une authentification que la constitution interdit ;
- un **préfixe de fait distinct** : `F-xxx` désigne déjà un retour humain dans l'archi 0, les faits s'appellent
  donc `FAIT-xxx` ;
- un **découpage des sources corrigé** : les phrases repliées sur plusieurs lignes sont recollées et les
  délimiteurs de blocs de code (```` ``` ````) ne deviennent plus des sources.

## 1.5 Les promesses à vérifier

Le rapport de recherche annonçait, **en estimation** : le moins d'appels LLM des quatre architectures (6 à 10
par exécution au lieu de 12 à 20), 35 000 à 60 000 tokens, un déterminisme « très bon », une très bonne
résistance aux inventions **sur les faits** mais une **cécité au sens** (du code ne voit pas qu'une exigence
trahit le fait qu'elle cite), et un risque principal : **l'omission** à l'extraction. Le chapitre 12 reprend ces
promesses, le chapitre 13 les confronte aux mesures.

# 2. Le workflow SDD et sa place dans l'archi 1

## 2.1 Les étapes de spec-kit

Le projet suit les étapes de **GitHub spec-kit**, avec sa propre implémentation LangGraph (et non l'outil
spec-kit lui-même) :

| Étape spec-kit | Rôle | Dans l'archi 1 |
|---|---|---|
| `constitution` | règles non négociables du projet | ⚙ `sources` : découpée en `C-001…` |
| `specify` | spécification fonctionnelle | ⚙ `sources` (brief → `B-001…`), 🤖 `extract_facts`, ⚙ `check_verbatim`, puis 🤖 `specify` |
| `clarify` | questions sur les ambiguïtés | 🤖 `clarify` (questions seules), ⚙ documents non fournis, ⚙ `detect_conflicts`, 👤 `gate` |
| `plan` | plan technique | 🤖 `plan` |
| `tasks` | découpage en tâches | 🤖 `tasks` |
| `analyze` | cohérence spec ↔ plan ↔ tâches | ⚙ `analyze` |
| `implement` | code | 🤖 `implement` (une tâche à la fois), ⚙ `apply_impl`, ⚙ `verify` ⇄ 🤖 `fix` |

La différence majeure avec l'archi 0 tient dans les deux premières lignes : la clarification ne relit plus une
spec déjà écrite, elle porte sur **les sources et le registre**, **avant** toute génération. Elle combine trois
choses : les questions que l'extraction signale au passage, un appel `clarify` dédié qui ne produit **que des
questions** (jamais de réponse), et deux contrôles en code (documents cités mais non fournis, conflits brief ↔
constitution). Toutes les questions sont donc posées en une fois, à la relecture du registre.

L'étape `clarify` dédiée a été ajoutée après le **premier run réel** sur le cas 1 (chapitre 13) : l'extraction
seule n'avait posé aucune question, alors que le ticket cite un document qui n'est pas fourni.

## 2.2 Les entrées

Le pipeline prend deux textes :

- la **constitution** : les règles du projet (stack imposée, conventions de tests, hors cadre) ;
- le **brief** : le ticket, en général une user story avec ses règles métier, ses critères d'acceptance au
  format Gherkin et ses données d'exemple.

Les trois cas de test communs aux quatre architectures sont : **1. tableau de bord du PI Planning** (web, API et
tests navigateur), **2. solde de congés payés** (Python pur, une ambiguïté) et **3. réservation de salles**
(cas piège : deux demandes contraires à la constitution, des règles et des messages manquants). Le cas 3 sert de
fil rouge à ce livre.

## 2.3 Les sorties

Chaque session écrit dans `out/<session>/` des artefacts lisibles et leur version JSON :

| Fichier | Contenu |
|---|---|
| `sources.json` | les phrases numérotées (`C-xxx`, `B-xxx`, puis `A-xxx`, `F-xxx`) |
| `registre.md`, `registre.json` | le registre de faits : énoncé, source, citation exacte, origine, statut ; conflits, questions, faits refusés |
| `spec.md`, `spec.json` | exigences `REQ-xxx` citant des faits |
| `plan.md`, `plan.json` | éléments `PLN-xxx`, choix techniques sourcés |
| `tasks.md`, `tasks.json` | tâches `T-xxx`, fichiers autorisés, dépendances |
| `analyze.md` | rapport du contrôle croisé |
| `workspace/` | le code et les tests générés |
| `verify.md` | sortie de pytest |
| `alerts.md`, `audit.md` | alertes de l'étape courante, journal de toutes les décisions et réparations |
| `couts-<session>.jsonl` | un relevé par appel API (tokens, durée, statut) |

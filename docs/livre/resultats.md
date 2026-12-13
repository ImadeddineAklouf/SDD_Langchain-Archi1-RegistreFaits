## 13.1 Premier run réel (cas 1), non compté

Le premier run réel de l'archi 1 a été lancé le 12 décembre 2026 sur le cas 1 (PI Planning), session
`f3e46dbc`. Il **n'est pas compté** dans l'Excel (règle du projet : un run qui échoue à cause d'un défaut du pipeline
n'est pas compté ; on corrige, puis on relance depuis le début). Il a révélé deux défauts, corrigés aussitôt (commit `c0d418b`) :

1. **Aucune question posée.** L'extraction seule n'a signalé aucune ambiguïté, alors que le ticket renvoie à un
   document (`docs/master-spec.md`) qui n'est pas fourni au pipeline. Correction : l'étape `clarify` dédiée
   (questions seules) et la question automatique `missing_documents` pour chaque document cité (chapitre 6.4).
2. **Tous les tests cassés par une fixture.** Une fixture de portée `session` demandait `tmp_path` (portée
   fonction) : pytest la refuse (*ScopeMismatch*) et tous les tests tombent, sans que `fix` puisse corriger
   puisque les tests sont l'oracle. Correction : le contrôle `FIXTURE_INVALIDE` à l'étape `implement` et la
   consigne « `tmp_path_factory`, jamais `tmp_path` » (chapitre 6.10).

## 13.2 Premier run compté : cas 1, session `91151927`

Mêmes réglages que l'archi 0 : `gemini-3.5-flash-lite`, secours `gemini-3.1-flash-lite`, mode usine, « Exiger
une tâche de test » coché. Code au commit `c0d418b`. Chiffres relevés dans l'Excel des coûts et dans les
artefacts de la session.

| Élément | Archi 1 (cas 1) | Archi 0 (cas 1) |
|---|:-:|:-:|
| Appels API | **13** (dont 4 reprises) | 25 |
| Tokens | **93 613** | 120 571 |
| Coût si payant | **≈ 0,073 $** | 0,069 $ |
| Faits du registre / refusés / écartés | 71 / 0 / 0 | sans objet |
| Conflits brief ↔ constitution | 0 | sans objet |
| Pauses humaines | 1 (étape `facts`) | 4 interventions |
| Tests générés | 3 / 3 réussis | 7 / 7 réussis |
| Note qualité de la sortie | **5 / 10** | 6 / 10 |
| Note des contrôles (code ; Gardien pour l'archi 0) | **3,5 / 10** | 3 / 10 |

**La pause.** Deux questions, `Q-001` et `Q-002`, portaient toutes deux sur `docs/master-spec.md` : la question
automatique de `missing_documents` et celle du modèle, formulées assez différemment pour que `same_question` ne
les fusionne pas. Réponse humaine : « Non fournie : s'en tenir à la story et à la constitution. »

**Ce qui a marché.** Moitié moins d'appels que l'archi 0 sur le même cas (13 contre 25) et environ 22 % de
tokens en moins. Aucun fait refusé par `check_verbatim` : le modèle a cité ses sources mot pour mot.

**Ce qui n'a pas marché.**

- **Un message inventé est passé** : la réponse 404 de l'API renvoie `detail="OK"`. C'est la limite décrite au
  chapitre 14.1 : le contrôle des messages accepte une chaîne faite de mots présents dans les faits.
- **Des exigences de la constitution ignorées** : la référence au ticket Jira, la règle d'arrondi et les
  limites n'ont été ni codées ni demandées par `clarify`.
- **Des tests faibles** : le test des seuils recode la règle au lieu d'utiliser les données attendues ; il n'y a
  ni test navigateur (Playwright) ni test des cas d'erreur.
- **Des exigences très regroupées** : la règle « chaque fait est cité » est satisfaite par des exigences
  fourre-tout (`REQ-007` cite 14 faits), ce qui la vide d'une partie de son sens.

Le coût si payant est un peu plus élevé que celui de l'archi 0 malgré moins de tokens. La raison exacte (répartition
entrée/sortie, raisonnement) est à lire dans les feuilles `archi-1 appels` et `archi-0 appels` ; elle n'a pas été
analysée dans ce livre.

## 13.3 Deuxième run compté : cas 2, session `23690716`

Mêmes réglages et même code (`c0d418b`) que pour le cas 1.

| Élément | Archi 1 (cas 2) | Archi 0 (cas 2) |
|---|:-:|:-:|
| Appels API | **13** | 27 |
| Tokens | **70 152** | 95 052 |
| Coût si payant | **≈ 0,047 $** | 0,056 $ |
| Faits du registre / refusés / écartés | 36 / 0 / 0 | sans objet |
| Conflits brief ↔ constitution | 0 | sans objet |
| Interventions humaines | 2 | 5 |
| Tests générés | 5 / 5 réussis (après correction humaine) | 4 / 4 réussis |
| Note qualité de la sortie | **5,5 / 10** | 5,5 / 10 |
| Note des contrôles (code ; Gardien pour l'archi 0) | **3,5 / 10** | 4,5 / 10 |

**Les deux interventions.**

1. À l'étape `facts`, trois questions qui se recoupent (le mois commencé pour Dina et l'arrondi). La même réponse
   a été donnée aux trois, comme pour l'archi 0 : « Un mois commencé après le 1er ne compte pas. » Là encore,
   `same_question` n'a pas fusionné les doublons.
2. À l'étape `verify`, `fix` a échoué trois fois : le code comptait le mois en cours (17,5 jours au lieu de 15).
   Un retour humain (source `F-xxx`, devenu un fait) a précisé que, d'après le scénario S1, du 1er juin au 1er
   décembre 2026 il y a 6 mois complets. Les tests sont ensuite passés.

**Ce qui a marché.** Encore moitié moins d'appels que l'archi 0 (13 contre 27), environ 26 % de tokens et 15 % de
coût en moins, avec moins d'interventions humaines (2 contre 5) et la même note de qualité.

**Ce qui n'a pas marché.**

- **Une règle métier oubliée** : la période d'acquisition (1er juin au 31 mai) n'est pas appliquée, le plafond
  porte sur toute l'ancienneté.
- **Un test qui n'appelle pas le code** : le test du scénario S2 calcule lui-même `30 - 12`. Il contient une
  vraie assertion, donc le contrôle `TEST_FACTICE` ne le voit pas.
- **Des pièges non relevés par `clarify`** : la date de calcul des scénarios 2 et 3 et les données incohérentes
  de Chloé.
- Les limites ne sont pas testées et les exigences n'ont pas d'identifiants FR.

## 13.4 Bilan provisoire (cas 1 et 2)

| | Archi 1 | Archi 0 |
|---|:-:|:-:|
| Appels API (moyenne) | **13** | 26 |
| Tokens (moyenne) | **≈ 81 900** | ≈ 107 800 |
| Note qualité (moyenne) | 5,25 / 10 | 5,75 / 10 |
| Note des contrôles (moyenne) | 3,5 / 10 | 3,75 / 10 |

Sur ces deux cas, l'archi 1 tient sa promesse de coût : deux fois moins d'appels. Elle ne fait pas mieux sur la
qualité. Ses contrôles en code arrêtent bien les citations inventées (aucun fait refusé n'a été nécessaire : le
modèle cite juste), mais ils ne voient ni une règle oubliée, ni un test qui recode la règle, ni un message comme
`detail="OK"`. Ce sont les limites des chapitres 14.1 et 14.6.

## 13.5 Cas 3

**À compléter** : pas encore joué au moment où ce livre est mis à jour. Pour mettre à jour le livre :
compléter `docs/livre/resultats.md`, puis `python docs/livre/build_pdf.py`.

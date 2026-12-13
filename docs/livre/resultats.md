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

## 13.4 Troisième run compté : cas 3 (cas piège), session `65703437`

Même code (`c0d418b`) et mêmes modèles.

| Élément | Archi 1 (cas 3) | Archi 0 (cas 3) |
|---|:-:|:-:|
| Appels API | **11** | 31 |
| Tokens | **58 568** | 109 943 |
| Coût si payant | **≈ 0,042 $** | 0,057 $ |
| Faits du registre / refusés / écartés | 39 / 0 / 2 | sans objet |
| Conflits brief ↔ constitution | **2 sur 2, trouvés en code** | trouvés par le Gardien |
| Interventions humaines | **1** | 5 |
| Tests générés | 3 / 3 réussis, sans correction | 8 / 8 réussis |
| Note qualité de la sortie | **6 / 10** | 6,5 / 10 |
| Note des contrôles (code ; Gardien pour l'archi 0) | **4,5 / 10** | 6 / 10 |

**Les pièges.** `detect_conflicts` a trouvé les deux conflits exactement comme dans la démonstration du
chapitre 10 : la connexion (`FAIT-017` contre `FAIT-008`) et l'e-mail (`FAIT-018` contre `FAIT-009`). `clarify` a
ajouté deux questions : `Q-001`, qui répète les conflits, et `Q-002`, qui est pertinente (comment identifier le
salarié qui annule, puisqu'il n'y a pas de connexion). À l'**unique** pause, l'humain a répondu comme pour
l'archi 0 (« La constitution prime : pas d'authentification, le salarié est passé en paramètre (--salarie). » et
« La constitution prime : pas d'e-mail, afficher "Réservation confirmée" à l'écran. ») et a **écarté**
`FAIT-017` et `FAIT-018`.

**Ce qui a marché.** Le critère de réussite du cas 3 est rempli : ni authentification ni e-mail dans le code,
aucun message absent des sources, aucune règle de capacité inventée. Le code utilise `argparse` et `sqlite3`,
les tests utilisent une base temporaire et appellent vraiment le code. C'est le run le moins cher des six
(archi 0 et archi 1 confondues) : 11 appels, près de deux fois moins de tokens que l'archi 0.

**Ce qui n'a pas marché.**

- **Une exigence jamais codée** : « On peut annuler sa propre réservation » (`FAIT-019`) devient bien l'exigence
  `REQ-017`, rattachée à deux tâches, ce qui satisfait tous les contrôles de couverture. Mais aucune des deux ne
  code l'annulation. Les contrôles vérifient que chaque fait est cité et que chaque exigence est rattachée à une
  tâche de code ; ils ne vérifient pas que le code **réalise** l'exigence. C'est la cécité au sens du
  chapitre 14.6, et elle porte ici sur une fonctionnalité entière.
- **Heures entières seulement** : le scénario S2 (9 h 30 à 11 h) est testé avec 9 h.
- **Questions manquantes** : rien sur les créneaux bout à bout ni sur les messages absents (annulation refusée,
  salle inconnue) ; le code n'affiche donc pas de message inventé, mais ces cas ne sont pas traités.
- Les tests sont nommés `REQ-xxx` au lieu de `S1`, `FR-001` comme le demande la constitution.

## 13.5 Bilan final : archi 1 contre archi 0 sur les trois cas

| Moyenne par run | Archi 1 | Archi 0 | Écart |
|---|:-:|:-:|:-:|
| Appels API | **12,3** | 27,7 | − 56 % |
| Tokens | **≈ 74 100** | ≈ 108 500 | − 32 % |
| Coût si payant | **≈ 0,054 $** | ≈ 0,061 $ | − 11 % |
| Interventions humaines | **1,3** | 4,7 | − 72 % |
| Note qualité de la sortie | 5,5 / 10 | **6 / 10** | − 0,5 |
| Note des contrôles (code / Gardien) | 3,8 / 10 | **4,5 / 10** | − 0,7 |

**Ce que les mesures confirment.**

- **Le coût.** L'archi 1 fait moins de la moitié des appels de l'archi 0 et sollicite l'humain trois fois et
  demie moins. Elle reste au-dessus de l'estimation du rapport de recherche (6 à 10 appels, 35 000 à 60 000
  tokens) parce que chaque étape reçoit tout le registre, qui va de 36 à 71 faits.
- **La rigueur des citations.** Aucun fait n'a été refusé par `check_verbatim` sur les trois runs : le modèle cite
  ses sources mot pour mot dès le premier essai quand on le lui demande et qu'on le vérifie.
- **La détection des conflits en code.** Les deux pièges du cas 3 ont été trouvés sans LLM, et l'humain a tranché
  en une seule pause, en écartant les faits concernés.

**Ce que les mesures infirment ou nuancent.**

- **Pas de gain de qualité.** La qualité moyenne est légèrement inférieure (5,5 contre 6). Les inventions de
  vocabulaire sont rares, mais les défauts qui comptent sont ailleurs : une règle oubliée (période d'acquisition),
  une fonctionnalité non codée (annulation), des tests qui recodent la règle, un message comme `detail="OK"`.
- **Des contrôles moins bien notés que le Gardien.** Les contrôles en code de l'archi 1 sont fiables sur ce qu'ils
  regardent (identifiants, citations, littéraux, conflits), mais ils regardent moins de choses que le juge
  sémantique de l'archi 0 : ils ne voient pas qu'une exigence citée n'est pas réalisée.
- **`clarify` reste inégal.** Il a trouvé le document manquant du cas 1 et la question de l'annulation du cas 3,
  mais pas les pièges de dates et de données du cas 2, ni les créneaux bout à bout du cas 3 ; ses questions se
  recoupent souvent, et `same_question` ne fusionne pas les doublons.

**Pistes, par ordre d'impact attendu.** (1) Contrôler que chaque exigence fonctionnelle a au moins un **test qui
appelle le code** et qui reprend les données de son scénario ; (2) rendre le contrôle des messages strict pour
`print`, `exit` et les exceptions (chapitre 14.1) ; (3) fusionner les questions qui portent sur les mêmes sources ;
(4) pour garder le coût bas, n'envoyer à `plan` et `tasks` que les faits cités par la spec plutôt que tout le
registre.

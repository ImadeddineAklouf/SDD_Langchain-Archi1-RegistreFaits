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

## 13.3 Cas 2 et 3

**À compléter** : pas encore joués au moment où ce livre est fabriqué. Les chiffres iront dans les feuilles
`archi-1 runs`, `archi-1 étapes` et `archi-1 appels` de l'Excel des coûts, et la comparaison dans sa feuille
`Comparaison`. Pour mettre à jour le livre : compléter `docs/livre/resultats.md`, puis
`python docs/livre/build_pdf.py`.

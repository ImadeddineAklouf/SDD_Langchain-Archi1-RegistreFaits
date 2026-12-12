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

## 13.2 Runs comptés

**À compléter.** Au moment où ce livre est fabriqué, le premier run compté (cas 1, modèle
`gemini-3.5-flash-lite`) est en cours. Aucun chiffre n'est donc donné ici : ni nombre d'appels, ni tokens, ni
note. Les seules mesures de l'archi 1 disponibles sont celles, hors ligne, du chapitre 10 et des tests du dépôt
(chapitre 17).

Pour chaque run, cette section recevra les éléments relevés pour l'archi 0, afin de comparer à cas égal :

| Élément | Cas 1 | Cas 2 | Cas 3 |
|---|:-:|:-:|:-:|
| Session | | | |
| Appels API (dont reprises) | | | |
| Tokens (entrée / sortie) | | | |
| Coût si payant | | | |
| Faits du registre / refusés / écartés | | | |
| Conflits et questions posés | | | |
| Interventions humaines | | | |
| Tests (réussis / total) | | | |
| Inventions repérées (texte absent des sources) | | | |
| Note qualité (/10) | | | |
| Note des contrôles en code (/10) | | | |

Les chiffres se trouvent dans les feuilles `archi-1 runs`, `archi-1 étapes` et `archi-1 appels` de l'Excel des
coûts, et la comparaison avec l'archi 0 dans sa feuille `Comparaison`. Pour mettre à jour le livre : remplir
`docs/livre/resultats.md`, puis `python docs/livre/build_pdf.py`.

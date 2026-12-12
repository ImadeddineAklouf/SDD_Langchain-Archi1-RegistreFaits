# Partie IV : modèles, coûts, comparaison, limites

# 11. Modèles, erreurs fournisseur et suivi des coûts

## 11.1 `generate()` : la seule porte d'entrée vers le modèle

Tous les nœuds LLM passent par la même fonction, `llm.generate(llm, Schema, consigne, charge, validateur,
reprises, fallback_llm)`, commune avec l'archi 0 :

1. construire la chaîne LCEL `prompt | modèle.with_structured_output(Schema)` ;
2. l'appeler avec un **délai dur** (`SDD_TIMEOUT`, dans un fil séparé : un serveur qui répond au goutte-à-goutte
   ne bloque plus le workflow) ;
3. passer l'objet au **validateur déterministe** de l'étape ;
4. en cas d'erreurs, ajouter la réponse rejetée et la liste des erreurs aux messages, et redemander ;
5. au plus `max_retries` reprises (3 par défaut ; `SDD_FACT_RETRIES` pour l'extraction) ;
6. si des erreurs subsistent, rendre le dernier objet **et** ses erreurs : c'est le nœud qui les transforme en
   alertes pour la porte.

## 11.2 Les erreurs du fournisseur

Une erreur de **fournisseur** n'est pas une erreur de schéma et n'est jamais « corrigée » par le modèle :

- **limite par minute** (429 avec délai) : attente du délai indiqué, puis nouvel essai, six fois au plus ;
- **clé refusée, modèle introuvable, quota du jour épuisé, réseau, délai dépassé** : bascule immédiate sur le
  **modèle de secours** (`SDD_FALLBACK_PROVIDER`, `SDD_FALLBACK_MODEL`), sans jamais revenir vers un fournisseur
  déjà en échec ;
- **requête trop grosse** pour Groq (413) : la réponse attendue est réduite du dépassement exact une fois,
  puis, si nécessaire, secours vers Gemini.

Si tous les modèles échouent, l'erreur est affichée clairement et la session reste **reprenable** au dernier
checkpoint.

## 11.3 Le suivi des coûts

Exigence du projet : pendant les tests, l'outil affiche lui-même ses coûts LLM. Le module `costs.py` est
**identique** à celui de l'archi 0, à une exception près : `archi()` renvoie toujours `"archi-1"`, pour que les
mesures n'atterrissent jamais dans les feuilles de la référence.

- **Chaque appel API** est relevé, y compris les échecs : étape, modèle, rôle (principal ou secours), tokens
  d'entrée, de sortie et de raisonnement (lus par `UsageHandler` dans `usage_metadata`), durée, statut (`ok`,
  `rejetée par le validateur`, `délai dépassé`, `limite par minute`, `erreur API`, `sortie non conforme`).
- **En direct** : une ligne 💰 par appel dans le terminal et le journal de l'interface, et un panneau « Coûts LLM
  de la session » (totaux et détail par étape et par modèle).
- **Sur disque** : `couts-<session>.jsonl`, une ligne par appel plus une ligne de bilan.
- **Dans l'Excel commun** (`SDD_COSTS_XLSX`, par défaut
  `~/Documents/SDD_Langchain/couts-et-comparaison/couts-sdd.xlsx`) : à chaque pause, fin ou erreur, les feuilles
  `archi-1 runs`, `archi-1 étapes` et `archi-1 appels` sont mises à jour (les lignes de la session sont
  remplacées, jamais dupliquées), puis la **Synthèse** et la **Comparaison** sont recalculées.
- **Prix** : la feuille `Tarifs` (modifiable) donne le prix par million de tokens ; le coût « si payant » est
  calculé, le coût réel sur l'offre gratuite est nul.

Trois colonnes sont propres à l'archi 1 et mesurent combien le modèle « essaie » d'inventer :

| Colonne | Source |
|---|---|
| Faits du registre (archi 1) | faits au statut `actif` en fin de run |
| Faits refusés par check_verbatim (archi 1) | `facts_refused` |
| Faits écartés par l'humain (archi 1) | faits au statut `écarté` |

La colonne commune « Reprises (sortie rejetée par le validateur) » complète le tableau. Les colonnes des runs
(`RUN_COLS`) sont **les mêmes dans les deux dépôts**, puisque les deux réécrivent le même classeur.

# 12. Comparaison avec l'architecture de référence

## 12.1 Les deux schémas côte à côte

<figure class="diagram">
<img src="schemas/archi-0-reference.svg" alt="Archi 0"/>
<figcaption>Archi 0 (référence) : un Producteur, un Gardien indépendant (contrôles en code puis juge sémantique
LLM), un Correcteur et une porte humaine.</figcaption>
</figure>

<figure class="diagram">
<img src="schemas/archi-1-registre.svg" alt="Archi 1"/>
<figcaption>Archi 1 (registre de faits), schéma du rapport de recherche : une extraction contrôlée mot pour mot,
une relecture humaine, puis une chaîne linéaire à portes programmatiques.</figcaption>
</figure>

## 12.2 Tableau comparatif

| Critère | Archi 0 (référence) | Archi 1 (registre de faits) |
|---|---|---|
| Patron | évaluateur-optimiseur + humain | chaînage + portes en code |
| Qui vérifie | code + juge LLM + humain | code (+ humain une fois) |
| Quand on vérifie | après chaque étape, sur l'artefact produit | **avant** de générer (registre), puis à chaque étape |
| Ce que reçoivent les étapes | brief et constitution complets | **le registre** seulement |
| Clarification | étape LLM qui relit la spec | `clarify` sur le registre, avant génération + documents et conflits **en code** |
| Correction | Correcteur LLM, revérifié | reprises avec la liste des erreurs, réparation déterministe |
| Messages affichés par le code | non contrôlés | **contrôlés** (registre) |
| Composants LangGraph | 2 graphes (sous-graphe Gardien), `interrupt` | 1 `StateGraph`, `interrupt` |
| Appels LLM / run | **mesuré** : 25 à 31 (moyenne ≈ 28) ; cas 1 : 25 | estimé : 6 à 10 ; **mesuré**, cas 1 : 13 |
| Tokens / run | **mesuré** : 95 000 à 121 000 ; cas 1 : 120 571 | estimé : 35 000 à 60 000 ; **mesuré**, cas 1 : 93 613 |
| Risque principal | juge LLM faillible, coût | **omission** à l'extraction, cécité au sens |

Les chiffres de l'archi 0 viennent de l'Excel des coûts (un run par cas, modèle `gemini-3.5-flash-lite`). Ceux
de l'archi 1 sont les **estimations** du rapport de recherche, et la première mesure (cas 1, chapitre 13) :
13 appels, un peu au-dessus de l'estimation (6 à 10) mais moitié moins que l'archi 0, et près de deux fois plus
de tokens qu'estimé, car le registre du cas 1 compte 71 faits et chaque étape le reçoit en entier.

## 12.3 Ce qui devrait changer, et pourquoi

- **Moins d'appels.** Plus de juge sémantique (cinq appels par run dans l'archi 0), plus de Correcteur. Il reste
  l'extraction, un `clarify`, specify, plan, tasks, une implémentation par tâche et les corrections de tests. Le nombre de tâches reste le premier facteur de coût.
- **Des prompts plus courts.** Les étapes reçoivent le registre au lieu des documents complets, ce qui aide aussi
  les quotas en tokens par minute.
- **Moins d'inventions de textes exacts.** Messages, formats et noms entre guillemets doivent être recopiés d'un
  fait : c'est vérifié dans la spec, le plan, les tâches **et le code**.
- **Moins de pertes.** Chaque fait doit être cité : une réponse humaine ne peut plus disparaître entre la pause
  et la spec.
- **Mais aucun regard sur le sens.** Une exigence qui cite le bon fait en trahissant son sens passe les
  contrôles. L'archi 0 avait, pour cela, son juge LLM (dont la note moyenne, 4,5 / 10, montre qu'il était
  lui-même imparfait).

# 13. Résultats des tests réels

<!-- RESULTATS_REELS -->

# 14. Limites et pistes

Les limites ci-dessous sont celles que l'on connaît **avant** les tests réels ; plusieurs sont démontrées par
la sortie réelle du chapitre 10.

## 14.1 Le contrôle des messages est lexical

Un message affiché est accepté s'il contient un message autorisé ou s'il n'est fait que de mots des faits. La
démonstration montre que « Salle réservée », « La réservation est refusée » ou « Erreur : Salle inconnue »
passent, alors qu'aucun n'est un message du ticket. Le contrôle arrête les **inventions de vocabulaire**
(« introuvable », « invalide »), pas les **recompositions**. *Piste* : n'accepter que les messages autorisés à
l'identique pour les chaînes passées à `print`, `exit` ou à une exception, et réserver la règle « mots des
faits » aux textes d'interface plus longs.

## 14.2 Tout texte entre guillemets devient un « message autorisé »

`allowed_messages()` prend tous les littéraux des faits, y compris les **noms** du scénario (« Atlas »). Un code
qui afficherait seulement « Atlas » serait accepté. L'effet est mineur (un nom n'est pas une invention), mais la
liste mélange données et messages. *Piste* : ne retenir que les littéraux introduits par « message »,
« afficher », « avec le message ».

## 14.3 Le bruit des sources devient des faits

Le découpage est volontairement simple. Sur le cas 3, la ligne de version de la constitution
(« **Version** : 1.0.0 · **Date** : 2026-12-03 ») et les lignes du tableau des salles (« | Atlas | 8 | ») sont des
sources. Comme **chaque fait doit être cité** et que la couverture inverse recopie les phrases oubliées, ces
lignes peuvent devenir des exigences « contraintes » sans intérêt. L'humain peut les **écarter** à la relecture
(`remove_facts`). *Piste* : ignorer en code les lignes de métadonnées et regrouper les lignes d'un tableau en une
seule source.

## 14.4 La liste fermée des concepts

`detect_conflicts` ne voit que les concepts de sa liste (authentification, e-mail, interface web, interface
graphique, réseau, base de données, déploiement, framework) et les mots rares communs. Une interdiction
formulée autrement (« Pas de notifications push ») ne sera détectée que si le brief reprend le même mot rare.
C'est le prix d'une détection sans LLM. *Piste* : enrichir la liste au fil des cas, ou laisser l'extraction
signaler la contradiction (elle y est invitée dans ses questions).

## 14.5 Tout repose sur l'extraction

Si l'extraction **découpe mal** une règle (un fait trop large, ou deux informations dans un fait), toute la suite
hérite de ce découpage. La couverture inverse empêche la **perte** d'une phrase, pas sa **mauvaise lecture**. La
relecture humaine du registre est la parade ; en mode usine, elle n'a lieu que s'il y a un conflit ou une
question.

## 14.6 La cécité au sens

Aucun contrôle ne comprend le texte. Une exigence peut citer « Deux réservations de la même salle ne peuvent pas
se chevaucher » et coder un contrôle faux (bornes incluses au lieu d'exclues) : ce sont alors **les tests** qui
doivent l'attraper, s'ils reprennent bien les scénarios. C'est pourquoi la constitution des cas de test exige un
test par scénario, et pourquoi les tests factices sont refusés.

## 14.7 Les recopies peuvent être maladroites

La contrainte « mot pour mot » et la réparation déterministe produisent parfois des exigences lourdes (la phrase
source recopiée telle quelle, y compris « Quand je réserve "Atlas"… »). C'est un choix : une exigence maladroite
mais exacte vaut mieux qu'une exigence élégante mais inventée.

## 14.8 Ce qui n'est pas contrôlé dans le code

Comme dans l'archi 0, le code n'est contrôlé que sur ce qui est vérifiable mécaniquement : périmètre, imports,
fichiers de données, tests factices, base `:memory:` et messages. Une fonction vide (par exemple une ligne de
commande `argparse` réduite à `pass`, défaut relevé sur le cas 3 de l'archi 0) n'est pas détectée si les tests
ne l'appellent pas.

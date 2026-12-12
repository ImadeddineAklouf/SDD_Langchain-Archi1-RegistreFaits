# Partie II : les briques techniques

# 3. LangChain et LangGraph, tels qu'utilisés ici

L'archi 1 n'utilise **que des mécanismes standards** de LangChain et LangGraph, dans leur forme idiomatique. Le
livre de l'archi 0 les présente en détail ; ce chapitre rappelle chacun d'eux et montre où il sert.

## 3.1 Le Chat Model

Un *chat model* LangChain est un objet qui reçoit une liste de messages et renvoie un message. `llm.py` construit
le modèle selon le fournisseur choisi (`SDD_PROVIDER`) :

- **Gemini** (défaut) : `ChatGoogleGenerativeAI`, modèle `gemini-3.5-flash-lite`, secours
  `gemini-3.1-flash-lite`. Ce choix est celui de l'archi 0 depuis le 9 décembre 2026, pour que les quatre
  architectures soient mesurées **dans les mêmes conditions**, avec un quota gratuit qui permet au moins un
  test complet par jour.
- **Groq** et **Ollama** restent sélectionnables.

## 3.2 La sortie structurée : `with_structured_output`

Chaque étape LLM demande un **objet Pydantic** et non du texte libre :
`llm.with_structured_output(FactRegistry)` pour l'extraction, `Spec` pour la spécification, `Plan`, `TaskList`,
`Implementation`. Le modèle est contraint par le schéma JSON ; une sortie qui ne s'y conforme pas est une erreur,
renvoyée au modèle comme une erreur de validation.

## 3.3 Pydantic strict

Tous les schémas (`models.py`) héritent d'une classe `Strict` avec `extra="forbid"` : un champ que le schéma ne
prévoit pas est **refusé**. Le modèle ne peut donc pas glisser une information hors cadre dans un champ
imprévu. Les champs portent des contraintes simples (`min_length=1` pour les citations, `max_length=8` pour les
questions de l'extraction).

## 3.4 LCEL : `prompt | modèle`

`generate()` assemble la chaîne avec l'opérateur `|` du *LangChain Expression Language* :

```python
prompt = ChatPromptTemplate.from_messages(
    [("system", system), ("human", "{input}"), MessagesPlaceholder("corrections", optional=True)])
chain = prompt | model.with_structured_output(schema)
```

Le `MessagesPlaceholder` « corrections » reçoit, à chaque reprise, la réponse rejetée et la liste des erreurs du
validateur : c'est la **boucle générer → valider → corriger**, bornée.

## 3.5 Les callbacks : mesurer chaque appel

`costs.UsageHandler` est un `BaseCallbackHandler` standard : sa méthode `on_llm_end` lit le champ
`usage_metadata` (tokens d'entrée, de sortie et de raisonnement) que le fournisseur renvoie. Il est passé à
chaque appel par `chain.with_config(callbacks=[usage])`. Aucun calcul de tokens n'est donc estimé : ce sont les
chiffres du fournisseur.

## 3.6 LangGraph : `StateGraph` et état typé

Le pipeline est **un seul** `StateGraph` dont l'état est un `TypedDict` (`RegistryState`). Chaque nœud est une
fonction Python qui reçoit l'état et renvoie **la partie de l'état qu'elle modifie**. Contrairement à l'archi 0,
il n'y a **pas de sous-graphe** : ni Gardien ni Correcteur.

## 3.7 Le réducteur : `Annotated[list, operator.add]`

Le champ `audit` est déclaré `Annotated[list[dict], operator.add]` : quand un nœud renvoie `{"audit": [entrée]}`,
LangGraph **ajoute** l'entrée à la liste existante au lieu de la remplacer. Le journal d'audit grossit ainsi
naturellement, sans qu'aucun nœud ait à relire et réécrire tout l'historique.

## 3.8 Arêtes simples et conditionnelles

- `add_edge(a, b)` : enchaînement fixe (`sources → extract_facts → check_verbatim → detect_conflicts`,
  `tasks → analyze`, `fix → verify`) ;
- `add_conditional_edges(a, route, [destinations])` : une fonction de routage choisit la suite. Ici :
  `route_checked` (étape suivante ou porte), `route_apply` (tâche suivante ou `verify`), `route_verify` (`fix`,
  porte ou fin) et `route_gate` (reprise au bon nœud, étape suivante ou fin).

## 3.9 Human-in-the-loop : `interrupt()` et `Command(resume=...)`

Le nœud `gate` appelle `interrupt(payload)` : LangGraph **sauvegarde l'état** et rend la main à l'appelant avec
la charge utile (alertes, questions, faits du registre…). L'interface ou la ligne de commande affiche cette
charge, l'humain décide, et le graphe repart avec `graph.invoke(Command(resume=decision), config)`. La valeur de
`interrupt()` devient alors la décision, validée par le schéma `GateDecision`.

## 3.10 Le checkpointer et les sessions

Le graphe est compilé avec un `SqliteSaver` (`out/checkpoints.db`). Chaque session est un *thread* LangGraph
identifié par un `thread_id` de huit caractères. Une session peut être reprise plus tard, depuis la ligne de
commande (`--thread`) ou l'interface (« Reprendre une session ») : le graphe repart du dernier état enregistré,
y compris d'une pause.

## 3.11 Le streaming des mises à jour

`runner.py` fait tourner le graphe avec `graph.stream(..., stream_mode=["updates", "custom"])`, deux flux
standards : « updates » livre la mise à jour d'état après chaque nœud, dont `summarize()` tire un résumé lisible
(« 34 fait(s) gardé(s), 2 refusé(s), 3 repris mot pour mot ») ; « custom » livre la progression **pendant** un
nœud (appel au modèle, attente d'un quota, ligne de coût 💰). C'est ce qui permet l'affichage en direct dans
l'interface Streamlit.

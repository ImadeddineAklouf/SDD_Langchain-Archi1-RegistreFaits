# SDD à registre de faits (LangChain + LangGraph) : architecture 1

Workflow **Spec-Driven Development** complet (étapes de GitHub spec-kit : constitution, specify, clarify, plan,
tasks, analyze, implement), conçu pour que le modèle **n'invente rien**. Cette architecture déplace le problème
au tout début : un seul appel extrait un **registre de faits** sourcés, vérifié **mot pour mot par du code**,
que l'humain relit une fois ; ensuite chaque étape ne peut citer **que** ces faits. Aucun LLM vérificateur :
toute la vérification est du code.

Projet jumeau de l'architecture de référence (archi 0, Gardien + Correcteur) :
[SDD_Langchain-Langgraph](https://github.com/ImadeddineAklouf/SDD_Langchain-Langgraph). Les deux utilisent les
mêmes modèles, les mêmes cas de test et remplissent le **même Excel des coûts** (feuilles `archi-0 …` et
`archi-1 …`), pour une comparaison à armes égales. Principe et comparaison : chapitre 4 du rapport de recherche
« 3 architectures ».

## Le graphe

```
sources ⚙ → extract_facts 🤖 → check_verbatim ⚙ → detect_conflicts ⚙ → (conflit / question ?) gate ⏸ 👤
  → specify 🤖 → plan 🤖 → tasks 🤖 → analyze ⚙ → implement 🤖 (une tâche à la fois) → verify ⚙ ⇄ fix 🤖
```

1. **sources** (code) : la constitution devient `C-001…`, le brief `B-001…`. Les phrases repliées sur
   plusieurs lignes sont recollées et les délimiteurs de blocs ```` ``` ```` ignorés.
2. **extract_facts** (1 appel LLM, `with_structured_output(FactRegistry)`) : des faits atomiques `FAIT-xxx`
   (préfixe distinct des retours humains `F-xxx`), chacun avec **une** source et une **citation copiée mot pour
   mot**, plus les questions indispensables (jamais de réponse).
3. **check_verbatim** (code) : une citation qui n'est pas une sous-chaîne de sa source, ou un énoncé qui ajoute
   des termes ou un texte entre guillemets absent de la source, est **refusé** ; l'extraction est relancée avec la
   liste des refus (`SDD_FACT_RETRIES`, défaut 2). **Couverture inverse** : toute phrase du brief ou de la
   constitution qu'aucun fait ne reprend devient un fait recopié tel quel (rien ne se perd).
4. **detect_conflicts** (code) : chaque interdiction de la constitution (« Pas de… », « Aucun… », « Sans… ») est
   comparée aux faits du brief, avec une liste fermée de concepts (authentification ↔ « se connecte… mot de
   passe », e-mail, interface web, réseau, base de données, déploiement, framework). L'IA signale, l'humain tranche.
5. **gate** ⏸ : seule pause prévue, uniquement s'il y a un conflit ou une question (ou en mode supervisé).
   L'humain répond (sa réponse devient un fait, sans LLM) et **écarte** les faits qui ne s'appliquent pas
   (`remove_facts`). Le registre est alors **figé** : le modèle ne peut plus rien y ajouter.
6. **specify, plan, tasks** ne reçoivent que le registre (et l'artefact amont) : chaque exigence cite des
   `FAIT-xxx` existants et actifs, **chaque fait est cité au moins une fois**, tout texte entre guillemets est
   recopié d'un fait ; plan et tâches ne référencent que des identifiants existants. Si le modèle échoue, une
   réparation déterministe recopie les faits oubliés.
7. **analyze** (code) : contrôle croisé spec ↔ plan ↔ tâches.
8. **implement** : le code d'une tâche est refusé s'il sort de son périmètre, importe une bibliothèque non
   sourcée, invente un fichier de données, contient un test factice ou une base SQLite « :memory: », ou **affiche
   un message** (`print`, exception levée, `detail=`…) qui n'est pas un message du registre.
9. **verify ⇄ fix** : pytest dans un environnement isolé, corrections bornées sans toucher aux tests.

Toute erreur est renvoyée au modèle (reprise bornée), puis à l'humain si elle persiste (même porte `gate`).

## Démarrage

Python 3.11 à 3.13 (sur Mac, `python3.13` si `python3` est en 3.14 ou plus).

```bash
git clone https://github.com/ImadeddineAklouf/SDD_Langchain-Archi1-RegistreFaits.git
cd SDD_Langchain-Archi1-RegistreFaits
python3.13 -m venv .venv && source .venv/bin/activate
pip install -e ".[ui,dev]"
cp .env.example .env        # puis renseigner GOOGLE_API_KEY
sdd-registre-ui             # interface web : http://localhost:8501
```

Ligne de commande :

```bash
sdd-registre examples/brief.md --constitution examples/constitution.md --require-tests
sdd-registre examples/brief.md --supervised    # relecture du registre et pause à chaque étape
# non interactif : à la pause, la décision est donnée en JSON (réponses + faits écartés)
sdd-registre x --thread <session> --batch --decision '{"action": "answer", "answers": {"QC-001": "..."}, "remove_facts": ["FAIT-005"]}'
python -m pytest              # tests hors ligne avec un faux LLM
```

## Coûts LLM

Chaque appel API (tokens, durée, statut, y compris les échecs) est relevé, affiché en direct et versé dans
l'Excel `SDD_COSTS_XLSX` (défaut `~/Documents/SDD_Langchain/couts-et-comparaison/couts-sdd.xlsx`), toujours dans
les feuilles `archi-1 …`. Compteurs propres : faits du registre, faits refusés par `check_verbatim`, faits écartés
par l'humain, reprises (sorties rejetées par le validateur). `sdd-registre-costs` réimporte des relevés.

## Code

| Fichier | Rôle |
|---|---|
| `src/sdd_registre/graph.py` | graphe LangGraph (un seul `StateGraph`, `interrupt()` + checkpointer SQLite) |
| `checks.py` | check_verbatim, couverture inverse, conflits, littéraux, validateurs de génération, messages du code |
| `code_checks.py` | contrôles du code produit et des tests, alertes, validation de la décision humaine |
| `models.py` | schémas Pydantic stricts (`extra="forbid"`), dont `Fact` et `FactRegistry` |
| `prompts.py` | consignes système (extraction, specify, plan, tasks, implement, fix) |
| `llm.py`, `costs.py`, `testenv.py` | modèles et secours, coûts et Excel, environnement de test (communs avec l'archi 0) |
| `cli.py`, `ui.py`, `runner.py` | ligne de commande, interface Streamlit, pilotage pas à pas |

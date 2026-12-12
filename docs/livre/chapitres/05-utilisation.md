# Partie V : utilisation, code et tests

# 15. Installer et lancer

## 15.1 Prérequis

- Python **3.11 à 3.13**. Sur le Mac du projet, `python3` est en 3.15, ce qui casse la compilation d'une
  dépendance (`zstandard`) : utiliser `python3.13`.
- Une clé **Gemini** (offre gratuite) dans `.env`. Aucune clé n'est jamais écrite dans le dépôt ; `.env` est
  ignoré par Git.

## 15.2 Installation

```bash
git clone https://github.com/ImadeddineAklouf/SDD_Langchain-Archi1-RegistreFaits.git
cd SDD_Langchain-Archi1-RegistreFaits
python3.13 -m venv .venv && source .venv/bin/activate
pip install -e ".[ui,dev]"
cp .env.example .env        # puis renseigner GOOGLE_API_KEY
```

Le fichier `.env` peut être **le même** que celui de l'archi 0 : mêmes variables, mêmes modèles.

| Variable | Défaut | Rôle |
|---|---|---|
| `SDD_PROVIDER` | `gemini` | fournisseur principal (`gemini`, `groq`, `ollama`) |
| `GOOGLE_API_KEY` | (vide) | clé Gemini |
| `SDD_MODEL` | `gemini-3.5-flash-lite` | modèle principal |
| `SDD_FALLBACK_PROVIDER`, `SDD_FALLBACK_MODEL` | `gemini`, `gemini-3.1-flash-lite` | modèle de secours |
| `SDD_TIMEOUT` | `120` | délai dur d'un appel, en secondes |
| `SDD_FACT_RETRIES` | `2` | reprises de l'extraction quand des citations sont refusées |
| `SDD_COSTS_XLSX` | `~/Documents/SDD_Langchain/couts-et-comparaison/couts-sdd.xlsx` | Excel des coûts (`0` = désactivé) |
| `SDD_TEST_VENV` | `~/.cache/sdd-pipeline/venv-tests` | environnement des tests du code généré |

## 15.3 L'interface web

```bash
sdd-registre-ui             # http://localhost:8501
```

Dans la barre latérale : le fournisseur et les modèles, le nombre de corrections automatiques par étape,
« Exiger une tâche de test par exigence fonctionnelle », la case **« Pause seulement sur conflit, question ou
erreur persistante »** (décochée : mode supervisé), le chemin de l'Excel des coûts et la reprise d'une session.
On colle la constitution et le brief, on lance, et l'on suit les étapes en direct. À la pause, la boîte de
décision s'affiche (chapitre 9) ; en fin de run, les onglets montrent chaque fichier produit et le code du
`workspace`.

## 15.4 La ligne de commande

```bash
# run complet, pause seulement si nécessaire
sdd-registre brief.md --constitution constitution.md --require-tests --cas "Cas 3 - Réservation de salles"

# relecture du registre et pause à chaque étape
sdd-registre brief.md --constitution constitution.md --supervised

# non interactif : à la pause, écrit out/pending-<session>.json et s'arrête
sdd-registre brief.md --constitution constitution.md --batch

# reprendre la session avec une décision
sdd-registre x --thread <session> --batch --decision @decision.json
```

## 15.5 Rejouer un cas de test

Pour une comparaison à armes égales, les trois cas se jouent comme pour l'archi 0 : coller **tels quels** le
brief et la constitution de `donnees-de-test/cas-de-test.md`, cocher « Exiger une tâche de test », mode usine,
et répondre aux questions avec les **réponses suggérées** du cas. Après chaque run, le run est noté dans l'Excel
(note de qualité du résultat ; dans l'archi 1, il n'y a pas de Gardien LLM à noter, l'évaluation porte sur les
contrôles en code et sur la pertinence des questions).

## 15.6 Relancer la démonstration et le livre

```bash
python docs/livre/demo_cas3.py      # sortie réelle des contrôles sur le cas 3 (sans clé)
python docs/livre/make_schemas.py   # schémas SVG
python docs/livre/build_pdf.py      # ce livre (pandoc + Chromium/Playwright)
```

# 16. Le code, fichier par fichier

| Fichier | Lignes | Rôle |
|---|:-:|---|
| `graph.py` | 560 | le graphe : état `RegistryState`, les quatorze nœuds, les quatre routages, `registry_md` |
| `checks.py` | 379 | contrôles propres à l'archi 1 : `check_verbatim`, couverture inverse, conflits, littéraux, validateurs de génération, réparation, messages affichés |
| `code_checks.py` | 294 | contrôles du code et des tests (reprise des parties déterministes du Gardien de l'archi 0), alertes, `check_decision` |
| `validators.py` | 382 | validateurs génériques (citations, ancrage, couverture, plan, tâches, tri topologique, `repair_spec`) |
| `models.py` | 164 | schémas Pydantic stricts, dont `Fact`, `FactRegistry`, `Clarifications`, `GateDecision.remove_facts` |
| `prompts.py` | 117 | consignes : `EXTRACT`, `CLARIFY`, `SPECIFY`, `PLAN`, `TASKS`, `IMPLEMENT`, `FIX`, `MESSAGES_RULE` |
| `ingest.py` | 52 | découpage en sources, `unwrap_lines` |
| `common.py` | 110 | utilitaires communs (réponses humaines en sources, questions déjà répondues, tests) |
| `llm.py` | 518 | modèles, secours, délai dur, quotas, `generate()` |
| `costs.py` | 929 | relevé des appels, JSONL, Excel |
| `testenv.py` | 228 | environnement isolé des tests du code généré |
| `render.py` | 132 | rendu Markdown des artefacts |
| `runner.py` | 133 | exécution pas à pas, résumés, reprise |
| `cli.py` | 164 | ligne de commande `sdd-registre` |
| `ui.py` | 447 | interface Streamlit `sdd-registre-ui` |

Les modules `llm.py`, `costs.py`, `testenv.py`, `render.py` et `validators.py` sont repris de l'archi 0 (le
dépôt est autonome : aucune dépendance entre les deux projets). Ce qui fait l'archi 1 tient dans `graph.py`,
`checks.py`, `prompts.py` et les ajouts de `models.py`, soit environ 1 200 lignes.

## 16.1 Les consignes, en entier

Les consignes envoyées au modèle sont reproduites dans l'annexe (`prompts.py`). Toutes commencent par les **règles
absolues** :

```text
1. Tu n'utilises QUE les informations présentes dans les SOURCES ou artefacts fournis.
2. Tu n'ajoutes aucune fonctionnalité, contrainte, technologie, valeur chiffrée ou tâche absente des entrées.
3. Si une information manque ou est ambiguë, tu poses une question ouverte au lieu de supposer.
4. Chaque citation `quote` est un extrait copié mot pour mot de la source indiquée.
5. Tu respectes exactement le schéma de sortie demandé.
6. Tu ne poses jamais de question en texte libre : tu réponds toujours via le schéma.
7. Tu rédiges les textes (énoncés, descriptions, titres) en français.
```

Ces règles sont des **consignes** : elles réduisent les écarts mais ne les empêchent pas. Ce sont les contrôles
du chapitre 7 qui les font respecter.

# 17. Les tests

Les tests du dépôt tournent **sans réseau ni clé** : un faux modèle (`FakeLLM`) renvoie des sorties scriptées
par schéma. Dernière exécution, le 12 décembre 2026 : **44 réussis, 1 ignoré** (le test du fournisseur Ollama, paquet
optionnel non installé), en 10 secondes.

| Fichier | Ce qui est vérifié |
|---|---|
| `test_pipeline.py` | recollage des phrases et blocs ```` ``` ```` ignorés ; refus d'une citation inexacte et couverture inverse ; détection des conflits ; littéraux venant d'un fait ; messages du code venant du registre ; **run complet** avec relecture humaine (conflit tranché, fait écarté, réponse devenue fait) jusqu'aux tests verts ; chaque fait cité et aucun fait écarté cité |
| `test_ui.py` | chaque nœud du graphe a une étape d'affichage ; le pilote signale nœuds et pauses ; l'interface Streamlit relit le registre puis termine le run |
| `test_llm.py` | délai dur, secours, limite par minute, 413 Groq, erreurs fournisseur |
| `test_costs.py` | relevés, JSONL, Excel (feuilles `archi-1`), réimport |
| `test_testenv.py` | dépendances installées depuis la liste fermée, problèmes d'environnement |

```bash
python -m pytest -q
```

# 18. Glossaire

| Terme | Définition |
|---|---|
| **Fait** (`FAIT-xxx`) | information atomique tirée d'une seule source, avec une citation mot pour mot |
| **Registre** | l'ensemble des faits ; seule source des étapes de génération ; figé après la relecture |
| **Citation** (`quote`) | extrait exact de la source, vérifié par sous-chaîne normalisée |
| **Ancrage** | part des mots porteurs de sens d'un texte présents dans ses sources (seuil 70 %) |
| **Couverture inverse** | recopie, en faits, des phrases sources qu'aucun fait ne reprend |
| **Conflit** | demande du brief contraire à une interdiction de la constitution |
| **Littéral** | texte entre guillemets (message, nom, format) ; doit être recopié d'un fait |
| **Message autorisé** | littéral d'un fait actif ; seul texte que le code peut afficher tel quel |
| **Fait écarté** | fait retiré par l'humain (`remove_facts`) ; plus jamais utilisé |
| **Porte** (`gate`) | nœud de pause (`interrupt`) où l'humain décide |
| **Mode usine / supervisé** | pause seulement si nécessaire / à chaque étape |
| **Reprise** | nouvel appel au modèle avec la liste des erreurs du validateur (bornée) |
| **Réparation déterministe** | correction en code, sans rien inventer (recopie de faits oubliés) |
| **Checkpointer** | sauvegarde de l'état du graphe (SQLite), qui permet pause et reprise |
| **Session** (*thread*) | une exécution, identifiée par huit caractères |

# Annexe : le code source complet

<!-- ANNEXE_CODE -->

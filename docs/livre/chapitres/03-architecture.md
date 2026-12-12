# Partie III : l'architecture

# 4. Vue d'ensemble

## 4.1 Le graphe

<figure class="diagram">
<!-- SVG:graphe-archi1.svg -->
<figcaption>Le graphe LangGraph de l'archi 1. Colonne centrale : la chaîne linéaire (bleu = code pur, orange =
appel LLM). À droite : la porte humaine, seule pause, atteinte par les arêtes conditionnelles rouges. Les
boucles orange sont les reprises bornées de chaque nœud LLM, entièrement pilotées par du code.</figcaption>
</figure>

Le déroulé complet d'une session est le suivant :

1. ⚙ **`sources`** découpe la constitution en phrases `C-001…` et le brief en `B-001…`.
2. 🤖 **`extract_facts`** fait **un** appel LLM qui produit le registre brut : des faits atomiques, chacun avec
   **une** source et une **citation copiée mot pour mot**, plus les questions indispensables.
3. ⚙ **`check_verbatim`** refuse tout fait dont la citation n'est pas dans sa source ou dont l'énoncé ajoute des
   mots ; il recopie mot pour mot toute phrase qu'aucun fait ne reprend (**couverture inverse**) et numérote le
   registre `FAIT-001…`.
4. 🤖 **`clarify`** fait **un** appel qui ne produit que des **questions** (cinq au plus, jamais de réponse) ;
   ⚙ le code y ajoute une question pour chaque **document cité mais non fourni** et retire les doublons.
5. ⚙ **`detect_conflicts`** repère les demandes du brief que la constitution interdit.
6. 👤 **`gate`** : s'il y a un conflit ou une question (ou en mode supervisé), le workflow se met en pause.
   L'humain répond (ses réponses deviennent des faits, sans LLM) et écarte les faits qui ne s'appliquent pas.
   Le registre est alors **figé**.
7. 🤖 **`specify`**, **`plan`**, **`tasks`** ne reçoivent que le registre et l'artefact amont ; chaque sortie
   est validée en code ; une erreur est renvoyée au modèle (3 reprises au plus).
8. ⚙ **`analyze`** revalide tout, croisé.
9. 🤖 **`implement`** code **une tâche à la fois** ; ⚙ le code est contrôlé (périmètre, imports, fichiers de
   données, tests factices, messages affichés) ; ⚙ **`apply_impl`** l'écrit.
10. ⚙ **`verify`** lance pytest dans un environnement isolé ; 🤖 **`fix`** corrige (3 tentatives au plus) sans
   toucher aux tests.

À chaque contrôle, deux issues seulement : **rien de bloquant**, on continue seul ; **alerte**, on va à la
porte. Le même nœud `gate` sert à toutes les étapes.

## 4.2 Les cinq principes

1. **Extraire avant de générer.** Comprendre les sources et produire sont deux tâches séparées. La première est
   faite une fois, sur des phrases courtes, et contrôlée mot pour mot.
2. **Une seule vérité : le registre.** Après l'extraction, aucune étape de génération ne voit plus le brief ni
   la constitution : elle ne voit que les faits. Ce qui n'est pas dans le registre n'existe pas.
3. **Toute vérification est du code.** Pas de juge LLM, pas de Correcteur. Les contrôles sont identiques d'une
   exécution à l'autre, explicables et testés hors ligne.
4. **L'IA signale, l'humain tranche.** Un conflit ou une ambiguïté n'est jamais résolu par le modèle : il
   devient une question, la réponse humaine devient un fait.
5. **Une pause, au moment où elle coûte le moins.** Relire une trentaine de faits courts avant toute génération
   est plus rapide que relire une spec, un plan ou du code. Les autres pauses ne surviennent qu'en cas d'erreur
   persistante.

## 4.3 Ce qui disparaît par rapport à l'archi 0

| Archi 0 | Archi 1 |
|---|---|
| Gardien : sous-graphe, contrôles en code **et juge sémantique LLM** après chaque étape | contrôles en code dans chaque nœud (validateurs) ; **aucun LLM vérificateur** |
| Correcteur LLM (patchs ciblés, revérifiés) | **réparations déterministes** seulement (recopie de faits oubliés) |
| `clarify` : un appel LLM qui relit la **spec** produite | `clarify` relit **les sources et le registre**, avant toute génération ; documents manquants et conflits détectés **en code** |
| les étapes reçoivent le brief et la constitution complets | les étapes reçoivent **le registre** (et l'artefact amont) |
| contrôle des fichiers de données inventés dans le code | idem, **plus** le contrôle des **messages affichés** |

# 5. Le registre de faits

## 5.1 Qu'est-ce qu'un fait ?

Un **fait** est **une** information atomique tirée d'**une** source : une règle, une donnée, une valeur, un
message, un format, une contrainte ou une étape de scénario. Le modèle Pydantic est minimal :

```python
class Fact(Strict):
    id: str          # FAIT-001, FAIT-002… (renuméroté par le code)
    statement: str   # le fait, avec les mots de la source ; reformulation minimale
    source_id: str   # C-xxx, B-xxx, A-xxx ou F-xxx
    quote: str       # extrait COPIÉ MOT POUR MOT de cette source

class FactRegistry(Strict):
    facts: list[Fact]
    questions: list[OpenQuestion] = Field(default_factory=list, max_length=8)
```

Dans l'état du graphe, un fait gardé est enrichi par le code de quatre champs :

| Champ | Valeurs | Rôle |
|---|---|---|
| `origin` | `brief`, `constitution`, `answer`, `feedback` | d'où vient la source citée |
| `status` | `actif`, `écarté` | un fait écarté par l'humain n'est plus jamais utilisé |
| `by` | `extraction`, `couverture inverse`, `humain` | qui a créé le fait |
| `reason` | texte | motif de l'écart (décision humaine) |

## 5.2 Les identifiants

| Préfixe | Désigne | Créé par |
|---|---|---|
| `C-xxx` | une phrase de la constitution | ⚙ `sources` |
| `B-xxx` | une phrase du brief | ⚙ `sources` |
| `A-xxx` | une réponse humaine (« question Réponse : réponse ») | 👤 `gate` |
| `F-xxx` | un retour humain (correction demandée) | 👤 `gate` |
| `FAIT-xxx` | un fait du registre | ⚙ `check_verbatim`, 👤 `gate` |
| `Q-xxx`, `QC-xxx`, `QP-xxx` | question de l'extraction, d'un conflit, du plan | 🤖 / ⚙ |
| `REQ-xxx`, `PLN-xxx`, `T-xxx` | exigence, élément de plan, tâche | 🤖 |

Le préfixe `FAIT-` a été choisi parce que `F-xxx` désigne déjà les retours humains dans l'archi 0, dont l'archi 1
reprend le code commun. Les numéros sont **toujours attribués par le code** : le modèle propose `FAIT-001…`, mais
`check_verbatim` renumérote dans l'ordre des sources, ce qui rend le registre stable et lisible.

## 5.3 Comment le modèle voit le registre

`fmt_registry()` produit une ligne par fait **actif** :

```text
[FAIT-028] (brief, B-016) Alors la réservation est refusée avec le message "Salle déjà réservée"
[FAIT-008] (constitution, C-008) Pas d'authentification.
```

Quand l'énoncé diffère de la citation, `fact_text()` affiche les deux (« énoncé — « citation » ») : le modèle
peut alors citer l'un ou l'autre mot pour mot. Les faits **écartés n'apparaissent jamais** : le modèle ne peut
pas citer ce qu'il ne voit pas, et s'il citait quand même un identifiant écarté, le validateur le refuserait
comme « source inconnue ».

## 5.4 Le registre vu par l'humain

`registre.md` est écrit après `detect_conflicts` et après chaque décision humaine. Il contient, dans l'ordre : le
bilan (faits actifs, écartés, refusés, « registre figé » ou « en relecture »), les **conflits**, les
**questions**, le tableau des **faits** (énoncé, source, citation exacte, origine, statut), les **faits refusés**
par `check_verbatim` avec leur motif, et la liste des **sources**. `registre.json` en est la version machine.

## 5.5 Le registre figé

Le champ d'état `frozen` passe à vrai dès que le registre ne porte plus d'alerte bloquante, puis au premier
passage dans `specify`. À partir de là, **aucun nœud LLM ne peut plus ajouter de fait** : seul l'humain peut
encore le modifier, à la porte, en répondant, en corrigeant ou en écartant des faits. Le modèle peut toujours
poser une question ouverte dans la spec ou le plan, mais sa réponse viendra de l'humain.

# 6. Les nœuds un par un

## 6.1 `sources` ⚙ : le découpage

`split_statements(texte, préfixe, origine, unwrap=True)` transforme un texte Markdown en phrases numérotées :

- les titres (`#…`), lignes vides et séparateurs de tableau (`|---|`) sont ignorés ;
- les puces (`-`, `*`, `1.`) sont retirées ;
- une ligne est coupée en phrases sur « . ! ? » suivis d'une majuscule ;
- **propre à l'archi 1** (`unwrap=True`, fonction `unwrap_lines`) : une phrase repliée sur plusieurs lignes est
  **recollée** (la ligne suivante commence par une minuscule, une parenthèse, un accent grave ou un guillemet, et
  la précédente ne finit pas une phrase) ; les délimiteurs de blocs de code ```` ``` ```` et `~~~` sont **ignorés**.

Ces deux corrections viennent du déroulement du cas 3 : sans elles, une phrase coupée en deux devenait deux
sources incompréhensibles (`C-005`, `C-006`) et un délimiteur ```` ``` ```` devenait une source à citer. L'archi 0
garde l'ancien découpage pour que ses runs déjà mesurés restent comparables.

## 6.2 `extract_facts` 🤖 : un seul appel

Le nœud envoie au modèle la consigne `prompts.EXTRACT` et une charge utile minimale :

```text
SOURCES :
[C-001] (constitution) Une application en ligne de commande (module `argparse` standard) …
…
[B-023] (brief) | Cèdre | 12 |

À COUVRIR (35 sources, chacune par au moins un fait) : C-001, C-002, …, B-023
```

La consigne (chapitre 16) impose : un fait par information, tiré d'une seule source ; une citation **sous-chaîne
exacte** (« ne corrige ni l'orthographe ni la ponctuation ») ; tout texte exact (message, nom, valeur, format de
date) recopié **entre guillemets** dans l'énoncé ; aucune déduction, aucune fusion de deux sources. Les
**questions** sont limitées à huit et orientées vers ce qui manque vraiment : un document cité mais non fourni,
une règle incomplète (bornes, cas limites), un cas d'erreur sans message exact, une donnée qu'aucune règle
n'utilise, une demande contraire à la constitution. Le modèle ne propose **jamais** de réponse.

L'appel passe par `generate()` avec `check_verbatim` comme **validateur** : si des faits sont refusés, la liste
des refus est renvoyée au modèle et l'extraction est refaite, au plus `SDD_FACT_RETRIES` fois (2 par défaut).
La dernière sortie et ses erreurs restantes sont stockées dans `registry_raw` et `extract_errors`.

## 6.3 `check_verbatim` ⚙ : le contrôle mot pour mot

<figure class="diagram">
<!-- SVG:check-verbatim.svg -->
<figcaption>Le sort d'un fait proposé par le modèle : quatre tests en code ; un seul échec suffit à le refuser.
Toute phrase source qu'aucun fait ne reprend est ensuite recopiée telle quelle.</figcaption>
</figure>

Pour chaque fait proposé, `fact_errors()` applique quatre tests, sur du texte **normalisé** (`_norm` : forme
Unicode NFKC, minuscules, apostrophes et accents graves unifiés, espaces compressés) :

1. **la source existe** (`source_id` connu) ;
2. **la citation est une sous-chaîne** de la source (au moins deux caractères) ;
3. **l'énoncé est ancré** : au moins 70 % de ses mots porteurs de sens (`grounding_ratio`, mots de plus de deux
   lettres hors mots vides, sans accents, avec une tolérance morphologique sur les cinq premières lettres) se
   retrouvent dans la source ;
4. **tout texte entre guillemets** de l'énoncé (« … », "…", “…”) figure dans la source.

`keep_verified()` sépare alors les faits gardés des faits **refusés** (conservés avec leur motif dans
`facts_refused`, affichés dans `registre.md` et comptés dans l'Excel). Puis vient la **couverture inverse** :
`uncovered_sources()` liste les phrases du brief et de la constitution qu'**aucun fait** (même écarté) ne
reprend, et `verbatim_fact()` crée pour chacune un fait dont l'énoncé et la citation sont la phrase elle-même
(`by = "couverture inverse"`). C'est la parade au risque principal de l'architecture : un fait oublié à
l'extraction n'est jamais perdu, il revient mot pour mot.

Enfin, les faits sont triés dans l'ordre des sources et renumérotés `FAIT-001…`, et les questions de
l'extraction reçoivent les identifiants `Q-001…` (en ne gardant que des sources existantes et en retirant
celles qui ont déjà une réponse). Une entrée « réparation » est ajoutée au journal d'audit si des faits ont été
refusés ou recopiés.

## 6.4 `clarify` 🤖 : des questions, jamais de réponses

L'étape `clarify` de spec-kit existe aussi dans l'archi 1, mais **une seule fois** et **avant** la relecture du
registre. Le modèle reçoit les sources, le registre et la liste `DÉJÀ POSÉ` des questions de l'extraction. Sa
sortie, `Clarifications`, ne contient **que des questions** (cinq au plus, chacune citant ses sources) : le
schéma ne prévoit aucun champ de réponse et le registre n'est pas modifiable. La consigne `CLARIFY` oriente la
recherche vers ce qui oblige à supposer : un document ou un identifiant cité mais non fourni, un scénario dont
une donnée manque ou dont les chiffres ne se déduisent pas des données de départ (« refais le calcul »), une règle
de calcul incomplète (arrondi, bornes), un message d'erreur absent, une demande contraire à la constitution.
Si rien n'est ambigu, la liste est vide.

Le code complète et nettoie :

- `missing_documents()` cherche dans le brief et la constitution les **noms de documents** (`.md`, `.pdf`,
  `.docx`, `.txt`, `.xlsx`, `.csv`…) ; le pipeline ne lit que ces deux textes, donc chaque document cité est une
  question : « Le document « docs/master-spec.md » est cité par les sources mais n'est pas fourni : que faut-il
  faire sans lui ? ». Les fichiers à **produire** (`tests/…`, `src/…`, `requirements…`, `README…`) sont exclus ;
- les questions de l'extraction, des documents et de `clarify` sont fusionnées, les **doublons** retirés par
  `same_question()` (mots porteurs de sens tronqués à six lettres, recouvrement ou indice de Jaccard), puis
  numérotées `Q-001…` ; celles qui ont déjà une réponse humaine sont écartées.

## 6.5 `detect_conflicts` ⚙ : l'IA signale, l'humain tranche

La constitution du cas 3 dit « Pas d'authentification » et le brief « Chaque salarié se connecte avec son
identifiant et son mot de passe ». Aucun mot n'est commun aux deux phrases : une simple recherche de mots ne
suffit pas. La détection est donc **déterministe mais outillée** :

1. `prohibitions()` extrait, de chaque fait de la constitution, les **clauses d'interdiction** : elles commencent
   par « pas de », « pas d' », « aucun(e)(s) », « sans », « jamais », « interdit », « ni de »… (une phrase est
   coupée sur les virgules, « et pas… » et « ni… », pour que « Pas d'envoi d'e-mail ni d'appel à un service
   externe » donne deux clauses) ;
2. `_terms()` associe à chaque clause les **concepts** qu'elle nomme, d'après une **liste fermée**
   (`CONCEPTS`) de formulations usuelles, et ses **mots rares** (six lettres ou plus, hors mots génériques) :

| Concept | Formulations reconnues (extrait) |
|---|---|
| authentification | authentification, authentifier, se connecte, connexion, login, mot de passe |
| e-mail | e-mail, email, mail, courriel, smtp |
| interface web | interface web, site web, page web, navigateur, html |
| interface graphique | interface graphique, fenêtre, gui, tkinter |
| réseau | réseau, internet, service externe, api externe, webhook |
| base de données | base de données, sqlite, sql, database, postgresql, mysql |
| déploiement | déploiement, déployer, mise en production, docker, cloud |
| framework | framework(s) |

3. chaque fait actif du **brief** (sauf s'il est lui-même une interdiction) est comparé à chaque clause : s'il
   contient une formulation d'un concept de la clause, ou l'un de ses mots rares, la paire est un **conflit**.

Chaque conflit devient une alerte bloquante `CONFLIT_CONSTITUTION` assortie d'une question `QC-xxx`
(« Conflit entre le brief B-005 et la constitution C-008 : que faut-il faire ? »). Les questions encore sans
réponse (extraction, `clarify`, documents) deviennent des alertes `QUESTION_OUVERTE`. Deux alertes d'information complètent le
bilan : `FAITS_REFUSES` et `COUVERTURE_INVERSE`. Le nœud écrit `registre.md` et `registre.json`, et marque le
registre figé s'il n'y a rien de bloquant.

La liste fermée est un choix assumé, comme la liste fermée des bibliothèques installables de `testenv.py` : un
concept absent de la liste n'est pas détecté (chapitre 14), mais **rien n'est jamais détecté au hasard**.

## 6.6 `gate` 👤 : la seule pause prévue

<figure class="diagram">
<!-- SVG:porte.svg -->
<figcaption>Les décisions possibles à la porte et leur effet. Une décision incohérente est refusée par du code
et la porte se rouvre.</figcaption>
</figure>

La porte n'est atteinte que si l'étape porte une alerte non informative, ou si l'étape fait partie des points de
contrôle du **mode supervisé**. Elle appelle `interrupt(payload)` avec : l'étape, le type (`alert` ou
`checkpoint`), les alertes bloquantes et les avertissements, les informations, les questions ouvertes, le
fichier à relire, la **liste des faits actifs** (pour pouvoir en écarter), les conflits (à l'étape `facts`) et,
à l'étape `impl`, l'aperçu des fichiers proposés.

La décision reçue est validée par `GateDecision` : `action` parmi `continue`, `answer`, `correct`,
`accept_risk`, `abort`, plus `answers`, `feedback`, `justification` et, propre à l'archi 1, `remove_facts`.
Ensuite, **sans aucun LLM** :

- des réponses saisies forcent l'action `answer` : une réponse n'est jamais perdue ;
- `check_decision()` refuse une décision incohérente (continuer malgré une alerte bloquante, accepter un risque
  sans justification, répondre à une question inconnue, corriger sans dire quoi) ; écarter des faits compte
  comme une correction à part entière ; écarter un fait inconnu ou déjà écarté est refusé ;
- les faits écartés passent au statut `écarté` avec le motif (justification, retour ou réponses) ;
- chaque réponse devient une source `A-xxx` (« question Réponse : réponse ») et chaque phrase d'un retour une
  source `F-xxx` (`_add_human_input`), puis **un fait recopié mot pour mot** (`verbatim_fact`, `by = "humain"`) ;
- `registre.md` est réécrit, et l'entrée de décision rejoint `audit.md`.

Le choix du **nœud de reprise** (`redo`) est lui aussi du code :

| Situation | Reprise |
|---|---|
| décision à l'étape `facts` (réponse, correction ou faits écartés) | `detect_conflicts` (le registre est recontrôlé) |
| un fait a été ajouté ou écarté pendant `spec`, `plan` ou `analyze` | `specify` (le nouveau fait doit être cité) |
| sinon | le nœud le plus en amont parmi ceux désignés par les alertes (`REDO_ORDER`) |
| à l'étape `verify` | `fix`, avec un nouveau compteur de tentatives |
| `continue` ou `accept_risk` | l'étape suivante ; les alertes acceptées sont rétrogradées en information |
| `abort` | fin |

## 6.7 `specify` 🤖 : la spec ne cite que des faits

La charge utile ne contient que le registre (`REGISTRE DE FAITS`), la liste `À CITER` de tous les faits actifs
et, s'il y en a, la liste `DÉJÀ RÉPONDU` des réponses humaines (pour que le modèle ne repose pas une question
réglée). Le validateur `validate_spec_facts()` exige :

- des citations de faits **actifs**, recopiées mot pour mot de leur énoncé ou de leur citation ;
- un énoncé ancré à 70 % dans les faits cités ;
- qu'une exigence issue uniquement de la constitution ne soit pas « fonctionnelle » ;
- que **chaque fait soit cité au moins une fois** (brief, réponse, constitution, retour) ;
- que **tout texte entre guillemets** d'une exigence ou d'un critère d'acceptation figure dans un fait.

Si le modèle n'y arrive pas après trois reprises, la **réparation déterministe** `repair_spec_facts()` intervient,
sans rien inventer : un énoncé mal ancré reçoit la citation du fait qui contient ses mots manquants, une exigence
de constitution classée « fonctionnelle » est reclassée en contrainte, et chaque fait jamais cité devient une
exigence dont l'énoncé est le fait **mot pour mot**. La réparation n'est gardée que si elle réduit le nombre
d'erreurs ; elle est tracée dans le journal d'audit. Les erreurs restantes et les questions ouvertes deviennent
des alertes.

## 6.8 `plan` 🤖 et `tasks` 🤖

`plan` reçoit le registre et la spec. `validate_plan_facts()` vérifie que chaque `PLN-xxx` sert des exigences
existantes, que **toutes** les exigences sont couvertes, que chaque **choix technique** est nommé dans les faits
qu'il cite (sinon : « pose une question ouverte au lieu de choisir »), que les questions du plan citent des faits
existants, et qu'aucun texte entre guillemets n'est inventé.

`tasks` reçoit la spec et le plan. `validate_tasks_facts()` vérifie les identifiants (exigences, éléments de plan,
dépendances), les chemins (relatifs, sans `..`), les critères d'acceptation (copies exactes de ceux des
exigences), la couverture de chaque exigence, l'absence de cycle, une tâche de test par exigence fonctionnelle
si l'option « exiger des tests » est cochée, qu'**une exigence fonctionnelle est réalisée par une tâche de
code** et pas seulement testée, et les littéraux. L'ordre d'exécution est un **tri topologique** des dépendances.

## 6.9 `analyze` ⚙

Contrôle croisé en code pur : les trois validateurs sont rejoués ensemble sur les faits actifs, plus
`analyze()` (élément de plan sans tâche, fichier modifié par plusieurs tâches, questions ouvertes restantes).
Chaque erreur devient une alerte dont le nœud de reprise est l'étape fautive (`specify`, `plan` ou `tasks`).
Le nœud écrit `tasks.md` et `analyze.md`.

## 6.10 `implement` 🤖 et `apply_impl` ⚙ : une tâche à la fois

Pour la tâche courante, le modèle reçoit : la tâche, ses exigences et ses éléments de plan, les choix
techniques, **les faits qui la concernent** (ceux que citent ses exigences, plus toutes les règles de la
constitution et toutes les réponses et retours humains, qui s'appliquent partout), la liste des **MESSAGES
AUTORISÉS** et les fichiers déjà écrits. La consigne ajoute la règle des messages : toute chaîne affichée est un
message autorisé, recopié à l'identique, ou n'est faite que de mots des faits.

Le validateur `impl_errors()` est du code pur :

- **périmètre et syntaxe** : seuls les fichiers déclarés par la tâche, du Python syntaxiquement valide ;
- **dépendances** : un import externe doit être nommé dans une source ou un choix technique
  (`DEPENDANCE_NON_SOURCEE`) ;
- **fichiers de données** : un nom de fichier (`.json`, `.csv`…) absent des sources est une invention
  (`FICHIER_NON_SOURCE`) ; si seul le format est sourcé, c'est un avertissement (`NOM_FICHIER_CHOISI`) ;
- **tests factices** : une fonction `test_…` sans assertion réelle (`assert True` ne compte pas) est refusée
  (`TEST_FACTICE`) ;
- **SQLite « :memory: »** dans les tests : refusé (`BASE_MEMOIRE_VIDE`), car la base est vide à chaque connexion ;
- **fixture de portée session ou module** qui demande `tmp_path`, `monkeypatch` ou une autre fixture de portée
  fonction : refusée (`FIXTURE_INVALIDE`), car pytest la rejette (*ScopeMismatch*) et **tous** les tests qui en
  dépendent tombent, sans que `fix` puisse rien y faire puisqu'il n'a pas le droit de toucher aux tests ;
- **messages affichés** (`message_errors`, propre à l'archi 1) : détaillé au chapitre 7.

Si la tâche passe, `apply_impl` écrit les fichiers dans `workspace/` et passe à la suivante ; après la dernière,
on va à `verify`.

## 6.11 `verify` ⚙ ⇄ `fix` 🤖

`verify` installe, dans un environnement virtuel **séparé** (`SDD_TEST_VENV`), les dépendances déclarées du code
généré et celles d'une **liste fermée** de bibliothèques connues (jamais un nom inconnu au hasard), puis lance
pytest dans son propre groupe de processus (les serveurs lancés par les tests sont tués à la fin). Un problème
d'environnement (module introuvable, port occupé) n'est **pas** envoyé au modèle : c'est une alerte
`ENVIRONNEMENT_TESTS`.

Si les tests échouent, `fix` reçoit la sortie de pytest, la liste des fichiers modifiables (**jamais les
tests**, qui sont l'oracle), les fichiers, les exigences, les messages autorisés et les réponses humaines. Trois
tentatives au plus ; ensuite, alerte `TESTS_EN_ECHEC` à la porte.

# 7. Les contrôles déterministes en détail

## 7.1 Tableau récapitulatif

| Contrôle | Fonction | Étape | Ce qu'il attrape |
|---|---|---|---|
| citation mot pour mot | `fact_errors` | facts | citation reformulée ou inventée |
| ancrage de l'énoncé (70 %) | `grounding_ratio` | facts, spec | termes ajoutés (« du lundi au vendredi ») |
| littéraux d'un fait | `literal_errors` | facts | message cité entre guillemets qui n'est pas dans la source |
| couverture inverse | `uncovered_sources` | facts | phrase oubliée par l'extraction (recopiée) |
| documents non fournis | `missing_documents` | facts | document cité dont le contenu devrait être deviné |
| conflits | `detect_conflicts` | facts | demande du brief interdite par la constitution |
| questions déjà répondues | `same_question` | facts, spec, plan | question reposée sous une autre forme |
| citations de faits actifs | `validate_spec` | spec | fait inconnu ou écarté |
| chaque fait cité | `validate_spec_facts` | spec | fait (règle, réponse, retour) perdu |
| littéraux des exigences | `literal_errors` | spec, plan, tasks | message ou format inventé |
| technos sourcées | `validate_plan` | plan | bibliothèque choisie par l'IA |
| couverture et identifiants | `validate_plan`, `validate_tasks` | plan, tasks | exigence oubliée, tâche hors sujet, cycle |
| réalisation par du code | `validate_tasks` | tasks | exigence seulement « testée » |
| périmètre, syntaxe | `validate_implementation` | impl | fichier non déclaré, code invalide |
| dépendances | `check_impl` | impl | bibliothèque externe non autorisée |
| fichiers de données | `data_file_alerts` | impl | nom de fichier inventé |
| tests factices, `:memory:` | `check_impl` | impl | test qui ne vérifie rien, base vide |
| portée des fixtures | `_scope_mismatch` | impl | fixture session qui demande `tmp_path` (tous les tests cassés) |
| messages affichés | `message_errors` | impl | message d'erreur absent du registre |
| décision humaine | `check_decision` | gate | continuer malgré une alerte bloquante… |

## 7.2 Les littéraux : un texte exact se recopie

`quoted()` repère les textes entre guillemets français (« … »), droits ("…") ou anglais (“…”). Un littéral
d'au moins deux caractères doit apparaître dans le **pool** des faits actifs (énoncés et citations
normalisés). C'est ce qui empêche une exigence « afficher « Erreur : salle introuvable » » quand aucun fait ne
contient ce texte : l'erreur est renvoyée au modèle, qui doit recopier un message existant ou retirer le sien.

## 7.3 Les messages affichés par le code

C'est le contrôle qui manquait à l'archi 0. Il travaille sur l'**arbre syntaxique** Python (`ast`), pas sur du
texte :

1. `displayed_strings()` collecte les chaînes **affichées** : arguments de `print`, `exit`, `error`, `warning`,
   `write`, `echo`, `abort`, `fail` ; message d'une exception **levée** (`raise X("…")`) ; arguments nommés
   `detail`, `message`, `msg`, `error` (par exemple `HTTPException(detail="…")`). Pour une f-string, seules les
   parties fixes comptent ; une concaténation est recollée.
2. `allowed_messages()` liste les **messages autorisés** : tous les textes entre guillemets des faits actifs.
3. `message_errors()` accepte un message s'il **contient** un message autorisé, ou s'il n'est fait **que de mots
   présents dans les faits** ; les espaces réservés (`{x}`, `%s`) et les chaînes sans mot (séparateurs,
   nombres) sont ignorés. Sinon : erreur, avec les mots inconnus.

Les fichiers de test ne sont pas concernés (ils recopient les messages attendus). Le chapitre 10 montre le
résultat réel sur le cas 3, y compris ce que ce contrôle **laisse passer**.

## 7.4 Pourquoi ces contrôles sont fiables

- Ils sont **déterministes** : la même entrée donne toujours le même verdict, d'une exécution à l'autre et
  d'un modèle à l'autre.
- Ils sont **explicables** : chaque refus est une phrase qui cite l'identifiant, le texte fautif et la règle.
  C'est ce message, et lui seul, qui est renvoyé au modèle (« Corrige UNIQUEMENT ces points, sans rien ajouter
  d'autre »).
- Ils sont **testés hors ligne** (chapitre 17), sans clé ni réseau.
- Ils **ne coûtent aucun appel** : la vérification de l'archi 1 est gratuite.

# 8. La traçabilité de bout en bout

<figure class="diagram">
<!-- SVG:tracabilite.svg -->
<figcaption>Chaque étage ne peut citer que des identifiants de l'étage précédent, et une fonction en code le
vérifie. Les identifiants C-, B-, A- et FAIT- sont ceux de la démonstration du chapitre 10 ; REQ-, PLN- et T- sont
illustratifs.</figcaption>
</figure>

On peut ainsi remonter de n'importe quelle ligne de code jusqu'à une phrase source :

- le message `print("Salle déjà réservée")` de `src/reservation.py` est un **message autorisé** ;
- il vient du fait `FAIT-028`, dont la citation est un extrait exact de `B-016` ;
- `B-016` est la phrase du ticket « Alors la réservation est refusée avec le message "Salle déjà réservée" » ;
- la tâche qui a écrit le fichier (par exemple `T-003`) réalise une exigence (`REQ-001`) qui cite `FAIT-028`,
  et un élément de plan (`PLN-002`) qui sert cette exigence.

Dans l'autre sens, la règle « chaque fait est cité » garantit qu'aucune phrase source ne disparaît en route :
une réponse humaine (« bout à bout autorisé ») ne peut pas être perdue entre la pause et la spec, ce qui était
l'un des deux écarts de l'archi 0 (le format de date perdu).

# 9. La relecture humaine

## 9.1 Quand l'humain intervient

| Mode | Pauses |
|---|---|
| **usine** (défaut) | seulement sur conflit, question ouverte ou erreur persistante après les reprises |
| **supervisé** (`--supervised`, ou case décochée dans l'interface) | en plus, un point de contrôle à chaque étape : relecture du registre, spec, plan, analyse, chaque tâche, vérification |

Sur un ticket propre, le mode usine peut aller du brief au code testé **sans aucune pause**. Sur le cas 3, la
pause sur le registre est attendue : deux conflits et des questions.

## 9.2 Ce que l'humain voit et fait

Dans l'interface Streamlit, la boîte de décision affiche les alertes (avec leur gravité), les questions (un champ
de réponse par question), le fichier à relire, et une **liste à choix multiples des faits** : « Faits à écarter
du registre (conflit tranché, fait hors sujet) : ils ne seront plus utilisés ». Les boutons correspondent aux
actions : Répondre et reprendre, Corriger et reprendre, Accepter le risque (justification obligatoire),
Continuer (désactivé s'il reste une alerte bloquante), Arrêter.

En ligne de commande, la même décision se donne en JSON, ce qui permet aussi les tests non interactifs :

```bash
sdd-registre x --thread 3f9a1c2b --batch --decision \
  '{"action": "answer", "answers": {"QC-001": "La constitution prime : pas d authentification."},
    "remove_facts": ["FAIT-017"]}'
```

## 9.3 Le journal d'audit

`audit.md` garde une trace de **tout** : chaque contrôle (étape, alertes), chaque réparation déterministe
(faits refusés, sources recopiées, exigences ajoutées), chaque décision humaine (action, réponses, retour,
justification, faits écartés) et chaque décision **refusée** avec son motif. C'est le champ d'état `audit`, à
réducteur `operator.add`.

# 10. Démonstration réelle sur le cas 3 (sans LLM)

Ce chapitre ne décrit pas ce que le code « devrait » faire : il reproduit la **sortie réelle** des fonctions de
contrôle, appliquées au brief et à la constitution du cas 3 (réservation de salles). Le modèle n'est pas
appelé : les faits « proposés » sont écrits à la main pour montrer chaque cas, et le registre du point 4 est
celui qu'obtiendrait la couverture inverse si le modèle n'avait rien extrait. Le script est dans le dépôt,
`docs/livre/demo_cas3.py`, et peut être relancé par n'importe qui.

<!-- INCLUDE:demo-cas3.md -->

Ce qu'il faut retenir de cette démonstration :

- les **deux pièges** du cas 3 (authentification et e-mail) sont trouvés **par du code**, avant toute
  génération, et ce sont les seuls conflits signalés ;
- une citation reformulée (« La salle est déjà réservée ») et un énoncé qui ajoute des règles (« du lundi au
  vendredi, maximum 2 heures ») sont **refusés**, avec un motif précis renvoyé au modèle ;
- un message inventé (« Erreur : salle introuvable ») est refusé **dans la spec et dans le code** ;
- en revanche, le contrôle des messages est **lexical** : un message composé de mots du registre
  (« Salle réservée ») ou qui **contient** un message autorisé (« Erreur : Salle inconnue ») passe. Et le nom
  « Atlas », entre guillemets dans le scénario, est compté comme message autorisé. Ces limites sont discutées au
  chapitre 14.

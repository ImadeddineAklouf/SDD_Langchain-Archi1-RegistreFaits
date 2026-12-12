"""Contrôles de code déterministes (aucun LLM), communs à toutes les étapes de l'archi 1.

Fabrique d'alertes à empreinte stable (même problème = même id, pour accepter un risque une seule fois),
contrôles du code produit par une tâche (périmètre, syntaxe, dépendances non sourcées, fichiers de données
inventés, tests factices, SQLite « :memory: »), contrôle des tests, et validation de la décision humaine.
"""
from __future__ import annotations

import ast
import hashlib
import re
import sys

from .models import Alert, Implementation, SourceStatement, TaskList
from .validators import _norm, is_test_file, validate_implementation

DEFAULT_REDO = {"facts": "detect_conflicts", "spec": "specify", "plan": "plan", "analyze": "tasks", "impl": "implement",
                "verify": "fix"}
SEVERITY_RANK = {"blocking": 0, "warning": 1, "info": 2}

# Fichiers de données : leur nom et leur format sont des choix fonctionnels, ils doivent venir d'une source.
FORMAT_WORDS = {
    "json": ["json"], "csv": ["csv"], "tsv": ["tsv"], "db": ["sqlite", "base de données", "database"],
    "sqlite": ["sqlite"], "sqlite3": ["sqlite"], "yaml": ["yaml"], "yml": ["yaml", "yml"], "xml": ["xml"],
    "txt": ["texte", "txt", "text"], "ini": ["ini"], "cfg": ["cfg"], "toml": ["toml"],
    "parquet": ["parquet"], "xlsx": ["excel", "xlsx"],
}
_DATAFILE = re.compile(r"^[\w./-]*\w\.(" + "|".join(FORMAT_WORDS) + r")$", re.I)
_IDS = re.compile(r"\b(?:[BCAF]-\d{3}|REQ-\d{3}|PLN-\d{3}|T-\d{3}|QP?-\d{3})\b")


# --------------------------------------------------------------------------- #
# Fabrique d'alertes
# --------------------------------------------------------------------------- #
def make_alert(code: str, severity: str, stage: str, message: str, refs=(), redo: str | None = None,
               key: str | None = None, origin: str = "déterministe", question: dict | None = None) -> dict:
    """Crée une alerte avec une empreinte stable : même problème => même id (pour l'acceptation du risque)."""
    fp = hashlib.sha1(f"{code}|{_norm(key or message)}".encode()).hexdigest()[:8]
    return Alert(
        id=f"AL-{fp}", code=code, severity=severity, stage=stage, message=message,
        refs=sorted(set(refs)), redo=redo or DEFAULT_REDO[stage], origin=origin, question=question,
    ).model_dump()


def _from_errors(errors: list[str], stage: str, code: str, redo: str) -> list[dict]:
    out = []
    for e in errors:
        c = "REPONSE_IGNOREE" if "réponse humaine" in e else code
        out.append(make_alert(c, "blocking", stage, e, _IDS.findall(e), redo))
    return out


def _sources(a: dict) -> list[SourceStatement]:
    return [SourceStatement.model_validate(s) for s in a.get("sources", [])]


def _source_text(a: dict) -> str:
    return " ".join(_norm(s["text"]) for s in a.get("sources", []))


# --------------------------------------------------------------------------- #
# Contrôles déterministes réutilisables
# --------------------------------------------------------------------------- #
def open_question_alerts(stage: str, questions: list[dict], redo: str) -> list[dict]:
    """Toute question ouverte est BLOQUANTE : sans réponse, l'IA devrait deviner."""
    return [
        make_alert(
            "QUESTION_OUVERTE", "blocking", stage,
            f"{q['id']} sans réponse : « {q['question']} ». Continuer obligerait l'IA à deviner.",
            [q["id"], *q.get("source_ids", [])], redo, key=q["question"], question=q,
        )
        for q in questions
    ]


def all_open_questions(a: dict) -> list[tuple[dict, str]]:
    """Questions encore ouvertes (spec/clarify puis plan), avec le nœud qui doit les intégrer."""
    qs = [(q, "specify") for q in a.get("clarifications") or []]
    qs += [(q, "plan") for q in (a.get("plan") or {}).get("open_questions", [])]
    return qs


def _all_open_question_alerts(stage: str, a: dict) -> list[dict]:
    out = []
    for q, redo in all_open_questions(a):
        out += open_question_alerts(stage, [q], redo)
    return out


def data_file_alerts(stage: str, names: dict[str, list[str]], a: dict, allowed: set[str], redo: str) -> list[dict]:
    """Un fichier de données (x.json, x.csv…) doit être nommé, ou au moins son format, dans une source."""
    text = _source_text(a)
    out = []
    for name, refs in sorted(names.items()):
        base = name.rsplit("/", 1)[-1].lower()
        if name in allowed or base in allowed or base in text:
            continue
        ext = base.rsplit(".", 1)[-1]
        if any(w in text for w in FORMAT_WORDS.get(ext, [ext])):
            out.append(make_alert(
                "NOM_FICHIER_CHOISI", "warning", stage,
                f"Le format .{ext} est demandé par une source, mais le nom « {name} » est un choix de l'IA : à valider.",
                refs, redo, key=f"{name}"))
        else:
            out.append(make_alert(
                "FICHIER_NON_SOURCE", "blocking", stage,
                f"Le fichier de données « {name} » (format .{ext}) n'est demandé par aucune source : invention.",
                refs, redo, key=f"{name}"))
    return out


def _imports(code: str) -> set[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {n.name.split(".")[0] for n in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods.add(node.module.split(".")[0])
    return mods


def _string_literals(code: str) -> set[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    return {n.value.strip() for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def _local_modules(paths) -> set[str]:
    mods = set()
    for p in paths:
        for part in p.split("/"):
            mods.add(part.removesuffix(".py"))
    return mods


# --------------------------------------------------------------------------- #
# Contrôles par étape (entrée : instantané des artefacts du graphe SDD)
# --------------------------------------------------------------------------- #
def _fake_tests(code: str) -> list[str]:
    """Fonctions de test qui ne vérifient rien : aucun assert (hors `assert True`), aucun pytest.raises."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    fake = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            real = False
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assert) and not (isinstance(sub.test, ast.Constant) and sub.test.value):
                    real = True
                elif isinstance(sub, ast.Attribute) and sub.attr in ("raises", "expect"):
                    real = True
                elif isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute) and \
                        sub.func.attr.startswith(("assert", "to_", "expect")):
                    real = True
            if not real:
                fake.append(node.name)
    return fake


_FUNCTION_FIXTURES = {"tmp_path", "monkeypatch", "capsys", "capfd", "caplog", "tmpdir", "page", "context"}


def _scope_mismatch(code: str) -> list[str]:
    """Fixtures de portée session/module qui demandent une fixture de portée fonction (tmp_path…) : pytest les
    refuse (ScopeMismatch) et TOUS les tests qui en dépendent tombent, sans que le code soit en cause."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for dec in node.decorator_list:
            if isinstance(dec, ast.Call) and "fixture" in ast.unparse(dec.func):
                scope = next((k.value.value for k in dec.keywords if k.arg == "scope"
                              and isinstance(k.value, ast.Constant)), "function")
                bad = sorted({a.arg for a in node.args.args} & _FUNCTION_FIXTURES)
                if scope in ("session", "module", "package", "class") and bad:
                    out.append(f"la fixture {node.name} (scope=\"{scope}\") utilise {', '.join(bad)}, de portée "
                               "fonction : pytest la refuse (ScopeMismatch). Utiliser tmp_path_factory, ou la portée "
                               "fonction.")
    return out


def check_impl(a: dict, require_tests: bool = False) -> list[dict]:
    tl = TaskList.model_validate(a["tasks"])
    impl = Implementation.model_validate(a["impl"])
    tid = impl.task_id
    alerts = _from_errors(validate_implementation(impl, tl, a["task_id"]), "impl", "IMPL_INVALIDE", "implement")
    text = _source_text(a)
    tech = " ".join(_norm(t["name"]) for t in (a.get("plan") or {}).get("tech_choices", []))
    declared = {f for t in tl.tasks for f in t.files}
    local = _local_modules(declared | set(a.get("written") or []))
    stdlib_used: set[str] = set()
    literals: dict[str, list[str]] = {}
    for fc in impl.files:
        if not fc.path.endswith(".py"):
            continue
        if is_test_file(fc.path):
            for msg in _scope_mismatch(fc.content):
                alerts.append(make_alert("FIXTURE_INVALIDE", "blocking", "impl", f"{fc.path} : {msg}", [tid],
                                         "implement", key=f"{fc.path}|{msg}"))
            for name in _fake_tests(fc.content):
                alerts.append(make_alert(
                    "TEST_FACTICE", "blocking", "impl",
                    f"{fc.path} : le test {name} ne vérifie rien (aucune assertion réelle). Un test doit appeler le "
                    "code et vérifier le résultat attendu par la source.", [tid], "implement", key=f"{fc.path}|{name}"))
            if re.search(r"""["']:memory:["']""", fc.content):
                alerts.append(make_alert(
                    "BASE_MEMOIRE_VIDE", "blocking", "impl",
                    f"{fc.path} utilise une base SQLite « :memory: » : elle est vide à chaque nouvelle connexion, le "
                    "code testé n'y verra pas les tables. Utiliser un fichier temporaire (fixture tmp_path).",
                    [tid], "implement", key=f"{fc.path}|memory"))
        for mod in sorted(_imports(fc.content)):
            if mod in local or mod == "__future__":
                continue
            if mod in sys.stdlib_module_names:
                stdlib_used.add(mod)
            elif not re.search(rf"\b{re.escape(mod.lower())}\b", text + " " + tech):
                alerts.append(make_alert(
                    "DEPENDANCE_NON_SOURCEE", "blocking", "impl",
                    f"{fc.path} importe « {mod} », une bibliothèque externe qu'aucune source n'autorise.",
                    [tid], "implement", key=f"{fc.path}|{mod}"))
        for lit in _string_literals(fc.content):
            if _DATAFILE.match(lit):
                literals.setdefault(lit, []).append(tid)
    allowed = declared | {f.rsplit("/", 1)[-1].lower() for f in declared}
    alerts += data_file_alerts("impl", literals, a, allowed, "implement")
    if stdlib_used:
        alerts.append(make_alert("BIBLIOTHEQUE_STANDARD", "info", "impl",
                                 f"{tid} utilise la bibliothèque standard : {', '.join(sorted(stdlib_used))}.", [tid], "implement"))
    return alerts + _all_open_question_alerts("impl", a)


def check_verify(a: dict, require_tests: bool = False) -> list[dict]:
    v = a.get("verify") or {}
    alerts = []
    if v.get("env_error"):
        alerts.append(make_alert("ENVIRONNEMENT_TESTS", "blocking", "verify",
                                 f"Les tests n'ont pas pu s'exécuter : problème d'environnement, pas de code. "
                                 f"{v['env_error']}", [], "verify", key="tests-env"))
    elif not v.get("passed", False):
        tail = "\n".join((v.get("output") or "").strip().splitlines()[-6:])
        alerts.append(make_alert("TESTS_EN_ECHEC", "blocking", "verify",
                                 f"Les tests échouent malgré les corrections automatiques :\n{tail}", [], "fix",
                                 key="tests"))
    elif require_tests and not v.get("ran", False):
        alerts.append(make_alert("AUCUN_TEST", "warning", "verify",
                                 "La constitution exige des tests, mais aucun test n'a été exécuté.", [], "tasks"))
    return alerts


def consolidate_alerts(alerts: list[dict], accepted: list[str]) -> list[dict]:
    """Dédoublonne, rétrograde en info les risques déjà acceptés, trie par gravité."""
    seen, out = set(), []
    for al in alerts:
        if al["id"] in seen:
            continue
        seen.add(al["id"])
        if al["id"] in accepted and al["severity"] != "info":
            al = {**al, "severity": "info", "accepted": True}
        out.append(al)
    return sorted(out, key=lambda x: (SEVERITY_RANK[x["severity"]], x["code"],
                                      (x.get("question") or {}).get("id", ""), x["id"]))


def check_decision(action: str, answers: dict, feedback: str, justification: str, alerts: list[dict]) -> str | None:
    """Renvoie un message d'erreur si la décision ne traite pas correctement les alertes, sinon None."""
    active = [a for a in alerts if a["severity"] != "info"]
    blocking = [a for a in active if a["severity"] == "blocking"]
    qids = {a["question"]["id"] for a in active if a.get("question")}
    if action == "continue" and blocking:
        return ("Impossible de continuer : des alertes bloquantes doivent être traitées (répondre, corriger, "
                "accepter le risque avec une justification, ou arrêter).")
    if action == "accept_risk" and not justification.strip():
        return "Accepter un risque exige une justification écrite (elle est tracée dans le journal d'audit)."
    if action == "answer":
        if not answers:
            return "Aucune réponse saisie."
        unknown = sorted(set(answers) - qids)
        if unknown:
            return f"Réponse à une question inconnue : {', '.join(unknown)}."
    if action == "correct" and not feedback.strip():
        return "Décrivez la correction attendue."
    return None

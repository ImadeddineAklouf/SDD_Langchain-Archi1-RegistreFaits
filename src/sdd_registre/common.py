"""Briques communes du graphe : JSON compact, fichiers du projet, réponses humaines en sources, tests (pytest)."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .ingest import split_statements
from .validators import is_test_file


_QWORDS = {"quel", "quell", "comment", "doit", "doiven", "utilis", "progra", "faut", "etre", "attend", "lorsqu",
           "faire", "quoi", "combie", "exacte", "exact"}


def _qstems(text: str) -> set[str]:
    from .validators import _tokens

    return {w[:6] for w in _tokens(text)} - _QWORDS


def same_question(a: str, b: str) -> bool:
    """Deux questions disent-elles la même chose ? Filtre déterministe et prudent (mots porteurs de sens,
    tronqués à 6 lettres) : l'une est contenue dans l'autre (≥ 3 mots communs, 80 %), ou Jaccard ≥ 0,5."""
    A, B = _qstems(a), _qstems(b)
    if not A or not B:
        return False
    common = len(A & B)
    return common / len(A | B) >= 0.5 or (common >= 3 and common / min(len(A), len(B)) >= 0.8)


def _dump(obj) -> str:
    """JSON compact : même contenu, sans indentation (des centaines de tokens de moins par appel, ce qui
    compte face aux limites par minute des offres gratuites, ex. 8 000 tokens chez Groq)."""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _fmt_files(files: dict[str, str]) -> str:
    """Fichiers du projet en texte brut (un bloc par fichier) plutôt qu'en JSON : le code n'est pas alourdi
    par l'échappement des retours à la ligne et des guillemets, et reste identique au caractère près."""
    if not files:
        return "(aucun)"
    return "\n".join(f"===== {path} =====\n{content}" for path, content in files.items())


def _add_human_input(state: SDDState, answers: dict[str, str], feedback: str, open_questions: list[dict]) -> list[dict]:
    """Transforme réponses/retours humains en sources citables (A-xxx / F-xxx)."""
    sources = list(state["sources"])
    qtext = {q["id"]: q["question"] for q in open_questions}
    n_a = sum(1 for s in sources if s["origin"] == "answer") + 1
    for qid, answer in sorted(answers.items()):
        sources.append({"id": f"A-{n_a:03d}", "text": f"{qtext.get(qid, qid)} Réponse : {answer}", "origin": "answer"})
        n_a += 1
    if feedback.strip():
        n_f = sum(1 for s in sources if s["origin"] == "feedback") + 1
        sources += [s.model_dump() for s in split_statements(feedback, "F", "feedback", start=n_f)]
    return sources


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_workspace(ws: Path) -> dict[str, str]:
    if not ws.exists():
        return {}
    return {
        str(p.relative_to(ws)): p.read_text(encoding="utf-8", errors="replace")
        for p in sorted(ws.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts
    }


def run_tests(ws: Path, timeout: int | None = None) -> dict:
    """Exécute pytest dans le workspace. Déterministe côté pipeline : seul le code testé varie.

    Les dépendances du code généré sont d'abord installées dans un environnement de test isolé (testenv) ;
    un module manquant connu ou une installation impossible est un problème d'ENVIRONNEMENT (clé env_error) :
    il n'est pas envoyé au modèle comme un bug à corriger."""
    from . import testenv
    from .llm import _progress

    has_tests = any(is_test_file(f) and f.rsplit("/", 1)[-1].startswith("test_") for f in _read_workspace(ws))
    if not has_tests:
        return {"passed": True, "ran": False, "output": "Aucun fichier de test dans le workspace."}
    timeout = timeout or int(os.getenv("SDD_TEST_TIMEOUT", "300"))
    python, env_error = testenv.ensure(ws, _progress)
    if env_error:
        return {"passed": False, "ran": False, "output": env_error, "env_error": env_error}
    env = {**os.environ, "PYTHONPATH": f"{ws}{os.pathsep}{ws / 'src'}", "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("VIRTUAL_ENV", None)
    if busy := testenv.busy_ports(ws):  # port déjà pris AVANT les tests : ni le code ni le modèle n'y peuvent rien
        msg = (f"Port(s) {', '.join(map(str, busy))} déjà occupé(s) par un autre programme (serveur resté ouvert ?) : "
               f"les tests ne peuvent pas démarrer l'application. Arrêtez-le (macOS/Linux : "
               f"`lsof -ti :{busy[0]} | xargs kill`), puis reprenez.")
        return {"passed": False, "ran": False, "output": msg, "env_error": msg}
    _progress("Tests : exécution de pytest sur le code généré…")
    # groupe de processus dédié : tout ce que les tests démarrent (serveur…) est arrêté à la fin
    code, out = testenv.run_isolated([python, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--no-header"],
                                     ws, env, timeout)
    out = out[-6000:]
    if code is None:
        return {"passed": False, "ran": True, "output": f"Délai dépassé ({timeout}s).\n{out}"}
    if code == 5:  # code pytest « aucun test collecté »
        return {"passed": True, "ran": False, "output": out}
    res = {"passed": code == 0, "ran": True, "output": out}
    if code != 0 and (problem := testenv.environment_problem(out, ws)):
        res["env_error"] = problem
    return res

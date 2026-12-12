"""Pilotage pas à pas du graphe, partagé par l'interface web (sans dépendance à Streamlit).

`advance()` exécute le graphe jusqu'à la prochaine pause (conflit, question ou erreur : interrupt) ou jusqu'à la fin,
en signalant chaque nœud terminé. Elle n'ajoute aucune donnée : elle ne fait que transmettre
l'entrée initiale (brief + constitution) ou la décision humaine (`Command(resume=...)`).
"""
from __future__ import annotations

from typing import Any, Callable

from langgraph.types import Command

# Les étapes de spec-kit et les nœuds du graphe qui les réalisent. Clarify a lieu à la relecture du registre,
# avant specify ; aucun LLM vérificateur : la pause (porte humaine) n'a lieu que sur conflit, question ou erreur.
STEPS: list[tuple[str, str]] = [
    ("sources", "1. Constitution + brief"),
    ("facts", "2. Registre de faits (+ clarify)"),
    ("specify", "3. Specify"),
    ("plan", "4. Plan"),
    ("tasks", "5. Tasks"),
    ("analyze", "6. Analyze"),
    ("implement", "7. Implement"),
    ("gate", "👤 Relecture / pause"),
]
NODE_TO_STEP = {
    "sources": "sources",
    "extract_facts": "facts",
    "check_verbatim": "facts",
    "clarify": "facts",
    "detect_conflicts": "facts",
    "specify": "specify",
    "plan": "plan",
    "tasks": "tasks",
    "analyze": "analyze",
    "implement": "implement",
    "apply_impl": "implement",
    "verify": "implement",
    "fix": "implement",
    "gate": "gate",
}


STAGE_TITLES = {
    "facts": "Registre de faits (conflits, questions)",
    "spec": "Spécification (specify + clarify)",
    "plan": "Plan technique",
    "analyze": "Tâches et analyse croisée spec ↔ plan ↔ tâches",
    "impl": "Implémentation de la tâche",
    "verify": "Vérification (tests)",
}
ACTIONS = {
    "continue": "continuer", "answer": "répondre", "correct": "corriger",
    "accept_risk": "accepter le risque", "abort": "arrêter", "invalid": "décision refusée",
}


def summarize(node: str, update: dict[str, Any] | None) -> str:
    """Résumé lisible d'une mise à jour d'état (purement descriptif)."""
    u = update or {}
    if node == "sources":
        return f"{len(u.get('sources', []))} source(s) découpée(s) (constitution + brief), sans LLM"
    if node == "extract_facts":
        n = len((u.get("registry_raw") or {}).get("facts", []))
        return f"{n} fait(s) proposé(s), {len(u.get('extract_errors', []))} citation(s) encore refusée(s)"
    if node == "check_verbatim":
        f = u.get("facts", [])
        return (f"{len(f)} fait(s) gardé(s), {len(u.get('facts_refused', []))} refusé(s), "
                f"{sum(1 for x in f if x.get('by') == 'couverture inverse')} repris mot pour mot")
    if node == "clarify":
        return f"{len(u.get('questions', []))} question(s) à poser (clarify + documents non fournis)"
    if node == "detect_conflicts":
        return (f"{len(u.get('conflicts', []))} conflit(s), {len(u.get('questions', []))} question(s)"
                + (" : registre figé" if u.get("frozen") else " : relecture humaine"))
    if node == "specify":
        n = len(u.get("spec", {}).get("requirements", []))
        return f"{n} exigence(s), {len(u.get('spec_errors', []))} erreur(s) de validation restante(s)"
    if node == "plan":
        p = u.get("plan", {})
        return f"{len(p.get('items', []))} élément(s) de plan, {len(u.get('plan_errors', []))} erreur(s)"
    if node == "tasks":
        return f"{len(u.get('tasks', {}).get('tasks', []))} tâche(s), {len(u.get('tasks_errors', []))} erreur(s)"
    if node == "analyze":
        a = u.get("analysis", {})
        return f"{len(a.get('errors', []))} erreur(s), {len(a.get('warnings', []))} avertissement(s)"
    if node == "implement":
        impl = u.get("impl", {})
        files = ", ".join(f["path"] for f in impl.get("files", []))
        return f"{impl.get('task_id', '?')} → {files or 'aucun fichier'}"
    if node == "verify":
        v = u.get("verify", {})
        if not v.get("ran", True):
            return "aucun test à lancer"
        return "tests OK" if v.get("passed") else "tests en échec"
    if node == "fix":
        return f"tentative de correction n°{u.get('fix_attempts', '?')}"
    if node == "apply_impl":
        return "fichiers écrits dans le workspace"
    if node == "gate":
        return f"décision humaine : {ACTIONS.get(u.get('decision', ''), u.get('decision', '?'))}"
    return ""


def advance(graph, inp, cfg: dict, on_update: Callable[[str, dict], None] | None = None,
            on_progress: Callable[[str], None] | None = None) -> dict | None:
    """Exécute jusqu'au prochain interrupt. Renvoie sa charge utile, ou None si le graphe est terminé.

    `inp` vaut l'entrée initiale ({brief, constitution}), un `Command(resume=...)`, ou None pour
    reprendre une session existante depuis son checkpoint. Deux flux standard de LangGraph :
    « updates » (un nœud vient de finir) et « custom » (progression pendant un nœud : appels au modèle).
    """
    for mode, chunk in graph.stream(inp, cfg, stream_mode=["updates", "custom"]):
        if mode == "custom":
            if on_progress and isinstance(chunk, dict) and "progress" in chunk:
                on_progress(chunk["progress"])
            continue
        for node, update in chunk.items():
            if node != "__interrupt__" and on_update:
                on_update(node, update or {})
    snap = graph.get_state(cfg)
    return snap.interrupts[0].value if snap.interrupts else None


def current_pending(graph, cfg: dict) -> dict | None:
    """Pause RÉELLEMENT en attente dans le checkpoint (ou None). Après une erreur en cours de run, le graphe
    n'est plus en pause : il ne faut surtout pas réafficher l'ancienne boîte d'alertes (les réponses saisies
    une seconde fois seraient envoyées à un graphe qui n'attend plus de décision)."""
    snap = graph.get_state(cfg)
    return snap.interrupts[0].value if snap.interrupts else None


def resume(graph, cfg: dict, review: dict, on_update=None, on_progress=None) -> dict | None:
    """Transmet la décision humaine (continue / answer / correct / accept_risk / abort, remove_facts) à la porte."""
    return advance(graph, Command(resume=review), cfg, on_update, on_progress)

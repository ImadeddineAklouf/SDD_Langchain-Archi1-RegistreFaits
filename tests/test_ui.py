"""Tests hors ligne de l'interface web : pilotage pas à pas (runner) et application Streamlit (AppTest)."""
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import MemorySaver

from sdd_registre.graph import SUPERVISED, build_graph
from sdd_registre.runner import NODE_TO_STEP, STEPS, advance, resume, summarize
from test_pipeline import BRIEF, CONSTITUTION, GOOD_REG, IMPL, PLAN, SPEC, TASKS, FakeLLM

DECISION = {"action": "answer", "remove_facts": ["FAIT-005"],
            "answers": {"QC-001": "La constitution prime : pas d'authentification.", "Q-001": "« Salle inconnue »"}}


def scripted_llm():
    from sdd_registre.models import Clarifications
    return FakeLLM({"FactRegistry": [GOOD_REG], "Clarifications": [Clarifications()], "Spec": [SPEC], "Plan": [PLAN], "TaskList": [TASKS],
                    "Implementation": [IMPL]})


def test_every_graph_node_maps_to_a_step(tmp_path):
    nodes = set(build_graph(scripted_llm(), tmp_path).get_graph().nodes) - {"__start__", "__end__"}
    assert nodes == set(NODE_TO_STEP)
    assert set(NODE_TO_STEP.values()) == {k for k, _ in STEPS}


def test_runner_reports_nodes_and_pauses(tmp_path):
    g = build_graph(scripted_llm(), tmp_path, checkpointer=MemorySaver(), checkpoints=SUPERVISED)
    cfg = {"configurable": {"thread_id": "ui"}}
    seen = []
    pending = advance(g, {"brief": BRIEF, "constitution": CONSTITUTION}, cfg,
                      lambda n, u: seen.append((n, summarize(n, u))))
    assert [n for n, _ in seen] == ["sources", "extract_facts", "check_verbatim", "clarify", "detect_conflicts"]
    assert seen[4][1].startswith("1 conflit(s), 1 question(s)")
    stages = [pending["stage"]]
    pending = resume(g, cfg, DECISION, lambda n, u: seen.append((n, summarize(n, u))))
    while pending:  # mode supervisé : une pause par étape
        stages.append(pending["stage"])
        pending = resume(g, cfg, {"action": "continue"}, lambda n, u: seen.append((n, summarize(n, u))))
    assert stages == ["facts", "facts", "spec", "plan", "analyze", "impl", "verify"]
    assert ("verify", "aucun test à lancer") in seen
    assert (tmp_path / "workspace/src/salles.py").exists()


def _app(tmp_path, monkeypatch, llm):
    pytest.importorskip("streamlit")
    from streamlit.testing.v1 import AppTest

    import sdd_registre.llm
    import sdd_registre.ui

    monkeypatch.setenv("SDD_UI_OUT", str(tmp_path))
    monkeypatch.setattr(sdd_registre.llm, "get_llm", lambda *a, **k: llm)
    monkeypatch.setattr(sdd_registre.llm, "get_fallback_llm", lambda: None)
    monkeypatch.setattr(sdd_registre.llm, "ollama_models", lambda: ["qwen3:14b"])
    monkeypatch.setattr(sdd_registre.llm, "gemini_models",
                        lambda: ["gemini-2.5-flash", "gemini-3.8-flash", "gemini-3.5-flash-lite"])
    for v in ("SDD_PROVIDER", "SDD_MODEL"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "test")
    import dotenv

    monkeypatch.setattr(dotenv, "load_dotenv", lambda *a, **k: False)
    for v in ("SDD_FALLBACK_PROVIDER", "SDD_FALLBACK_MODEL", "GROQ_API_KEY"):
        monkeypatch.delenv(v, raising=False)
    return AppTest.from_file(sdd_registre.ui.__file__, default_timeout=30).run()


def test_streamlit_review_registry_then_finish(tmp_path, monkeypatch):
    llm = scripted_llm()
    at = _app(tmp_path, monkeypatch, llm)
    assert not at.exception, at.exception
    assert at.selectbox[0].value == "gemini" and at.selectbox[1].value == "gemini-3.5-flash-lite"
    assert any(s.value.startswith("📒 Registre de faits") for s in at.sidebar.subheader)
    assert not at.sidebar.warning
    next(c for c in at.checkbox if c.label.startswith("Exiger une tâche de test")).uncheck()
    at.text_area[0].set_value(BRIEF)
    at.text_area[1].set_value(CONSTITUTION)
    next(b for b in at.button if "Lancer" in b.label).click().run()
    assert not at.exception, at.exception
    assert any("Conflit brief ↔ constitution" in e.value for e in at.error)
    assert llm.calls["Spec"] == 0  # rien n'est généré avant la relecture du registre
    assert next(b for b in at.button if "Continuer" in b.label).disabled  # conflit bloquant
    at.multiselect[0].select(next(o for o in at.multiselect[0].options if o.startswith("FAIT-005")))
    for qid, text in DECISION["answers"].items():
        next(t for t in at.text_input if t.label.startswith(qid)).set_value(text)
    next(b for b in at.button if "Répondre" in b.label).click().run()
    assert not at.exception, at.exception
    assert any("Workflow terminé" in s.value for s in at.success)
    assert not at.get("help_info"), "un objet Streamlit est affiché par la « magic » (doc DeltaGenerator)"
    thread = next(Path(tmp_path).iterdir())
    assert "écarté" in (thread / "registre.md").read_text()
    assert "Salle inconnue" in (thread / "workspace/src/salles.py").read_text()
    assert (thread / "audit.md").exists()

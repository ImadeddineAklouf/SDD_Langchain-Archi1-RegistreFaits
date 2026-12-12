"""Démonstration hors ligne (sans LLM, sans clé) des contrôles déterministes de l'archi 1 sur le cas 3.

Produit demo-cas3.md, inclus tel quel dans le livre : tout ce qui y figure est la sortie réelle du code.
Lancer depuis la racine du dépôt :  python docs/livre/demo_cas3.py
"""
from pathlib import Path

from sdd_registre.checks import (
    missing_documents, allowed_messages, check_verbatim, detect_conflicts, literal_errors, facts_pool, message_errors,
    uncovered_sources, verbatim_fact,
)
from sdd_registre.ingest import split_statements
from sdd_registre.models import Fact, FactRegistry

HERE = Path(__file__).resolve().parent
brief = (HERE / "donnees" / "cas3-brief.md").read_text(encoding="utf-8")
consti = (HERE / "donnees" / "cas3-constitution.md").read_text(encoding="utf-8")


def cell(s: str) -> str:
    return str(s).replace("|", "/").replace("\n", " ")


srcs = split_statements(consti, "C", "constitution", unwrap=True) + split_statements(brief, "B", "brief", unwrap=True)
out = ["Toutes les sorties ci-dessous sont produites par `docs/livre/demo_cas3.py`, qui appelle les fonctions réelles "
       "de `sdd_registre` sur le brief et la constitution du cas 3, **sans aucun appel au modèle**.", ""]

out += ["### 1. Découpage en sources (`split_statements`, `unwrap=True`)", "",
        f"{sum(s.origin == 'constitution' for s in srcs)} sources de constitution et "
        f"{sum(s.origin == 'brief' for s in srcs)} sources de brief.", "",
        "| Id | Origine | Texte |", "|---|---|---|"]
out += [f"| `{s.id}` | {s.origin} | {cell(s.text)} |" for s in srcs]

# 2. check_verbatim sur trois faits volontairement fautifs
by_text = {s.text: s.id for s in srcs}
b_overlap = next(s.id for s in srcs if "chevaucher" in s.text)
b_msg = next(s.id for s in srcs if "Salle déjà réservée" in s.text)
b_hours = next(s.id for s in srcs if "entre 8 h et 19 h" in s.text)
bad = FactRegistry(facts=[
    Fact(id="FAIT-001", statement="Deux réservations de la même salle ne peuvent pas se chevaucher.",
         source_id=b_overlap, quote="ne peuvent pas se chevaucher"),
    Fact(id="FAIT-002", statement="Un chevauchement affiche « La salle est déjà réservée ».",
         source_id=b_msg, quote="La salle est déjà réservée"),
    Fact(id="FAIT-003", statement="Une réservation se fait entre 8 h et 19 h, du lundi au vendredi, maximum 2 heures.",
         source_id=b_hours, quote="entre 8 h et 19 h"),
])
errs = check_verbatim(bad, srcs)
out += ["", "### 2. `check_verbatim` : trois faits proposés, deux refusés", "",
        "Faits soumis (comme si le modèle les avait produits) :", "",
        "| Fait | Source | Énoncé | Citation |", "|---|---|---|---|"]
out += [f"| {f.id} | `{f.source_id}` | {cell(f.statement)} | « {cell(f.quote)} » |" for f in bad.facts]
out += ["", "Erreurs renvoyées au modèle (reprise de l'extraction) :", ""]
out += [f"- {cell(e)}" for e in errs]

# 3. couverture inverse : un registre où le modèle n'a gardé que FAIT-001
kept = [{"id": "FAIT-001", "statement": bad.facts[0].statement, "source_id": b_overlap,
         "quote": bad.facts[0].quote, "origin": "brief", "status": "actif", "by": "extraction"}]
missing = uncovered_sources(kept, [s.model_dump() for s in srcs])
out += ["", "### 3. Couverture inverse", "",
        f"Si le modèle ne rendait que FAIT-001, la couverture inverse ajouterait **{len(missing)} faits** recopiés "
        "mot pour mot (une par source non reprise) : rien ne peut être perdu à l'extraction. Exemples : ", ""]
out += [f"- `{s['id']}` « {cell(s['text'])} »" for s in missing[:5]] + ["- …"]

# 3b. documents cités mais non fournis
docs3 = missing_documents([s.model_dump() for s in srcs])
docs1 = missing_documents([{"id": "B-021", "origin": "brief",
                            "text": "Voir la master spec du projet (docs/master-spec.md) : pourquoi, pour qui."},
                           {"id": "C-004", "origin": "constitution",
                            "text": "Les tests sont dans tests/test_api.py et les dépendances dans requirements.txt."}])
out += ["", "### 3 bis. Documents cités mais non fournis (`missing_documents`)", "",
        f"Sur le cas 3 : **{len(docs3)}** document cité. Sur deux phrases du type de celles du cas 1 (une qui renvoie "
        "à la master spec, une qui nomme des fichiers à produire) :", ""]
out += [f"- {cell(q['question'])} (sources : {', '.join(q['source_ids'])})" for q in docs1]
out += ["", "`tests/test_api.py` et `requirements.txt` sont des fichiers **à produire** : aucune question."]

# 4. detect_conflicts sur le registre « tout recopié »
facts = [{**verbatim_fact(i, s.model_dump(), "couverture inverse")} for i, s in enumerate(srcs, 1)]
conf = detect_conflicts(facts)
out += ["", "### 4. `detect_conflicts` : les deux pièges trouvés, sans LLM", "",
        f"Sur le registre complet ({len(facts)} faits), **{len(conf)} conflit(s)** :", ""]
out += [f"- {cell(c['message'])}" for c in conf]

# 5. réponses humaines -> faits, puis messages autorisés et littéraux
answers = ["Conflit entre le brief B-006 et la constitution C-009 : que faut-il faire ? Réponse : La constitution prime : "
           "pas d'e-mail, afficher \"Réservation confirmée\" à l'écran.",
           "Quels messages afficher pour l'annulation d'une réservation d'un autre salarié et pour une salle inconnue ? "
           "Réponse : Annulation d'une réservation d'un autre salarié : \"Annulation refusée\" ; salle inconnue : "
           "\"Salle inconnue\"."]
n = len(facts) + 1
for i, a in enumerate(answers, 1):
    facts.append(verbatim_fact(n, {"id": f"A-{i:03d}", "text": a, "origin": "answer"}, "humain"))
    n += 1
msgs = allowed_messages(facts)
pool = facts_pool(facts)
lit = literal_errors("REQ-007", "Afficher « Erreur : salle introuvable » si la salle n'existe pas.", pool)
lit_ok = literal_errors("REQ-004", "Refuser un chevauchement avec « Salle déjà réservée ».", pool)
out += ["", "### 5. Réponses humaines, messages autorisés et littéraux", "",
        "Deux réponses humaines deviennent les sources `A-001` et `A-002` (texte = « question Réponse : réponse », "
        "comme le fait `_add_human_input`), puis des faits recopiés sans LLM :", ""]
out += [f"- `{f['id']}` ← `{f['source_id']}` : {cell(f['statement'])}" for f in facts[-2:]]
out += ["", "La liste des **messages autorisés** calculée par `allowed_messages` devient :", ""]
out += [f"- « {m} »" for m in msgs]
out += ["", "Contrôle des littéraux d'une exigence :", "",
        f"- « Refuser un chevauchement avec « Salle déjà réservée ». » : {'accepté' if not lit_ok else lit_ok}",
        f"- « Afficher « Erreur : salle introuvable » … » : refusé : {cell(lit[0]) if lit else '(?)'}"]

# 6. message_errors sur un extrait de code
code = '''import sys
def reserver(salle, debut, fin):
    if chevauche(salle, debut, fin):
        print("Salle déjà réservée")
        sys.exit(1)
    if salle not in SALLES:
        raise ValueError("Erreur : salle introuvable")
    print("Réservation confirmée")
'''
merr = message_errors("src/reservation.py", code, facts)
out += ["", "### 6. Messages affichés par le code (`message_errors`)", "", "Code proposé :", "", "```python",
        code.rstrip(), "```", "", "Résultat :", ""]
out += [f"- {cell(e)}" for e in merr] or ["- aucun refus"]

# 7. ce que le contrôle lexical laisse passer (limite assumée, voir chapitre Limites)
probes = ["Erreur : Salle inconnue", "Salle réservée", "La réservation est refusée"]
out += ["", "### 7. Ce que le contrôle des messages laisse passer", "",
        "Le contrôle est lexical : un message est accepté s'il **contient** un message autorisé ou s'il n'est fait "
        "**que de mots présents dans les faits**. Résultat réel sur trois messages qui ne sont pas des messages "
        "du ticket :", "", "| Message affiché | Refusé ? |", "|---|---|"]
out += [f"| « {p} » | {'oui' if message_errors('a.py', f'print({p!r})', facts) else '**non**'} |" for p in probes]

(HERE / "demo-cas3.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

"""Génère les schémas SVG du livre de l'archi 1 (aucune dépendance : SVG écrit à la main).

- graphe-archi1.svg  : le graphe LangGraph complet (nœuds, arêtes conditionnelles, porte humaine, boucles)
- tracabilite.svg    : la chaîne de traçabilité sources -> faits -> exigences -> plan -> tâches -> code
- check-verbatim.svg : le traitement d'un fait proposé par le modèle (accepté, refusé, recopié)
- porte.svg          : la porte humaine et ses sorties
Lancer : python docs/livre/make_schemas.py
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent / "schemas"
HERE.mkdir(exist_ok=True)
K = {"det": ("#e6edf5", "#4f6f91"), "llm": ("#fdebd8", "#c9731d"), "hum": ("#e0f1e3", "#3b8a4a"),
     "reg": ("#fff6c9", "#a68a00"), "end": ("#12304d", "#12304d"), "bad": ("#fbe1e1", "#b23b3b"),
     "note": ("#f6f6f6", "#999999")}
FONT = 'font-family="DejaVu Sans, Arial, sans-serif"'
MONO = 'font-family="DejaVu Sans Mono, monospace"'


def svg(w, h, body):
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" {FONT} '
            'font-size="11">'
            '<defs>'
            '<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0,0 L10,5 L0,10 z" fill="#555"/></marker>'
            '<marker id="r" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0,0 L10,5 L0,10 z" fill="#b23b3b"/></marker>'
            '<marker id="g" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
            '<path d="M0,0 L10,5 L0,10 z" fill="#3b8a4a"/></marker>'
            '</defs><rect width="100%" height="100%" fill="#fff"/>')
    return head + "".join(body) + "</svg>"


def box(o, x, y, w, h, kind, label, sub="", rx=6, mono=True):
    fill, stroke = K[kind]
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
             'stroke-width="1.6"/>')
    color = "#fff" if kind == "end" else "#1d232b"
    dy = -3 if sub else 4
    o.append(f'<text x="{x + w / 2}" y="{y + h / 2 + dy}" text-anchor="middle" fill="{color}" '
             f'{MONO if mono else FONT} font-weight="bold" font-size="12">{label}</text>')
    if sub:
        o.append(f'<text x="{x + w / 2}" y="{y + h / 2 + 11}" text-anchor="middle" fill="#444" '
                 f'font-size="9.5">{sub}</text>')


def line(o, pts, color="#555", marker="a", dash="", width=1.4):
    d = " ".join(f"{'M' if i == 0 else 'L'}{x},{y}" for i, (x, y) in enumerate(pts))
    da = f' stroke-dasharray="{dash}"' if dash else ""
    mk = f' marker-end="url(#{marker})"' if marker else ""
    o.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{da}{mk}/>')


def text(o, x, y, s, color="#333", size=10.5, anchor="start", weight="normal", italic=False):
    st = ' font-style="italic"' if italic else ""
    o.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" text-anchor="{anchor}" '
             f'font-weight="{weight}"{st}>{s}</text>')


def legend(o, x, y, items):
    for i, (kind, label) in enumerate(items):
        fill, stroke = K[kind]
        xx = x + i * 165
        o.append(f'<rect x="{xx}" y="{y}" width="16" height="12" rx="3" fill="{fill}" stroke="{stroke}"/>')
        text(o, xx + 22, y + 10, label, size=10)


# ------------------------------------------------------------------ 1. graphe complet
def graphe():
    o = []
    X, W, H, GAP = 300, 190, 38, 18
    rows = [("START", "end", "", ""),
            ("sources", "det", "C-xxx, B-xxx", "découpe constitution et brief en phrases numérotées"),
            ("extract_facts", "llm", "1 appel, FactRegistry", "faits FAIT-xxx + citations exactes + questions"),
            ("check_verbatim", "det", "refus, couverture inverse", "citation introuvable : refusée ; phrase oubliée : recopiée"),
            ("clarify", "llm", "1 appel, Clarifications", "questions seules + documents cités non fournis"),
            ("detect_conflicts", "det", "liste fermée de concepts", "« Pas de … » de la constitution contre le brief"),
            ("specify", "llm", "REQ-xxx citent FAIT-xxx", "chaque fait cité ; textes « … » recopiés"),
            ("plan", "llm", "PLN-xxx, technos sourcées", "chaque REQ couverte"),
            ("tasks", "llm", "T-xxx, ordre topologique", "fichiers déclarés, tâches de test"),
            ("analyze", "det", "contrôle croisé", "spec ↔ plan ↔ tâches revalidés"),
            ("implement", "llm", "une tâche à la fois", "périmètre, imports, messages du registre"),
            ("apply_impl", "det", "écrit les fichiers", "tâche suivante ou verify"),
            ("verify", "det", "pytest isolé", ""),
            ("END", "end", "", "")]
    y0 = 56
    pos = {}
    for i, (name, kind, sub, desc) in enumerate(rows):
        y = y0 + i * (H + GAP)
        pos[name] = y
        w = 110 if kind == "end" else W
        x = X + (W - w) / 2
        box(o, x, y, w, H, kind, name, sub)
        if desc:
            text(o, X - 14, y + H / 2 + 4, desc, anchor="end", size=10, color="#444")
    # arêtes principales
    seq = [r[0] for r in rows]
    for a, b in zip(seq, seq[1:]):
        if (a, b) in (("apply_impl", "verify"),):
            label = "toutes les tâches faites"
        else:
            label = ""
        line(o, [(X + W / 2, pos[a] + H), (X + W / 2, pos[b])])
        if label:
            text(o, X + W / 2 + 6, pos[a] + H + 12, label, size=9, color="#555", italic=True)
    # boucle apply_impl -> implement (tâche suivante)
    lx = X - 0
    line(o, [(X, pos["apply_impl"] + H / 2), (X - 22, pos["apply_impl"] + H / 2),
             (X - 22, pos["implement"] + H / 2 + 8), (X, pos["implement"] + H / 2 + 8)], dash="4 3")
    # verify <-> fix
    FX = X - 150
    box(o, FX, pos["verify"], 92, H, "llm", "fix", "≤ 3 essais")
    line(o, [(X, pos["verify"] + 12), (FX + 92, pos["verify"] + 12)])
    line(o, [(FX + 92, pos["verify"] + H - 10), (X, pos["verify"] + H - 10)])
    text(o, FX + 96, pos["verify"] + 8, "tests rouges", size=8.5, color="#555", italic=True)
    # reprises bornées des nœuds LLM
    for n in ("extract_facts", "clarify", "specify", "plan", "tasks", "implement"):
        y = pos[n]
        o.append(f'<path d="M{X + W},{y + 10} C{X + W + 26},{y + 2} {X + W + 26},{y + H - 2} {X + W},{y + H - 10}" '
                 'fill="none" stroke="#c9731d" stroke-width="1.2" marker-end="url(#a)"/>')
        text(o, X + W + 26, y + H / 2 + 4,
             "↺ ≤ SDD_FACT_RETRIES" if n == "extract_facts" else "↺ ≤ 3 (validateur)", size=9, color="#c9731d")
    # porte humaine
    GX, GW = 700, 150
    gy1, gy2 = pos["detect_conflicts"] - 6, pos["verify"] + H + 6
    o.append(f'<rect x="{GX}" y="{gy1}" width="{GW}" height="{gy2 - gy1}" rx="10" fill="{K["hum"][0]}" stroke="{K["hum"][1]}" stroke-width="1.6"/>')
    text(o, GX + GW / 2, gy1 + 22, "gate (pause)", anchor="middle", size=13, weight="bold")
    text(o, GX + GW / 2, gy1 + 38, "interrupt(payload)", anchor="middle", size=9.5, color="#1d4d27")
    gm = (gy1 + gy2) / 2
    for i, s in enumerate(["", "", "l'humain :", "répond (→ fait A-xxx)",
                           "écarte des faits", "corrige (→ fait F-xxx)", "accepte un risque", "arrête", "",
                           "puis reprise au", "bon nœud :", "detect_conflicts,", "specify, plan, tasks,",
                           "implement, fix, verify", "ou étape suivante"]):
        text(o, GX + GW / 2, gm - 70 + i * 14 + 20, s, anchor="middle", size=9.5,
             color="#1d4d27" if s else "#000", weight="bold" if s in ("l'humain :", "bon nœud :") else "normal")
    guarded = ["detect_conflicts", "specify", "plan", "analyze", "implement", "verify"]
    for n in guarded:
        y = pos[n] + H / 2
        sx = X + W + (150 if n in ("specify", "plan", "implement") else 4)
        line(o, [(sx, y), (GX, y)], color="#b23b3b", marker="r", dash="5 3")
    text(o, GX - 8, pos["detect_conflicts"] + H / 2 - 5, "conflit, question", anchor="end",
         size=9, color="#b23b3b", italic=True)
    # retour gate -> colonne (symbolique)
    ry = pos["detect_conflicts"] - 9
    line(o, [(GX + GW / 2, gy1), (GX + GW / 2, ry), (X + W / 2 + 4, ry)], color="#3b8a4a", marker="g")
    text(o, GX + GW / 2 - 6, ry - 5, "reprise au nœud choisi (route_gate)", anchor="end", size=9, color="#3b8a4a")
    # registre figé
    fy = pos["detect_conflicts"] + H
    o.append(f'<rect x="{X + W / 2 + 8}" y="{fy + 2}" width="96" height="14" rx="3" fill="{K["reg"][0]}" stroke="{K["reg"][1]}"/>')
    text(o, X + W / 2 + 56, fy + 13, "registre figé", anchor="middle", size=9, weight="bold", color="#6b5800")
    text(o, 20, 26, "Graphe LangGraph de l'architecture 1 (un seul StateGraph, checkpointer SQLite)", size=14,
         weight="bold", color="#12304d")
    hmax = pos["END"] + H + 30
    legend(o, 30, hmax, [("det", "code pur (déterministe)"), ("llm", "appel LLM structuré"),
                         ("hum", "humain (interrupt)"), ("reg", "registre de faits")])
    text(o, 30, hmax + 30, "Flèches rouges pointillées : arête conditionnelle vers la porte (route_checked). "
                           "Pas de LLM vérificateur ni de Correcteur : toute la vérification est du code.",
         size=9.5, color="#555")
    return svg(880, hmax + 46, o)


# ------------------------------------------------------------------ 2. traçabilité
def tracabilite():
    o = []
    cols = [("Sources", "det", ["C-008 « Pas d'authentification. »", "B-016 « …le message",
                                 "\"Salle déjà réservée\" »", "A-002 (réponse humaine)"]),
            ("Registre", "reg", ["FAIT-008 ← C-008", "FAIT-028 ← B-016", "citation mot pour mot",
                                 "FAIT-037 ← A-002"]),
            ("Spec", "llm", ["REQ-001 cite FAIT-028", "REQ-009 (constraint)", "cite FAIT-008",
                             "« … » recopiés d'un fait"]),
            ("Plan", "llm", ["PLN-002 sert REQ-001", "tech_choices :", "sqlite3 ← FAIT-001", ""]),
            ("Tâches", "llm", ["T-003 : REQ-001,", "PLN-002, fichiers", "src/reservation.py", ""]),
            ("Code", "det", ["print(\"Salle déjà", "réservée\") ✔", "« Erreur : salle", "introuvable » ✘"])]
    x, w, gap = 20, 140, 22
    for i, (title, kind, lines) in enumerate(cols):
        xx = x + i * (w + gap)
        box(o, xx, 50, w, 30, kind, title, mono=False)
        o.append(f'<rect x="{xx}" y="86" width="{w}" height="86" rx="5" fill="#fafafa" stroke="#ccc"/>')
        for j, s in enumerate(lines):
            text(o, xx + 8, 104 + j * 17, s, size=9.5, color="#222")
        if i:
            line(o, [(xx - gap, 65), (xx, 65)])
    checks = ["split_statements", "check_verbatim", "validate_spec_facts", "validate_plan_facts",
              "validate_tasks_facts", "impl_errors"]
    for i, c in enumerate(checks):
        xx = x + i * (w + gap)
        text(o, xx + w / 2, 192, c, anchor="middle", size=9.5, color="#4f6f91", weight="bold")
    text(o, 20, 28, "Chaîne de traçabilité : chaque artefact ne peut citer que des identifiants de l'étage précédent",
         size=13, weight="bold", color="#12304d")
    text(o, 20, 216, "Sous chaque étage : la fonction de checks.py / validators.py qui le contrôle, en code pur.",
         size=9.5, color="#555")
    return svg(20 + 6 * (w + gap), 230, o)


# ------------------------------------------------------------------ 3. check_verbatim
def verbatim():
    o = []
    box(o, 20, 60, 170, 46, "llm", "fait proposé", "id, statement, source_id, quote")
    tests = [("source_id existe ?", 230), ("quote ⊂ texte source ?", 400), ("énoncé ancré ≥ 70 % ?", 570),
             ("« … » présents dans la source ?", 740)]
    for label, xx in tests:
        o.append(f'<polygon points="{xx},{83} {xx + 75},{58} {xx + 150},{83} {xx + 75},{108}" fill="#e6edf5" '
                 'stroke="#4f6f91" stroke-width="1.5"/>')
        text(o, xx + 75, 87, label, anchor="middle", size=9)
    line(o, [(190, 83), (230, 83)])
    for (_, a), (_, b) in zip(tests, tests[1:]):
        line(o, [(a + 150, 83), (b, 83)])
        text(o, a + 152, 78, "oui", size=9, color="#3b8a4a")
    box(o, 910, 60, 120, 46, "reg", "gardé", "renuméroté FAIT-xxx")
    line(o, [(890, 83), (910, 83)])
    text(o, 892, 78, "oui", size=9, color="#3b8a4a")
    for _, xx in tests:
        line(o, [(xx + 75, 108), (xx + 75, 150)], color="#b23b3b", marker="r")
        text(o, xx + 80, 132, "non", size=9, color="#b23b3b")
    o.append('<rect x="230" y="150" width="660" height="44" rx="6" fill="#fbe1e1" stroke="#b23b3b"/>')
    text(o, 560, 168, "refusé : motif lisible ajouté aux corrections, l'extraction est relancée (SDD_FACT_RETRIES, défaut 2)",
         anchor="middle", size=10)
    text(o, 560, 184, "après les reprises : le fait reste refusé (facts_refused, compté dans l'Excel)",
         anchor="middle", size=10, color="#555")
    box(o, 20, 230, 300, 46, "det", "couverture inverse", "phrase C-/B- citée par aucun fait ?")
    line(o, [(320, 253), (400, 253)])
    box(o, 400, 230, 330, 46, "reg", "fait recopié mot pour mot", "statement = quote = phrase source")
    text(o, 20, 28, "check_verbatim : le sort d'un fait proposé par le modèle", size=13, weight="bold",
         color="#12304d")
    text(o, 20, 300, "Comparaison sur texte normalisé (_norm) : casse, espaces, apostrophes et guillemets typographiques.",
         size=9.5, color="#555")
    return svg(1050, 315, o)


# ------------------------------------------------------------------ 4. porte humaine
def porte():
    o = []
    box(o, 20, 115, 170, 60, "hum", "gate (pause)", "interrupt(payload)")
    outs = [("answer", "réponses → faits A-xxx (sans LLM)", "redo : detect_conflicts / specify / …"),
            ("correct", "retour → fait F-xxx, ou faits écartés", "redo : nœud de l'alerte"),
            ("remove_facts", "faits écartés (statut « écarté »)", "registre recontrôlé"),
            ("accept_risk", "justification obligatoire", "alertes rétrogradées en info"),
            ("continue", "seulement sans alerte bloquante", "étape suivante"),
            ("abort", "fin propre", "END")]
    for i, (a, d, r) in enumerate(outs):
        y = 20 + i * 42
        box(o, 260, y, 120, 32, "det", a)
        line(o, [(190, 145), (260, y + 16)], color="#3b8a4a", marker="g")
        text(o, 392, y + 14, d, size=10)
        text(o, 392, y + 27, r, size=9.5, color="#4f6f91", italic=True)
    text(o, 20, 290, "check_decision refuse une décision incohérente (ex. continuer malgré une alerte bloquante) :",
         size=9.5, color="#b23b3b")
    text(o, 20, 304, "la porte se rouvre (decision = invalid) et le refus est tracé dans audit.md.", size=9.5,
         color="#b23b3b")
    return svg(700, 318, o)


for name, fn in (("graphe-archi1.svg", graphe), ("tracabilite.svg", tracabilite), ("check-verbatim.svg", verbatim),
                 ("porte.svg", porte)):
    (HERE / name).write_text(fn(), encoding="utf-8")
    print(HERE / name)

"""Construit le livre de l'archi 1 : chapitres Markdown -> HTML (pandoc) -> PDF (Chromium via Playwright).

Lancer depuis n'importe où :  python docs/livre/build_pdf.py [sortie.pdf]
Les schémas sont régénérés par make_schemas.py et la démonstration par demo_cas3.py (aucune clé nécessaire).
"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILES = ["pyproject.toml", ".env.example", ".gitignore",
         "src/sdd_registre/models.py", "src/sdd_registre/ingest.py", "src/sdd_registre/prompts.py",
         "src/sdd_registre/checks.py", "src/sdd_registre/graph.py", "src/sdd_registre/code_checks.py",
         "src/sdd_registre/validators.py", "src/sdd_registre/common.py", "src/sdd_registre/llm.py",
         "src/sdd_registre/costs.py", "src/sdd_registre/testenv.py", "src/sdd_registre/render.py",
         "src/sdd_registre/runner.py", "src/sdd_registre/cli.py", "src/sdd_registre/ui.py",
         "tests/test_pipeline.py", "tests/test_ui.py", "docs/livre/demo_cas3.py"]
LANG = {".py": "python", ".toml": "toml", ".md": "markdown"}

subprocess.run([sys.executable, str(HERE / "make_schemas.py")], check=True, cwd=ROOT)
subprocess.run([sys.executable, str(HERE / "demo_cas3.py")], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)

md = "\n\n".join(p.read_text(encoding="utf-8") for p in sorted((HERE / "chapitres").glob("*.md")))
md = re.sub(r"<!-- SVG:([\w.-]+) -->", lambda m: (HERE / "schemas" / m.group(1)).read_text(encoding="utf-8"), md)
md = re.sub(r"<!-- INCLUDE:([\w.-]+) -->", lambda m: (HERE / m.group(1)).read_text(encoding="utf-8"), md)
res = HERE / "resultats.md"
md = md.replace("<!-- RESULTATS_REELS -->", res.read_text(encoding="utf-8") if res.exists() else "")
annex = []
for f in FILES:
    code = (ROOT / f).read_text(encoding="utf-8")
    annex.append(f"## `{f}` {{.annex-file}}\n\n````{LANG.get(Path(f).suffix, 'text')}\n{code.rstrip()}\n````\n")
md = md.replace("<!-- ANNEXE_CODE -->", "\n".join(annex))
assert "gsk_" not in md and "AIza" not in md, "clé d'API dans le livre"

build = HERE / "build"
build.mkdir(exist_ok=True)
(build / "full.md").write_text(md, encoding="utf-8")
subprocess.run(["pandoc", str(build / "full.md"), "-s", "--toc", "--toc-depth=2", "--highlight-style=tango",
                "--embed-resources", "--resource-path", str(HERE), "--css", str(HERE / "style.css"),
                "-o", str(build / "livre.html")], check=True)
out = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "livre-archi1-registre-de-faits.pdf"
js = f"""
const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://{build / "livre.html"}', {{ waitUntil: 'networkidle' }});
  await p.pdf({{ path: '{out}', format: 'A4', printBackground: true, preferCSSPageSize: true,
    displayHeaderFooter: true,
    headerTemplate: '<div style="font-size:7pt;color:#888;width:100%;padding:0 18mm;font-family:DejaVu Sans">Le SDD à registre de faits (archi 1) — LangChain / LangGraph</div>',
    footerTemplate: '<div style="font-size:7pt;color:#888;width:100%;text-align:center;font-family:DejaVu Sans"><span class="pageNumber"></span> / <span class="totalPages"></span></div>' }});
  await b.close();
}})();
"""
subprocess.run(["node", "-e", js], check=True)
print(out)

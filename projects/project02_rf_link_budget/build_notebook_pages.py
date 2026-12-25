"""Export executed notebooks to static, self-contained GitHub Pages reading editions."""
from pathlib import Path
import json
import subprocess
import tempfile
from html import escape
from .build_guide import CSS

HERE=Path(__file__).resolve().parent
DOC=HERE.parent.parent/"docs"/"project02"
REPO="https://github.com/majid-moradikia/Wireless-PHY-Engineering-Lab/blob/main/projects/project02_rf_link_budget/notebooks/"
ENTRIES=[
 ("01_rf_link_and_sensitivity","01 — RF link and sensitivity","EIRP, path loss, noise power, sensitivity and link reserve"),
 ("02_architecture_tradeoffs","02 — Architecture trade-offs","Fixed symbol rate vs fixed bit rate, rate and bandwidth constraints"),
 ("03_end_to_end_validation","03 — End-to-end validation","Physical received energy, BER, EVM and adaptive mode selection"),
]
EXTRA="""
nav{display:flex;flex-wrap:wrap;gap:0.65rem 1.2rem;margin:0 0 1.2rem}
.cell{margin:1rem 0;min-width:0}.cell.code{border:1px solid #dbe3e9;border-radius:8px;padding:.9rem;margin:1.1rem 0}
.cell.code:before{content:"In [" attr(data-execution_count) "]";font-size:.8rem;color:#516579}
.cell.code .output{margin-top:.8rem;padding-top:.5rem;border-top:1px solid #dbe3e9}
.cell img{display:block;margin:1rem auto;max-width:100%;height:auto}
div.sourceCode{overflow:auto;max-width:100%}pre{white-space:pre;overflow:auto;max-width:100%}
h1{overflow-wrap:anywhere}h1:not(.title){font-size:1.75rem;line-height:1.2;color:#164d71}
math{max-width:100%}p:has(>math[display=block]){overflow-x:auto}
@media(max-width:640px){.cell.code{padding:.5rem}h1:not(.title){font-size:1.35rem}}
"""
NAV='<nav aria-label="Project navigation"><a href="../index.html">Project 01</a><a href="index.html">Interactive RF laboratory</a><a href="technical-guide.html">Technical guide</a><a href="notebooks.html">Notebook index</a></nav>'
def main():
    DOC.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        css=Path(tmp)/"style.css"
        css.write_text(CSS+EXTRA)
        for stem,title,desc in ENTRIES:
            source=HERE/"notebooks"/(stem+".ipynb")
            json.loads(source.read_text())
            dest=DOC/(stem+".html")
            p=subprocess.run(["pandoc",str(source),"-f","ipynb","-t","html5","--standalone","--mathml","--embed-resources","--metadata",f"title={title}","--css",str(css),"-o",str(dest)],capture_output=True,text=True,check=True)
            if p.stderr.strip():
                raise RuntimeError(p.stderr)
            html=dest.read_text()
            html=html.replace("<body>","<body>"+NAV+f'<p>Static reading edition · executed code and saved outputs. <a href="{REPO}{stem}.ipynb">Open the original Jupyter notebook on GitHub</a>. To execute, clone or download the repository and run the notebook in a local Jupyter environment.</p>',1)
            dest.write_text(html)
        items="".join(f'<h2><a href="{stem}.html">{escape(title)}</a></h2><p>{escape(desc)}. <a href="{REPO}{stem}.ipynb">Original .ipynb</a></p>' for stem,title,desc in ENTRIES)
        (DOC/"notebooks.html").write_text('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Project 02 notebook reading editions</title><style>'+CSS+EXTRA+'</style></head><body>'+NAV+'<header id="title-block-header"><h1 class="title">Project 02 — Executed notebook reading editions</h1><p>Read formulas, Python code and recorded outputs on GitHub Pages. These static pages do not execute Python: use the original notebooks to reproduce each experiment.</p></header>'+items+'</body></html>')
if __name__=="__main__":main()

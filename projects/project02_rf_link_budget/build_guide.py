"""Generate the single-file technical reading edition (optional Pandoc build tool)."""
from pathlib import Path
import re
import subprocess
import tempfile

here=Path(__file__).resolve().parent
repo=here.parent.parent
paths=[here/"README.md",*sorted((here/"theory").glob("*.md")),here/"interview_review.md"]
anchors={paths[0].resolve():"overview",paths[-1].resolve():"interview-review"}
anchors.update({p.resolve():f"section-2-{i+1}" for i,p in enumerate(paths[1:-1])})
CSS="""
:root{color-scheme:light;--fg:#172638;--muted:#516579;--ink:#164d71;--line:#dbe3e9}
*{box-sizing:border-box}body{margin:0 auto;max-width:960px;padding:3rem 4.5rem;font-family:system-ui,-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;line-height:1.6;color:var(--fg);background:#fff;font-size:15px}
#title-block-header{border-top:6px solid #164d71;border-bottom:1px solid var(--line);padding:2rem 0 1rem;margin-bottom:1.5rem}
h1.title{font-size:clamp(1.85rem,4vw,2.7rem);line-height:1.15;margin:.2rem 0;color:var(--fg);letter-spacing:-.035em}
.subtitle,.author{color:var(--muted);font-size:1rem}
#TOC{background:#f3f6f8;border:1px solid var(--line);border-radius:8px;padding:1rem 1.5rem;margin:1.5rem 0}
#TOC ul{padding-left:1.3rem;margin:.4rem 0;line-height:1.8}
h2{font-size:1.65rem;line-height:1.25;margin:3rem 0 1rem;padding-top:1.2rem;border-top:1px solid var(--line);color:#164d71}
h3{font-size:1.19rem;margin:1.8rem 0 .6rem;color:#273d51}
h4{font-size:1rem;margin:1.5rem 0 .5rem}
a{color:var(--ink);text-underline-offset:.18em}a:focus-visible{outline:2px solid #b86f1e}
table{width:100%;border-collapse:collapse;font-size:.91rem;margin:1.2rem 0;overflow-wrap:anywhere}
th{text-align:left;background:#eaf0f4;font-weight:600}td,th{padding:.65rem .75rem;border-bottom:1px solid var(--line);vertical-align:top}
pre{background:#eff3f6!important;border:1px solid var(--line);border-radius:6px;padding:1rem;overflow-x:auto;font-size:.87rem;line-height:1.5}
code{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:.91em}p code,li code{color:#174367;background:#eef2f5;padding:.1em .3em;border-radius:3px;overflow-wrap:anywhere;word-break:break-word;white-space:normal}
figure{margin:1.4rem 0;text-align:center}img{max-width:100%;height:auto}figcaption{color:var(--muted);font-size:.88rem}
p:has(>math[display=block]){overflow-x:auto;padding:.35rem 0;margin:1rem 0}
math[display=block]{display:block;margin:.25rem auto;max-width:none}
blockquote{border-left:3px solid #b86f1e;padding:.2rem 1rem;margin-left:0}
@media(max-width:640px){body{padding:1.5rem 1.1rem;font-size:14px}table{display:block;overflow-x:auto}h2{font-size:1.45rem}p,li{overflow-wrap:anywhere}p:has(>math),li:has(>math){overflow-x:auto;max-width:100%}div.sourceCode,pre{overflow-x:auto;max-width:100%}}
"""
def transform(p):
    raw=p.read_text(encoding="utf-8")
    raw=re.sub(r'```mermaid.*?```',"**Signal flow:** RF conditions → SNR and modulation choice; bits → mapper → channel → receiver → decisions. Known references are used by the validation module, never by the detector.",raw,flags=re.S)
    lines=raw.splitlines()
    fenced=False
    for i,line in enumerate(lines):
        if line.startswith("```"):
            fenced=not fenced
            continue
        if fenced:
            continue
        if line.startswith("# "):
            lines[i]="## "+line[2:]+" {#"+anchors[p.resolve()]+"}"
        elif line.startswith("## "):
            lines[i]="#"+line
        elif line.startswith("### "):
            lines[i]="#"+line
    raw="\n".join(lines)
    def link(m):
        image,label,target=m.groups()
        if target == "https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/":
            return f'[{label}](index.html)'
        if target == "https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/technical-guide.html":
            return f'[{label}](#overview)'
        if target == "https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/notebooks.html":
            return f'[{label}](notebooks.html)'
        if target.startswith(("https://","http://","#","mailto:")):
            return m.group()
        full=(p.parent/target).resolve()
        if image:
            return f'![{label}]({full.as_posix()})'
        if full == (repo/"docs/project02/index.html").resolve():
            return f'[{label}](index.html)'
        if full == (repo/"docs/project02/technical-guide.html").resolve():
            return f'[{label}](#overview)'
        if full in anchors:
            return f'[{label}](#{anchors[full]})'
        # The reading edition is standalone, even without extracted source files.
        rel=full.relative_to(repo).as_posix() if full.is_relative_to(repo) else target
        return f'{label} (`{rel}`)'
    parts=re.split(r'(^```[^\n]*\n.*?^```[^\n]*$)',raw,flags=re.M|re.S)
    return ''.join(part if i%2 else re.sub(r'(!?)\[([^\]]+)\]\(([^)]+)\)',link,part) for i,part in enumerate(parts))

def main():
    intro="""This reading edition combines the technical sections and interview reference. [Project 01](../index.html) · [Interactive laboratory](index.html) · [Executed notebook reading editions](notebooks.html). The laboratory contains the parameter controls; the repository archive contains all source files and datasets. Local source references below identify paths within that archive rather than unresolved web links.

All results are analytical or software-simulated. No RF hardware measurements are claimed. The linked notebook and source paths identify files within the extracted repository; the standalone lab and guide do not require an internet connection.
"""
    with tempfile.TemporaryDirectory() as d:
        src=Path(d)/"guide.md"; css=Path(d)/"guide.css"
        css.write_text(CSS)
        src.write_text(intro+"\n\n"+"\n\n".join(transform(p) for p in paths),encoding="utf-8")
        subprocess.run(["pandoc",str(src),"--standalone","--embed-resources","--mathml","--toc","--toc-depth=2",
                        "--metadata","title=Project 02 — RF link budget, receiver sensitivity and coverage",
                        "--metadata","subtitle=Wireless PHY Systems Engineering Lab · Majid Moradikia",
                        "--css",str(css),"-o",str(repo/"docs/project02/technical-guide.html")],check=True)
if __name__=="__main__": main()

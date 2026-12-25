"""Guard Project 2's offline guide, lab, notebooks and GitHub Markdown math."""
from pathlib import Path
from html.parser import HTMLParser
import json
import re
import unittest
from urllib.parse import unquote

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"projects/project02_rf_link_budget"
D=ROOT/"docs/project02"
MD=[P/"README.md",*sorted((P/"theory").glob("*.md")),P/"interview_review.md"]
MATH=re.compile(r"\$\$\s*(.*?)\s*\$\$|\$([^\n$]+)\$",re.S)

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[];self.links=[];self.images=[];self.math=0
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if "id" in a:self.ids.append(a["id"])
        if tag=="a" and "href" in a:self.links.append(a["href"])
        if tag=="img":self.images.append(a.get("src",""))
        if tag=="math":self.math+=1

def prose(p):return re.sub(r"```.*?```","",p.read_text(),flags=re.S)

class DocumentationTests(unittest.TestCase):
    def test_math_and_markdown_links(self):
        for p in [*MD,P/"notebooks/README.md"]:
            text=prose(p)
            for a,b in MATH.findall(text):
                equation=a or b
                self.assertNotIn("%",equation,p)
                self.assertNotIn(r"\operatorname",equation,p)
                self.assertIsNone(re.search(r"\\[^A-Za-z\s]",equation),p)
                depth=0
                for c in equation:
                    depth+=(c=="{")-(c=="}")
                    self.assertGreaterEqual(depth,0,p)
                self.assertEqual(depth,0,p)
            self.assertNotIn("$",MATH.sub("",text),p)
            for target in re.findall(r"!?\[[^\]]+\]\(([^)]+)\)",text):
                if not target.startswith(("https://","http://","#")):
                    self.assertTrue((p.parent/unquote(target.split("#")[0])).exists(),(p,target))
    def test_guide(self):
        html=(D/"technical-guide.html").read_text()
        h=Parser();h.feed(html)
        for code in re.findall(r"<pre\b.*?</pre>",html,re.S):
            self.assertNotRegex(code,r"\{#(?:overview|section-2-|interview-review)")
        self.assertNotIn("<merror",html.lower())
        self.assertEqual(h.math,sum(len(MATH.findall(prose(p))) for p in MD))
        self.assertTrue(h.images)
        self.assertTrue(all(x.startswith("data:image/") for x in h.images))
        self.assertTrue(all(x[1:] in h.ids for x in h.links if x.startswith("#")))
        self.assertIn("index.html",h.links)
        self.assertEqual(len(h.ids),len(set(h.ids)))
    def test_interactive_lab(self):
        source=(D/"index.html").read_text()
        p=Parser();p.feed(source)
        self.assertEqual(len(p.ids),len(set(p.ids)))
        self.assertTrue(all(x[1:] in p.ids for x in p.links if x.startswith("#")))
        self.assertTrue((D/"technical-guide.html").is_file())
        self.assertNotIn("__DATA__",source)
        self.assertNotRegex(source,r"<script[^>]+src=")
        payload=json.loads(re.search(r'<script id="dataset" type="application/json">(.*?)</script>',source,re.S).group(1))
        full=json.loads((P/"results/results.json").read_text())
        for key,value in payload.items(): self.assertEqual(value,full[key])
    def test_notebook_outputs(self):
        nbs=list((P/"notebooks").glob("*.ipynb"))
        self.assertEqual(len(nbs),3)
        for p in nbs:
            nb=json.loads(p.read_text())
            self.assertEqual(nb["nbformat"],4)
            codes=[c for c in nb["cells"] if c["cell_type"]=="code"]
            self.assertEqual([c["execution_count"] for c in codes],list(range(1,len(codes)+1)))
            self.assertTrue(any(o["output_type"]=="display_data" for c in codes for o in c["outputs"]))
            self.assertFalse(any(o["output_type"]=="error" for c in codes for o in c["outputs"]))

    def test_pages_notebook_reading_editions(self):
        for p in sorted((P/"notebooks").glob("*.ipynb")):
            data=json.loads(p.read_text())
            expected=[]
            for c in data["cells"]:
                if c["cell_type"]=="markdown":
                    source=c["source"]
                    if isinstance(source,list): source="".join(source)
                    expected.extend(a or b for a,b in MATH.findall(source))
            html=(D/(p.stem+".html")).read_text()
            page=Parser();page.feed(html)
            self.assertEqual(page.math,len(expected),p)
            self.assertTrue(page.images,p)
            self.assertNotIn("<merror",html.lower(),p)
            self.assertEqual(len(page.ids),len(set(page.ids)),p)
            self.assertTrue(all(u.startswith("data:image/") for u in page.images),p)
            self.assertIn("notebooks.html",page.links,p)
        for p in D.glob("*.html"):
            page=Parser();page.feed(p.read_text())
            for target in page.links:
                if target.startswith(("https://","http://","mailto:")):continue
                if target.startswith("#"):
                    self.assertIn(unquote(target[1:]),page.ids,(p,target))
                else:
                    self.assertTrue((p.parent/unquote(target.split("#")[0])).exists(),(p,target))

if __name__=="__main__":unittest.main()

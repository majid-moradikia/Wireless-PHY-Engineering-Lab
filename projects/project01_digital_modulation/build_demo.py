"""Build self-contained browser demo from generated benchmark data."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def main():
    data=json.loads((HERE/"results/results.json").read_text())
    template=(HERE/"demo_template.html").read_text()
    html=template.replace("__RESULTS_JSON__",json.dumps(data,separators=(",",":"),allow_nan=False))
    out=ROOT/"docs/index.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html)
    print(out)

if __name__=="__main__":
    main()

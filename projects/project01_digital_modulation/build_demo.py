"""Embed generated numerical results into the single-file static lab."""
import json
from pathlib import Path
root = Path(__file__).resolve().parent
template = root / "demo_template.html"
target = root.parent.parent / "docs" / "index.html"
TOKEN = "__EMBED_RESULTS_JSON__"

def build():
    results = json.loads((root/"results/results.json").read_text(encoding="utf-8"))
    raw = template.read_text(encoding="utf-8")
    # Only one placeholder is allowed; escaping closing script prevents HTML injection.
    if raw.count(TOKEN) != 1:
        raise ValueError("Expected exactly one result placeholder")
    data=json.dumps(results,separators=(",",":"),allow_nan=False).replace("</","<\\/")
    target.write_text(raw.replace(TOKEN,data),encoding="utf-8")
    print(target)

if __name__ == "__main__":
    build()

"""Build the offline lab from its source template, CSS and JavaScript."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
source=(root/"tools/lab_template.html").read_text()
html=source.replace("__CSS__",(root/"docs/style.css").read_text()).replace("__JS__",(root/"tools/lab.js").read_text())
(root/"docs/lab.html").write_text(html)

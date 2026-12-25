"""Build a dependency-free interactive HTML using recorded Python results."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
def main():
    data=json.loads((HERE/"results/results.json").read_text())
    # Only fields needed for browser calculations and baseline plots.
    keys=("noise_density_dbm_hz","thresholds","boundary","forced","sweep")
    payload=json.dumps({k:data[k] for k in keys},separators=(",",":"),allow_nan=False).replace("<","\\u003c")
    target=ROOT/"docs/project02/index.html"
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text((HERE/"lab_template.html").read_text().replace("__DATA__",payload))
if __name__=="__main__":main()

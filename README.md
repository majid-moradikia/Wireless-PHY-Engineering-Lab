# Wireless PHY Engineering Lab

**Project 01 · End-to-end digital modulation**

A progressively built, educational PHY engineering portfolio. The first project implements a complete **uncoded symbol-level complex-baseband link** and validates its performance using reproducible experiments. Later projects can reuse the shared components.

## Explore

- [Interactive PHY lab](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/) — launch the interactive GitHub Pages demo. For offline use, open `docs/index.html` in any modern browser.
- [Project 01 technical guide](projects/project01_digital_modulation/README.md) — equations, receiver design, experimental results and scope.
- [Project 01 presentation (PDF)](projects/project01_digital_modulation/presentation/Project_01_PHY_Presentation.pdf)
- [Editable presentation (PPTX)](projects/project01_digital_modulation/presentation/Project_01_PHY_Presentation.pptx)
- [Numerical results](projects/project01_digital_modulation/results/results.json)

## Run locally

From the repository root, using Python 3.10 or newer:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m projects.project01_digital_modulation.run_experiments
python -m projects.project01_digital_modulation.build_demo
```

Open `docs/index.html` in a browser. The reproducible benchmark uses 600,000 bits per configuration and seed 42. For a quick experiment, use `--n-bits 12000 --out /path/to/scratch-results`; the bit count must be a multiple of 12. Keep the standard result directory for the browser-demo builder.

Exact direct dependency versions and Python version used for the benchmark are documented in `requirements-repro.txt` (use Python 3.12).

### Try the API

```python
import numpy as np
from shared_phy import modulate, add_awgn, demodulate, ber
bits = np.array([0, 0, 1, 1])
s = modulate(bits, 4)
y = add_awgn(s, 10, np.random.default_rng(42))
print(ber(bits, demodulate(y, 4)))
```

## Repository structure

```text
shared_phy/                      # reusable modulation, channel, metrics, theory
projects/project01_digital_modulation/
    run_experiments.py           # benchmarks and figures
    build_demo.py                # embed generated numerical results in HTML
    demo_template.html           # editable browser-demo source
    results/                     # CSV/JSON and generated figures
    presentation/                # PDF and editable PPTX
tests/                           # deterministic and statistical validation
docs/index.html                  # offline browser demo / GitHub Pages entry
.github/workflows/phy-tests.yml  # CI workflow
```

The educational implementation does not claim standards compliance or actual RF hardware validation. There are no vendor or proprietary datasets. No separate reuse license has been granted.

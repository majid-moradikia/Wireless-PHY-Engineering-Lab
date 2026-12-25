# Project 03 — Wireless channel modeling and end-to-end simulation

**Majid Moradikia · Wireless PHY portfolio**

**Engineering question:** Given a physical link budget and a wireless propagation environment, what limits modem reliability, and which receiver intervention addresses the limitation?

This educational, reproducible project joins the modem and RF budget foundations of Projects 1 and 2. It moves from multipath impulse responses to an end-to-end uncoded QPSK benchmark. It is not a standards-compliant modem, novel research claim, or hardware measurement.

## Start here

- [Technical guide: equations, code and executed results](docs/guide.html)
- [Interactive engineering laboratory](docs/lab.html)
- [Project overview](docs/index.html)

The HTML pages are standalone static files with native MathML and inline charts/controls. Open them locally after extracting the package, or use the published project page. [GitHub Pages overview](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project03/). For notebook lessons, start at step 3.1.

| Step | Engineering problem | Notebook |
|---|---|---|
| 3.1 | Multipath CIR and frequency response | [01](notebooks/01_multipath_cir_cfr.ipynb) |
| 3.2 | PDP and delay statistics | [02](notebooks/02_power_delay_profile.ipynb) |
| 3.3 | Coherence bandwidth | [03](notebooks/03_coherence_bandwidth.ipynb) |
| 3.4 | Shadowing and availability | [04](notebooks/04_shadowing.ipynb) |
| 3.5 | Rayleigh, Rician and Nakagami | [05](notebooks/05_small_scale_fading.ipynb) |
| 3.6 | Doppler and channel aging | [06](notebooks/06_doppler_coherence_time.ipynb) |
| 3.7 | BER, outage and diversity | [07](notebooks/07_ber_outage_diversity.ipynb) |
| 3.8 | End-to-end simulator and mitigation | [08](notebooks/08_end_to_end_simulator.ipynb) |

## Key benchmark

Reference: 2.4 GHz, 100 m, EIRP 22 dBm, 1 dB net receiver gain, path-loss exponent 3, noise figure 5 dB, 290 K, 20 MHz measurement bandwidth, 10 Mbaud QPSK (20 Mbps gross before overhead). Median received power −77.052 dBm; nominal Es/N0 21.923 dB and Eb/N0 18.913 dB. Ideal uncoded BER threshold 0.001 requires Eb/N0 6.790 dB. Raw margin 12.123 dB is used without the extra deterministic design reserve because fading and shadowing are explicit.

- Rayleigh plus 6 dB common shadowing: ~11.81% analytical SNR outage at 100 m.
- Two independent MRC branches, fixed total available average SNR, common shadowing: ~5.95% outage; 99% availability range ~64.2 m.
- Fixed frequency-selective stress case at 100 m: linear MMSE reduces RMS EVM from ~86.1% to ~12.6%.
- At 15 m/s and 1 ms CSI age, ideal current-CSI BER is ~0.00318; blindly reusing old phase increases BER to ~0.117.

**Decision:** diversity addresses independent small-scale fades; equalization addresses ISI; fresher CSI addresses aging. Shared shadowing can still limit availability. These are analytical/Monte Carlo results for stated assumptions, not product performance claims.

## Source-to-lesson map

The guide has a collapsible implementation appendix containing the **actual** Python functions. The direct repository sources are: [link budget](src/link_budget.py) (3.4, 3.8), [channel / PDP](src/channel.py) (3.1–3.3), [fading and temporal models](src/fading.py) (3.5–3.6), [modem](src/modem.py) and [receiver](src/receiver.py) (3.7–3.8), [metrics](src/metrics.py) (3.4–3.8), and [integrated simulator](src/simulator.py) (3.7–3.8).

## Reproduce

Python 3.10+ recommended. From the extracted project root:

```bash
python -m venv .venv
# Activate: source .venv/bin/activate (macOS/Linux)
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
jupyter notebook
```

Open the notebooks and choose Python 3. Run each notebook from top to bottom. The initial cell resolves imports from the root or notebooks directory. Notebook 08 writes its reproducible benchmark JSON to `results/capstone.json`.

For a lightweight, code-only execution of the ordinary Python cells (no Jupyter kernel required), use:

```bash
python tools/execute_notebooks.py
```

The release review environment executes ordinary Python cells with a separate namespace per notebook and captures stdout and Matplotlib PNG outputs. The notebook format is independently validated with nbformat; native Jupyter kernel execution is not asserted if unavailable. `tools/build_notebooks.py` regenerates source notebooks and clears outputs; run the executor afterward. The static HTML guide already contains rendered, executed outputs. To regenerate the static presentation, install Node.js and locally install KaTeX with `npm install --no-save katex` (development-time only). Run `python tools/build_guide.py` and `python tools/build_lab.py` after executing the notebooks. The generated pages do not require Node, KaTeX, or a network connection at runtime.

## Structure

- `src/`: physical link budget, modem, channel/PDP, fading, receivers, metrics and integrated experiments.
- `notebooks/`: eight sequential lessons with assumptions, equations, executable examples, validation, interview checkpoints and exercises.
- `tests/`: analytical and numerical model tests.
- `results/`: benchmark and execution evidence.
- `docs/`: static technical presentation, interactive charts and project landing page; no external JavaScript dependencies.
- `tools/`: notebook generator/executor and static lab source.

## Assumptions and limitations

All channels are equivalent complex baseband. Flat drops hold a channel constant for 128 QPSK symbols and are independent across drops, not consecutive time realizations. The finite tone time model is checked over the short tested interval; the aging benchmark uses two-time Gaussian pairs, not a full trajectory. The multipath receiver observes a known fixed integer-symbol channel with 3 guard symbols and full convolution tail; the ideal receiver has perfect CSI except in the explicitly outdated-CSI benchmark. No FEC, oscillator impairments, measured RF calibration, fractional delays, protocol scheduling, or realistic antenna correlation. Receive diversity fixes total mean branch SNR to isolate the statistical gain.

SNR outage is not BER, PER, or a device-specific availability guarantee. Zero observed errors are not zero BER. The 95% no-error bound is shown only for independent AWGN bit trials. Correlated-drop BER uncertainty uses drop-level standard error. Global ideal Rayleigh zero-forcing EVM can diverge; the flat benchmark reports median per-drop EVM.

Next project in the portfolio roadmap: waveform generation and sampling, followed by OFDM system design.

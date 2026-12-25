# Wireless PHY Systems Engineering Lab

**Majid Moradikia** · Design, implementation and performance validation

A progressive, simulation-based engineering framework for wireless PHY systems. The objective is to connect the communication-theory model, software implementation, reproducible validation and practical engineering decisions—not to propose a new research algorithm.

## Project 01 — Digital modem design and performance validation

An integrated coherent, uncoded **symbol-level complex-baseband modem** for BPSK, QPSK, 16-QAM and 64-QAM. The receiver supports both hard detection and soft bit likelihoods. Analytical BER, calibrated AWGN, EVM, threshold adaptation and controlled faults establish the performance baseline.

![Modem architecture: RF conditions drive modulation selection; the mapper, AWGN channel and receiver form the signal chain; known references and observations support validation.](projects/project01_digital_modulation/results/modem_architecture.png)

Solid arrows carry the signal or control flow. Dashed arrows supply the known bits, transmitted and received symbols, and detected bits to validation only.

| Engineering investigation | Result |
|---|---|
| BER validation | 40 operating points, 103.8 million simulated bits; exact Gray-QAM references and confidence-aware rare-error validation |
| Adaptive modulation | 1 dB margin + 1 dB upgrade hysteresis: 23.75 Mbps average raw rate, no predicted BER violations during 27/32 active synthetic intervals |
| EVM diagnosis | Nearly equal 26.1% EVM: AWGN gives BER 0.032808; a 15° uncorrected common phase rotation alone gives zero errors |
| System integration | –80 dBm received power, 5 dB NF, 10 Msymbol/s: 19 dB Es/N0, 16-QAM, 40 Mbps raw rate; 17 errors in 600,000 bits |

![Theoretical and simulated BER. Downward triangles denote upper bounds after zero observed errors.](projects/project01_digital_modulation/results/ber_vs_ebn0.png)

**Choose an entry point**

- [Technical project (eight sections)](projects/project01_digital_modulation/README.md) — formulas, algorithms, Python examples and engineering interpretation. [Open the technical guide on GitHub Pages](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/technical-guide.html).
- [Launch the interactive PHY lab](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/) — GitHub Pages. [Offline HTML source](docs/index.html).
- [Interview review](projects/project01_digital_modulation/interview_review.md) — concise reference, validation reasoning and diagnostic questions.
- [Experimental notebooks](projects/project01_digital_modulation/notebooks/README.md) — optional runnable investigations.
- [Complete Project 01 release ZIP (open file page and download)](https://github.com/majid-moradikia/Wireless-PHY-Engineering-Lab/blob/main/Project_01_release.zip).
- [Reproducible results](projects/project01_digital_modulation/results/) and [shared implementation](shared_phy/).

## Project 02 — RF link budget, receiver sensitivity and coverage

An integrated RF-to-modem simulation: physical received power, thermal noise, receiver NF, exact BER thresholds, deterministic link reserve and distance-dependent mode selection.

![Adaptive PHY rate and available Es/N0 versus distance.](projects/project02_rf_link_budget/results/adaptive_rate.png)

| Investigation | Result |
|---|---|
| Reference link (100 m) | −77.05 dBm received power; 21.92 dB symbol SNR; 8.01% ideal EVM |
| Rate / coverage design | Original 40 Mbps 16-QAM architecture misses 10 dB reserve by 4.62 dB; QPSK at 20 Mbaud needs 0.89 dB more link budget and 25 MHz nominal bandwidth |
| End-to-end validation | 36 recorded Monte Carlo trials, 23.4 million bit transmissions across paired trial instances; sensitivity-boundary BER 0.000979–0.001030 vs target 0.001 |

- [Technical project, eight sections](projects/project02_rf_link_budget/README.md).
- [Launch the interactive RF laboratory on GitHub Pages](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/) · [technical guide](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/technical-guide.html) · [offline HTML source](docs/project02/index.html).
- [Three focused notebooks](projects/project02_rf_link_budget/notebooks/README.md), [interview reference](projects/project02_rf_link_budget/interview_review.md) and [reproducible results](projects/project02_rf_link_budget/results/).
- [Read the three executed notebooks on GitHub Pages](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/notebooks.html) (code, equations and saved outputs; run the .ipynb source locally).
- [Complete Project 02 release ZIP (open file page and download)](https://github.com/majid-moradikia/Wireless-PHY-Engineering-Lab/blob/main/Project_02_release.zip).

## Project 03 — Wireless channel modeling and end-to-end simulation

From a physical RF link budget to a complex-baseband QPSK receiver: multipath, delay spread and coherence bandwidth; shadowing and small-scale fading; Doppler and CSI aging; outage, diversity, ISI and equalization.

| Investigation | Result |
|---|---|
| Reference link (100 m) | −77.05 dBm median received power; 18.91 dB nominal Eb/N0 |
| Availability and diversity | Rayleigh with 6 dB common shadowing: 11.81% outage; two independent MRC branches with fixed total available mean SNR: 5.95% outage |
| Frequency-selective stress case | Linear MMSE equalization reduces RMS EVM from 86.1% to 12.6% |
| CSI aging | At 15 m/s and 1 ms CSI age, analytical BER increases from 0.00318 (current CSI) to 0.117 (stale phase), confirmed by Monte Carlo |

All results are analytical or simulated under the documented assumptions.

- [Project overview and eight step-by-step notebooks](projects/project03_wireless_channel_modeling/README.md).
- [GitHub Pages overview](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project03/) · [technical guide with equations, Python and executed notebook results](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project03/guide.html) · [interactive channel laboratory](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project03/lab.html).
- [Python implementation](projects/project03_wireless_channel_modeling/src/) · [tests](projects/project03_wireless_channel_modeling/tests/) · [reproducible results](projects/project03_wireless_channel_modeling/results/).
- [Complete Project 03 release ZIP (open file page and download)](https://github.com/majid-moradikia/Wireless-PHY-Engineering-Lab/blob/main/Project_03_release.zip).

## Run and reproduce

From the extracted repository root:

```bash
python -m venv .venv
# Activate the environment: Windows .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m projects.project01_digital_modulation.run_experiments
python -m projects.project01_digital_modulation.build_demo
python -m projects.project02_rf_link_budget.run_experiments
python -m projects.project02_rf_link_budget.build_figures
python -m projects.project02_rf_link_budget.build_lab
# Optional: rebuild MathML reading editions (requires Pandoc)
python -m projects.project02_rf_link_budget.build_guide
python -m projects.project02_rf_link_budget.build_notebook_pages
```

Project 03 is a self-contained project. Run its tests and notebooks from its own directory:

```bash
cd projects/project03_wireless_channel_modeling
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python tools/execute_notebooks.py
jupyter notebook
```

For Projects 01 and 02, to reproduce the recorded numerical results, use Python 3.12 and `requirements-repro.txt`. The general requirements support compatible versions; Monte Carlo values and rendering can vary across platforms. The benchmark uses independent seeds for separate configurations, and paired realizations only where intentionally comparing controlled faults. Zero-error observations are not zero true BER.

Open `docs/index.html` in a browser; no backend, network connection or Jupyter installation is required. The reading edition is `docs/technical-guide.html`; rebuild it from Markdown with `python -m projects.project01_digital_modulation.build_guide` if Pandoc is installed. To run the optional notebooks, install `requirements-notebooks.txt`.

## Roadmap

| Project | Engineering focus |
|---|---|
| **01 — Digital modem** | Complex symbol mapping, AWGN, ML/LLR, BER/EVM, adaptation and integration |
| **02 — RF link budget** | EIRP, path loss, receiver NF, sensitivity, link margin and coverage |
| **03 — Wireless channel** | Multipath, Rayleigh/Rician, delay and Doppler characterization |
| 04 — Waveform and sampling | Pulse shaping, matched filter, ISI and sampled waveform |
| 05 — OFDM | FFT/IFFT, cyclic prefix, resource grid, PAPR |
| 06 — Synchronization | Timing, CFO, sampling offsets, ICI |
| 07 — Channel estimation/equalization | Pilots, LS/LMMSE, ZF/MMSE |
| 08 — Antenna diversity | Selection, SC, EGC, MRC and correlation |
| 09 — MIMO and beamforming | Multiplexing, detection, precoding, CSI |
| 10 — Channel coding | FEC, soft information, BLER |
| 11 — RF impairments | Gain/phase, I/Q, PA and quantization |
| 12 — Link adaptation | MCS, BLER, reliability and throughput |
| 13 — Integrated PHY | End-to-end waveform system and validation |

Projects 01, 02 and 03 are implemented in this release. No RF hardware measurements or wireless-standard conformance claims are made. No separate reuse license has been granted. Symbol-level ideal synchronization, independent complex AWGN, uniform uncoded bits and reference-symbol energy normalization are deliberate assumptions. Packet and PHY overhead are excluded from the raw-rate calculations.

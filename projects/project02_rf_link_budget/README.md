# Project 02 — RF link budget, receiver sensitivity and coverage

**Majid Moradikia | Wireless PHY Systems Engineering Lab**

## Engineering question

Can a physical RF link budget predict the BER of a digital modem, and which modulation, power, receiver and bandwidth design meets a specified rate and range? This investigation connects the validated symbol-level modem of [Project 01](../project01_digital_modulation/README.md) to physical received signal energy and receiver noise. It is an educational analysis and reproducible simulation, not a new communications algorithm or hardware measurement.

**Reference case:** 2.4 GHz, 22 dBm EIRP, +1 dB net RX gain, path exponent 3, 5 dB NF, 290 K reference source, 10 Mbaud, 20 MHz noise measurement bandwidth, uncoded BER target 0.001 and 10 dB reserve. Net gain includes receiver feeder loss once; NF is input-referred after the feeder. All results use exact $k_BT_0$ (−173.975 dBm/Hz); the older Project 01 RF helper rounds to −174 dBm/Hz (0.025 dB difference).

## Results worth examining

| Investigation | Result |
|---|---|
| Physical link at 100 m | −77.05 dBm received power, 18.91 dB RF SNR, 21.92 dB symbol SNR, ideal EVM 8.014% |
| Fixed 40 Mbps architecture | 16-QAM at 10 Mbaud misses the 10 dB reserve by 4.62 dB; QPSK at 20 Mbaud needs only 0.89 dB additional link budget but uses 25 MHz rather than 12.5 MHz nominal bandwidth |
| Adaptive policy at 100 m | QPSK, 20 Mbps raw rate, 2.12 dB margin beyond the reserve; 16-QAM has favorable nominal BER but insufficient reserve |
| Physical BER validation | At each zero-reserve sensitivity distance, simulated BER is 0.000979–0.001030 vs analytical 0.001 (200,000 symbols each) |
| Controlled distance sweep | 28 forced-mode trials plus 8 reference cases, confidence-aware zero-error reporting; 23.4 million bit transmissions across trial instances |

![Predicted and simulated BER by distance. Open circles denote nonzero Monte Carlo BER; downward triangles are conservative upper bounds, not BER samples.](results/ber_distance.png)

## Technical investigation

| Step | Engineering question |
|---|---|
| [2.1 Power units and EIRP](theory/02_01_power_eirp.md) | How do conducted power, gains and losses fit into one budget? |
| [2.2 Path loss and propagation](theory/02_02_path_loss.md) | How does distance and frequency affect received power? |
| [2.3 Thermal noise and noise figure](theory/02_03_thermal_noise.md) | What noise reaches detection? |
| [2.4 RF SNR, Es/N0, Eb/N0](theory/02_04_snr_energy.md) | How do RF measurements drive symbol-level noise? |
| [2.5 Receiver sensitivity](theory/02_05_sensitivity.md) | How much input power does an uncoded modulation require? |
| [2.6 Link margin and coverage](theory/02_06_coverage.md) | What range satisfies a deterministic design reserve? |
| [2.7 Engineering trade-offs](theory/02_07_tradeoffs.md) | Which design meets 40 Mbps at 100 m? |
| [2.8 End-to-end RF simulator](theory/02_08_integration.md) | Do independently generated noise and decoded bits agree with theory? |

[Interactive laboratory on GitHub Pages](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/) · [Reading edition](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/technical-guide.html) · [Notebook reading editions](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/project02/notebooks.html) · [Offline laboratory](../../docs/project02/index.html) · [Offline guide](../../docs/project02/technical-guide.html) · [Interview review](interview_review.md) · [Three reproducible notebooks](notebooks/README.md).

## Reproduce from the extracted repository root

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m projects.project02_rf_link_budget.run_experiments
python -m projects.project02_rf_link_budget.build_figures
python -m projects.project02_rf_link_budget.build_lab
python -m projects.project02_rf_link_budget.build_guide
python -m projects.project02_rf_link_budget.build_notebook_pages
```

Pandoc is needed only to regenerate the HTML reading edition, not to read it. The lab is deliberately self-contained. Open `docs/project02/index.html` in a normal browser. Install `requirements-notebooks.txt` for Jupyter. Use Python 3.12 plus `requirements-repro.txt` for the recorded NumPy/SciPy/Matplotlib versions.

## Scope

[RF calculations](rf_link.py), [symbol simulation](end_to_end.py) and [results generator](run_experiments.py) are separate modules. [CSV and JSON datasets](results/) contain simulation settings, error counts, seed, analytical references and estimates. Paired distance cases reuse the seed intentionally for controlled comparisons; the individual symbols are independent. No coding, waveform sampling, timing/CFO, interference, fading, hardware impairments, standards limits or packet overhead are modeled. Nominal signal bandwidth and equivalent noise measurement bandwidth are distinct; the model assumes the full waveform is captured by the ideal detector. Rates are raw uncoded rates, not application goodput.

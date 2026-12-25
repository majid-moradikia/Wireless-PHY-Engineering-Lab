# Project 01 | Final confidence-aware BER revision — reviewer report

**Wireless PHY Systems Engineering Lab — Majid Moradikia**  
Private review, December 24, 2026. GitHub has not been changed.

## Release decision

All three AI reviewer agents approve the final revision for Majid's review. The revised BER sweep, static figure, interactive figure, technical documentation and optional BER notebook have passed technical and presentation checks. This is agent review, not independent human peer review or hardware validation.

| Reviewer | Verdict | Evidence |
|---|---|---|
| Senior wireless systems architect | PASS | Defined the statistically appropriate pointwise interval and zero-error bound methods for the model. Verified fixed budgets, exact/approximate interval formulas, seed independence, aggregate error moments and energy, all 51 tests, static and notebook plots, guide content, and interactive readouts/embedding. All 33 original nonextended points and other experiments preserved to numerical tolerance. |
| PHY software and validation engineer | PASS | Independently reproduced 103.8 million simulated bits, all 40 BER points, 29 two-sided intervals, 10 one-sided bounds and the one sparse QAM omission. Verified marker and whisker coordinates, all 15 chart renders, 97 control-state transitions, all 40 BER selections, exact data embedding, HTML navigation, responsive CSS, and 51 tests. |
| Technical interviewer / portfolio reviewer | PASS | Inspected the final static plot for layout and accuracy; checked chart semantics, four common-scale panels, fixed budgets, sparse-point annotation, confidence explanation, and guide/notebook consistency. Independently exercised 15 charts and 97 control-state changes, all 40 BER selections, and theory agreement (maximum relative difference approximately 1.01e-7). No blocking issues. |

The reviewers contributed to targeted changes (statistics/data, interactive chart, and static chart respectively), then cross-reviewed the integrated release. The lead separately reproduced all numerical fixtures using an independent threshold decoder and independently calculated interval and energy statistics, physically inspected the static figure, and validated the archive.

## What changed after Majid identified the floating points

- The static BER figure now presents four common-scale panels, preserving exact x locations while removing overlapping BPSK/QPSK data points.
- Dense analytical curves replace straight interpolation between widely spaced simulation operating points. A dedicated legend distinguishes theory, observed positive BER, pointwise two-sided 95% intervals, and one-sided 95% zero-error bounds.
- The plot explicitly notes that zero-error upper bounds depend on trial count, not SNR; they may rise when fewer bits are simulated. No artificial positive BER is assigned to zero errors.
- Seven fixed high-SNR operating points now use 12 million bits each, versus the original 600,000; the remaining 33 keep the original draws. The original 600,000 bits at each extended point are retained, with 19 independent, deterministically seeded draws of 600,000 additional bits. The fixed stopping rule has no observed-error early termination. The code combines counts and sufficient moments rather than storing all bits.
- For positive BPSK/QPSK independent-bit counts, the revised pointwise 95% interval is exact Clopper–Pearson. For positive higher-order QAM, within-symbol bit errors may correlate: a symbol-based normal interval is reported only when there are at least 50 error-containing and 50 error-free symbols. This is an explicitly approximate rule, not a finite-sample coverage guarantee.
- Zero errors are reported as zero observed counts plus the exact one-sided upper bound (independent bits for BPSK/QPSK; independent symbols for higher QAM, using SER as a conservative BER upper bound). The intervals/bounds are pointwise, not simultaneous confidence bands.
- At 16-QAM 14 dB, only 42 errored symbols were observed. The positive measurement is shown, while the approximate interval is deliberately withheld and annotated. The budget was not changed after observing the count.
- The interactive lab reports the selected modulation and SNR, analytical BER, positive observation or zero count, number of bits and errors, expected errors, interval/bound type and limits, and an interpretation. The mobile layout is structurally responsive, with a scrollable plot and readable axis fonts on narrow screens.
- The guide includes a high-SNR worked example. The optional notebook calls the exact same plot helper as the experiment driver. The chart, code, CSV/JSON and both HTML versions are synchronized.

## Results: fixed-budget high-SNR extensions

| Modulation | Eb/N0 (dB) | Bits | Errors | Recorded BER | Pointwise 95% inference |
|---|---:|---:|---:|---:|---|
| BPSK | 10 | 12,000,000 | 49 | 4.0833e-6 | [3.0209e-6, 5.3984e-6] exact |
| BPSK | 12 | 12,000,000 | 0 | 0 observed | upper 2.4964e-7 |
| QPSK | 10 | 12,000,000 | 42 | 3.5000e-6 | [2.5225e-6, 4.7310e-6] exact |
| QPSK | 12 | 12,000,000 | 0 | 0 observed | upper 2.4964e-7 |
| 16-QAM | 14 | 12,000,000 | 42 | 3.5000e-6 | withheld: insufficient error-containing symbols |
| 16-QAM | 16 | 12,000,000 | 0 | 0 observed | upper 9.9858e-7 (symbol-based) |
| 64-QAM | 18 | 12,000,000 | 80 | 6.6667e-6 | [5.2058e-6, 8.1275e-6] approximate |

At BPSK 10 dB, theory predicts 3.8721e-6. The old measured BER (1/600,000) was 1.6667e-6; the expanded measured BER (49/12 million) is 4.0833e-6. The exact pointwise interval contains the analytical BER. At BPSK 12 dB, observing no errors in 12 million bits gives a much tighter upper bound than no errors in only 600,000 bits at 14 dB (4.9929e-6). This explains the otherwise surprising rise in triangle markers.

## Final integrated validation

| Check | Result |
|---|---|
| Python regression tests | 51/51 passed (45 original plus six confidence/budget tests) |
| Monte Carlo BER benchmark | 40 points: 33 × 600,000 + 7 × 12,000,000 = 103,800,000 bits; independently reproduced |
| Pointwise inference | 12 exact positive-count independent-bit intervals, 17 approximate symbol-based intervals, 10 zero-error upper bounds, 1 withheld QAM interval |
| Threshold verification | 12 points × 600,000 bits = 7.2 million bits |
| RF-to-PHY benchmark | 7 conditions; 6 active × 600,000 bits = 3.6 million bits |
| EVM / matched-EVM / faults | 6 sweep points, 2 matched-EVM cases, 3 paired diagnostic cases |
| Analytical thresholds and dynamic policies | 16 thresholds; 7 policies on the same 32-interval synthetic trace |
| Interactive charts | 15 chart containers; 97 control-state changes and every one of 40 BER selections verified via DOM-emulated JavaScript |
| Notebook deliverables | 3 optional notebooks; revised BER notebook code rerun in Python, including saved output and chart |
| Documentation and data | 8 sections; synchronized guide, notebook, CSV and JSON; local Markdown/HTML links and embedded assets verified |
| Complete source archive | 53 files; ZIP integrity verified |

All 33 nonextended BER rows and the original non-BER numerical fixtures retain their counts and prior results (up to floating-point roundoff). The previous technical validation remains in force: mapping, noise normalization, analytical QAM references, receiver decisions, EVM, threshold selection, RF link and fault diagnosis.

## End-to-end findings retained from the approved initial revision

- At nominal Es/N0 of 19 dB, 16-QAM at −80 dBm received power, 5 dB noise figure, 10 Msymbol/s selects 40 Mbps raw rate, measures 11.24% EVM and observes 17 bit errors in 600,000 bits.
- A 15° phase-only example has zero observed errors and approximately the same EVM as an AWGN example with BER 0.0328083; EVM alone does not uniquely determine the impairment or BER.
- A 1 dB margin and 1 dB upgrade hysteresis in the synthetic trace give 23.75 Mbps average scheduled raw rate and zero predicted target-BER violations among 27 active intervals, with five silent intervals. This is not a guarantee outside this trace.

## Reproduction and remaining limitations

From the extracted repository root, install requirements and run:

```bash
python -m unittest discover -s tests -v
python -m projects.project01_digital_modulation.run_experiments
python -m projects.project01_digital_modulation.build_demo
# Optional standalone technical reading edition (requires Pandoc):
python -m projects.project01_digital_modulation.build_guide
```

The BER sweep is an ordinary symbol-level Monte Carlo experiment, not importance sampling. The increased fixed sample budgets improve precision near the selected high-SNR points, not at all SNRs. Rare zero-error points remain upper limits, and the omitted 16-QAM interval is intentional. There is no claim of measuring arbitrarily small BER.

Desktop and mobile graphical-browser rendering could not be checked because the available Chromium launcher lacks a browser executable. The reviewers verified all JavaScript chart and control behavior programmatically and checked responsive CSS, but the actual visual experience and live GitHub Pages deployment remain publication gates. Native Jupyter execution was unavailable; the revised notebook code was executed directly in Python and its saved outputs checked. No RF hardware validation, channel coding, multipath, synchronization estimator, MIMO or standards compliance is claimed.

No public repository updates have been made. All three reviewers recommend the revision for Majid's review before publication.

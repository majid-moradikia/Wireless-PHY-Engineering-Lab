# Project 01 | Digital modem engineering and validation

**Engineering question:** Given receiver noise, received power and a fixed symbol rate, which uncoded modulation provides the highest raw bit rate that satisfies a specified BER target? Can the predicted performance be reproduced numerically, and can we diagnose deviations?

This project implements a reusable, coherent, complex-baseband modem for BPSK, QPSK, 16-QAM and 64-QAM. The design process connects the mathematics of digital communications to Python implementation, statistical validation, practical link-adaptation decisions and receiver troubleshooting.

## Architecture

```mermaid
flowchart LR
    C["RF conditions"] --> S["SNR calculation"]
    S --> A["Modulation selection"]
    B["Information bits"] --> M["Gray mapper"]
    A --> M
    M --> N["Complex AWGN / impairment"]
    N --> D["ML-equivalent receiver"]
    D --> R["Recovered bits"]
    B --> V["BER / EVM / theory"]
    R --> V
    M --> V
    N --> V
```

**Boundary of the model.** Uncoded, equiprobable bits; symbol-rate baseband samples; identity channel with ideal timing and carrier synchronization except for explicit fault injection; average reference symbol energy $E_s=1$ unless configured otherwise. RF link calculations assume a receiver near 290 K, specified equivalent noise bandwidth and input-referred noise figure. No filters, RF hardware, channel estimation, OFDM, coding, packet scheduler or standards-compliance claim is implied.

## Engineering sequence

| Section | Focus | Engineering deliverable |
|---|---|---|
| [1.1 — BPSK](theory/01_01_bpsk.md) | I/Q representation, decisions and energy | Analytically tractable reference modem |
| [1.2 — QPSK and QAM](theory/01_02_qpsk_qam.md) | Gray mapping, normalization, constellation spacing | Reusable higher-order mapper |
| [1.3 — AWGN](theory/01_03_awgn.md) | Complex noise and SNR accounting | Calibrated channel |
| [1.4 — Digital receiver](theory/01_04_receiver.md) | ML detection, slicer, soft decisions | Hard and soft demapper |
| [1.5 — BER](theory/01_05_ber.md) | Exact theory, Monte Carlo and uncertainty | Statistical receiver validation |
| [1.6 — EVM](theory/01_06_evm.md) | EVM, SNR and impairment signatures | Signal-quality diagnostics |
| [1.7 — Adaptive modulation](theory/01_07_adaptation.md) | Reliability constraint, thresholds, margin and hysteresis | Link-adaptation policy |
| [1.8 — Integration](theory/01_08_integration.md) | RF-to-PHY experiment, system validation and fault injection | Complete symbol-level modem |

## Explore the results

- [Interactive laboratory](../../docs/index.html): controlled experiments across the eight sections (open locally or through GitHub Pages once deployed).
- [Source code](../../shared_phy): separate mapper, channel, receiver, theoretical reference, metrics, adaptation and link-budget functions.
- [Numerical experiments](experiment.py): integrate the independent blocks rather than duplicate their implementations.
- [Recorded data](results): BER and EVM sweeps, exact thresholds and threshold verification, dynamic adaptation, RF-to-PHY link sweep and fault-injection results.
- [Tests](../../tests): independent checks on the assumptions and outputs.
- [Interview review](interview_review.md): concise formulas, implementation pitfalls and architecture-level questions.

## Validation strategy

The theoretical and simulated results are intentionally distinguishable. Analytical BER curves and thresholds use the ideal AWGN model. Monte Carlo points report finite trial counts and observed errors; zero observed errors never establish true BER of zero. For QAM, the simulation treats independent symbol-level error fractions as the statistical sampling units because bit errors within a symbol can be dependent. The synthetic adaptation trace uses predicted BER at each interval, not measured RF telemetry.

## Reproducible benchmark

| Experiment | Configuration | Principal result |
|---|---|---|
| BER sweep | 4 modulations, 10 Eb/N0 points each; 600,000 bits at 33 points, 12 million at seven predeclared rare-error points | Theory compared with 103.8 million simulated bits; positive-count intervals and one-sided zero-count bounds |
| EVM sweep | 16-QAM at 6 symbol-SNR points | Measured RMS EVM follows the AWGN reference |
| Matched EVM | AWGN vs 15° phase rotation, same approximate RMS EVM | EVM 26.123% vs 26.105%; BER 3.2808% vs 0 observed |
| Threshold validation | 4 modulations × 3 SNR offsets | 7.2 million simulated bits; measured BER near $10^{-3}$ at calculated thresholds |
| Adaptation trace | 32 equal-time synthetic SNR intervals | 1 dB margin + 1 dB hysteresis: 23.75 Mbps average raw rate, 0/27 active-interval BER violations |
| Link sweep and faults | 7 power cases (6 active), 3 paired fault cases | Expected mode transitions; large phase-induced BER despite unchanged noise-only SNR |

These are controlled software experiments. The policy comparison uses analytical expected BER; the BER and EVM sweeps, threshold tests, capstone and fault cases use actual Monte Carlo samples.

## Reference operating point

At a received power of −80 dBm, 5 dB noise figure, 10 Msymbol/s and an assumed 12.5 MHz equivalent noise bandwidth, the nominal noise floor is −98.03 dBm, in-band SNR is 18.03 dB and $E_s/N_0$ is 19.00 dB. A target BER of $10^{-3}$ with a 1 dB margin selects 16-QAM (40 Mbps raw rate). Noise-only theoretical EVM is 11.22%. The integrated experiments compare simulated EVM/BER with those expected values and inject an incorrect noise scale and uncompensated phase rotation.

**Reproduction:** use the commands in the [root README](../../README.md). Start from the reference operating point, inspect the link-sweep and fault datasets, then modify the power, noise figure, target or margin. The subsequent projects extend the same modules to RF link budgets, realistic channels and more complete transmit/receive chains.

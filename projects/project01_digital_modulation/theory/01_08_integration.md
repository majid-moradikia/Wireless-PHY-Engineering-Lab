# 1.8 — End-to-end modem integration and fault diagnosis

[Previous: adaptive modulation](01_07_adaptation.md) · [Project overview](../README.md)

## Engineering question

Can we connect physical receiver conditions to the performance of our symbol-level modem, then reproduce and diagnose that performance with analytical references and controlled simulated faults?

Assume received power $P_{RX}$ in dBm, input-referred receiver noise figure $NF$ in dB, thermal noise density near −174 dBm/Hz, equivalent noise bandwidth $B_N$ and uncoded symbol rate $R_s$:

$$
P_N=-174+10\log_{10}B_N+NF,
\qquad
\mathrm{SNR}_{\mathrm{RF,dB}}=P_{RX}-P_N.
$$

$$
(E_s/N_0)_{\mathrm{dB}}=\mathrm{SNR}_{\mathrm{RF,dB}}+
10\log_{10}(B_N/R_s).
$$

For constant input-referred noise density, the bandwidth factors cancel: $E_s/N_0$ is determined by received power, symbol rate and noise density. The in-band SNR alone is not the symbol SNR. Assuming a nominal raised-cosine occupied bandwidth $(1+\alpha)R_s$ equals the noise-equivalent bandwidth is a controlled design assumption, not a universal hardware identity.

With $E_s=1$ in the baseband simulation, set $N_0=10^{-\gamma_{s,\mathrm{dB}}/10}$. Only ratios need to match physical RF units; the normalized mapper does not transmit power values in watts.

## Reference design

| Parameter | Value |
|---|---:|
| Received signal power | −80 dBm |
| Receiver noise figure | 5 dB |
| Symbol rate | 10 Msymbol/s |
| Assumed occupied/noise-equivalent bandwidth | 12.5 MHz |
| Target BER | $10^{-3}$ |
| SNR safety margin | 1 dB |
| Calculated receiver noise floor | −98.03 dBm |
| Calculated RF SNR | 18.03 dB |
| Calculated $E_s/N_0$ | 19.00 dB |
| Selected modulation | 16-QAM |
| Raw rate | 40 Mbps |
| Theoretical noise-only RMS EVM | 11.22% |

Changing the symbol rate at constant received power changes available energy per symbol. For an increase from 10 to 20 Msymbol/s with the same effective noise density, $E_s/N_0$ drops by approximately 3.01 dB.

## Reusing the modules

```python
import numpy as np
from shared_phy.link_budget import calculate_link_snr
from shared_phy.adaptation import calculate_thresholds, select_modulation
from shared_phy.modem import modulate
from shared_phy.channel import add_awgn
from shared_phy.receiver import detect_slicer
from shared_phy.metrics import calculate_ber, evm_rms

rf_snr, esn0 = calculate_link_snr(-80, 5, 12.5e6, 10e6)
M = select_modulation(esn0, calculate_thresholds(1e-3), margin_db=1)
if M:
    rng = np.random.default_rng(42)
    k = int(np.log2(M))
    bits = rng.integers(0, 2, 600_000, dtype=np.int8)
    tx = modulate(bits, M)
    rx, noise, n0 = add_awgn(
        tx, esn0, k=k, reference="esn0", rng=rng
    )
    _, recovered = detect_slicer(rx, M)
    print(M, 10e6*k, calculate_ber(bits, recovered), evm_rms(tx, rx))
else:
    print("Outage: no eligible modulation")
```

The capstone experiment in [experiment.py](../experiment.py) automates this workflow rather than reimplement individual algorithms.

## Integration experiments

- **RF-power sweep:** vary received power from −94 to −72 dBm across seven operating points; apply a 1 dB margin and declare outage when none of the four modulations qualifies. Compare raw rate, analytical BER/EVM, simulated error count and EVM. Each active point uses 600,000 simulated bits.
- **Fault injection:** at the −80 dBm reference point, use the same bit and underlying noise realization for the healthy system, doubled noise variance (multiply noise by $\sqrt2$), and residual common 25° phase rotation (multiply the transmitted signal by $e^{j25\pi/180}$ before adding noise). Keep the selected mode fixed for a controlled receiver comparison.

| Received power | Selected modulation | Raw rate | Measured RMS EVM | Bit errors |
|---|---|---:|---:|---:|
| −94 dBm | Outage | 0 Mbps | — | — |
| −90 dBm | BPSK | 10 Mbps | 35.50% | 23 |
| −86 dBm | QPSK | 20 Mbps | 22.37% | 2 |
| −82 dBm | QPSK | 20 Mbps | 14.12% | 0 |
| −80 dBm | 16-QAM | 40 Mbps | 11.24% | 17 |
| −76 dBm | 16-QAM | 40 Mbps | 7.07% | 0 |
| −72 dBm | 64-QAM | 60 Mbps | 4.47% | 0 |

![Raw rate selected across the RF sweep](../results/link_rate.png)

The six active link-power cases use independent random-number streams. The cases with zero observed errors report finite-sample observations, not true zero error probabilities. Outage has no transmitted bits or received symbols, so EVM and BER are undefined rather than zero.

The controlled experiment distinguishes plausible root causes:

| Case | Noise-only Es/N0 | Expected uncorrected EVM | Diagnostic |
|---|---:|---:|---|
| Healthy | 19.00 dB | 11.22% | Reference AWGN |
| Doubled noise | 15.99 dB | 15.87% | 3 dB calibration penalty |
| 25° phase error | 19.00 dB | 44.72% | Increased error despite unchanged noise-only SNR |

Actual paired-fault outputs (600,000 input bits each; same transmitted bits and initial noise draw):

| Case | Measured noise-only Es/N0 | Measured EVM | Bit errors | BER |
|---|---:|---:|---:|---:|
| Healthy | 19.00 dB | 11.22% | 18 | 0.000030 |
| Doubled noise | 15.99 dB | 15.87% | 1,056 | 0.001760 |
| 25° phase rotation | 19.00 dB | 44.71% | 105,601 | 0.176002 |

The fault dataset also retains the nominal healthy-link theoretical BER/EVM for comparison. Those reference values are not predictions for an uncompensated distorted link.

The last case is why a good SNR measurement is not sufficient to assert a healthy demodulator. Compare the numerical results and error counts in the [fault dataset](../results/faults.csv). In real hardware the true aligned reference and true noise realization may not be available; use calibrated references, pilots, instruments and controlled test conditions.

## Release validation checklist

| Layer | Acceptance condition |
|---|---|
| Mapping | Complete label loopback, correct Gray adjacency and average energy |
| Channel | Correct SNR convention, I/Q variances and measured complex noise power |
| Receiver | Generic ML and slicer agree on non-tied observations; finite stable LLRs |
| Metrics | BER vs independent exact theory; EVM vs pure-noise reference; explicit sample counts |
| Adaptation | Correct thresholds and margin, no eligible mode → outage, explicit transitions |
| Integration | RF-to-symbol SNR conversion, correct rate and selected mode, diagnosed fault response |
| Reproduction | Fixed seeds/configuration, source code, recorded datasets and automated checks |

**Recorded data:** [link sweep](../results/link_sweep.csv) · [faults](../results/faults.csv) · [all results](../results/results.json)

**Implementation:** [link_budget.py](../../../shared_phy/link_budget.py) · [experiment.py](../experiment.py) · [tests](../../../tests)

**Interview takeaway:** demonstrate a complete line of reasoning from the RF conditions, through SNR accounting and modem configuration, to measured results and actionable diagnostics. This is a symbol-level modem, not a hardware characterization or a full standards-compliant wireless PHY.

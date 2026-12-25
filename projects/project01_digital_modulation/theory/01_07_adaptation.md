# 1.7 — Adaptive modulation: rate constrained by reliability

[Previous: EVM](01_06_evm.md) · [Next: integration](01_08_integration.md)

## Engineering question

At fixed symbol rate, received average symbol energy and noise variance, how should a modem select its highest feasible modulation? How does imperfect SNR estimation affect a threshold policy?

For the available constellation set $\mathcal M=\lbrace 2,4,16,64\rbrace$, an uncoded rate-constrained policy solves

$$
M^*(\gamma_s)=\underset{M\in\mathcal M}{\arg\max}\quad R_s\log_2 M,
\qquad
P_b(M,\gamma_s)\le P_{\mathrm{target}}.
$$

If the feasible set is empty, declare outage and assign zero raw transmission rate. The thresholds are expressed in **symbol SNR**, not bit SNR: increasing $M$ at fixed $E_s/N_0$ reduces $E_b/N_0$.

For BPSK:

$$
\gamma_{s,\mathrm{threshold}}=\frac{[Q^{-1}(P_{\mathrm{target}})]^2}{2}.
$$

QPSK has the same bit-SNR threshold and twice that linear symbol SNR. For QAM, numerically solve $P_b(M,\gamma_s)-P_{\mathrm{target}}=0$ using the exact AWGN BER from Section 1.5, not the nearest-neighbor approximation.

| Modulation | Es/N0 threshold for BER $10^{-3}$ | Raw rate at 10 Msymbol/s |
|---|---:|---:|
| BPSK | 6.79 dB | 10 Mbps |
| QPSK | 9.80 dB | 20 Mbps |
| 16-QAM | 16.54 dB | 40 Mbps |
| 64-QAM | 22.55 dB | 60 Mbps |

## Robust policy

The estimated SNR in dB can be modeled as $\hat\gamma=\gamma+\epsilon$. A positive estimate error can violate the true BER constraint. Add a safety margin $\Delta$ to the switching threshold and an additional upgrade hysteresis $H$:

$$
\hat\gamma\ge T_M+\Delta+H\ \text{ for an upgrade from a feasible active mode,}
$$

$$
\hat\gamma\ge T_M+\Delta\quad \text{to retain mode }M.
$$

If the previous active mode is infeasible, downgrade immediately to the highest eligible mode; if none qualifies, declare outage. From outage, the baseline policy restarts with the highest feasible mode. This explicit restart convention matters for reproducing mode-transition counts.

```python
from shared_phy.adaptation import (
    calculate_thresholds, select_modulation, select_robust_modulation
)

thresholds = calculate_thresholds(1e-3)
print(select_modulation(18, thresholds))  # 16-QAM: M=16
mode = 0
trace = [7, 11, 17, 19, 24, 16, 4]

for estimated_snr in trace:
    mode = select_robust_modulation(
        estimated_snr, thresholds, previous=mode,
        margin=1.0, hysteresis=1.0
    )
    print(estimated_snr, mode)
```

A margin is not a general reliability guarantee: its benefit depends on estimation errors, feedback latency, channel dynamics and model mismatch. Hysteresis reduces unnecessary switches at the potential cost of rate.

## Policy evaluation

Tests compare fixed modes, basic adaptation, margin-only adaptation and margin-plus-hysteresis using the **same** synthetic SNR trace. Evaluated metrics are average raw rate (including outages), active interval fraction, constraint-violation intervals, mode transitions and aggregate predicted BER. If equal-length intervals carry different bits per symbol, aggregate BER must be bit weighted:

$$
\bar P_b=\frac{\sum_t k_t P_b(M_t,\gamma_{s,t})}{\sum_t k_t},\qquad
k_t=0\ \text{in outage}.
$$

For each active interval use the true scripted SNR to evaluate predicted BER, not the estimate used to choose the mode. The trace is an analytical policy comparison, not a hardware measurement.

### Recorded results

The Monte Carlo threshold test uses 600,000 bits per point at the exact threshold and offsets ±1 dB (12 points in total).

| Modulation | BER at −1 dB | BER at threshold | BER at +1 dB |
|---|---:|---:|---:|
| BPSK | 0.0029533 | 0.0010083 | 0.0002417 |
| QPSK | 0.0029383 | 0.0009750 | 0.0002717 |
| 16-QAM | 0.0028100 | 0.0009817 | 0.0002917 |
| 64-QAM | 0.0026250 | 0.0010333 | 0.0002967 |

At the thresholds, all four values are near the intended BER and differ slightly due to Monte Carlo uncertainty.

For the 32-interval synthetic channel-quality trace, fixed 10 Msymbol/s, target BER $10^{-3}$ and estimation error −0.8 to +0.9 dB:

| Policy | Avg. raw rate (Mbps) | Predicted BER violations / active intervals | Aggregate expected BER | Mode transitions |
|---|---:|---:|---:|---:|
| Fixed BPSK | 10.00 | 2/32 | 0.000523 | 0 |
| Fixed QPSK | 20.00 | 8/32 | 0.003729 | 0 |
| Fixed 16-QAM | 40.00 | 19/32 | 0.035818 | 0 |
| Fixed 64-QAM | 60.00 | 27/32 | 0.089424 | 0 |
| Basic adaptive | 29.38 | 5/29 | 0.000537 | 16 |
| Adaptive, 1 dB margin | 24.69 | 0/27 | 0.000082 | 12 |
| Adaptive, 1 dB margin + 1 dB hysteresis | 23.75 | 0/27 | 0.000073 | 11 |

Transition counts include entry into and exit from outages, with no transition counted before the first interval. The most conservative adaptive policy yields 2.375× the raw rate of fixed BPSK but only 27/32 (84.375%) activity. It avoids predicted BER violations on this trace; that is not a universal reliability guarantee. The scripted maximum estimation error is below the chosen margin.

### Goodput caveat

With $L_b$ independent bits each in error with probability $p$, the packet error probability is $1-(1-p)^{L_b}$. At BER $10^{-3}$ and 1,000 independent bits, packet failure probability is about 63.2%. Higher-order QAM errors can be dependent within a symbol. Framing, coding, retransmissions and useful payload time make actual goodput differ from raw PHY rate.

**Recorded data:** [thresholds](../results/thresholds.csv) · [Monte Carlo threshold validation](../results/threshold_validation.csv) · [dynamic trace](../results/adaptation_trace.csv) · [policy summary](../results/adaptation_summary.csv)

**Implementation:** [adaptation.py](../../../shared_phy/adaptation.py) · [theory.py](../../../shared_phy/theory.py)

**Interview takeaway:** practical link adaptation optimizes a reliability/rate objective under imperfect, delayed channel information. Explain conservative thresholds, hysteresis, outages, weighted metrics and why maximizing raw throughput alone is insufficient.

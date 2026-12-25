# 2.7 — Engineering trade-offs and PHY design decisions

## Design challenge
Achieve a raw uncoded 40 Mbps at 100 m, target BER 0.001, 10 dB reserve, nominal bandwidth at most 25 MHz. Initial EIRP 22 dBm, NF 5 dB, 2.4 GHz, net RX gain +1 dB, path exponent 3, roll-off 0.25. No assumed coding or packet overhead.

## Power, frequency and noise figure
A link-budget improvement $\Delta L$ gives:

$$
d_{\mathrm{new}}/d_{\mathrm{old}}=10^{\Delta L/(10n)}
$$

A +3 dB EIRP or −3 dB NF both move 16-QAM coverage from 70.15 to 88.31 m, if other conditions and reference planes remain fixed. For $n=3$, range rises 25.9%, not 100%. TX power has PA efficiency, battery, interference and compliance implications; NF improvement has RF-chain cost and gain/linearity impacts. +3 dB antenna gain has the same ideal budget effect where the pattern provides that gain, potentially at the expense of coverage direction/orientation.

For fixed antenna gains, exponent and reference distance, frequency change adds $20\log_{10}(f_2/f_1)$ to the reference loss and gives range ratio $(f_1/f_2)^{2/n}$. At 5/6 GHz, the 16-QAM range becomes 43.00/38.08 m. Do not infer actual band preference from this alone.

## Fixed symbol rate versus fixed bit rate
$$
R_b=R_s\log_2(M)
$$

$$
B_{\mathrm{signal}}=(1+\alpha)R_s
$$

Doubling symbol rate increases raw bit rate and ideal required received power by 3.01 dB at fixed modulation and noise density. At fixed 40 Mbps, symbol rate becomes $R_s=R_b/\log_2(M)$, and sensitivity is governed by required Eb/N0:

$$
P_{\mathrm{sens}}=R_bN_0\gamma_{b,\mathrm{req}}
$$

Here effective $N_0$ includes NF. Gray-coded QPSK and BPSK have equal ideal BER versus Eb/N0. QPSK needs half the BPSK symbol rate and nominal signal bandwidth at fixed bit rate.

| Mode | Mbaud | Nominal BW (MHz) | Sensitivity (dBm) | Range (m) | Residual at 100 m (dB) |
|---|---:|---:|---:|---:|---:|
| BPSK | 40.00 | 50.00 | −86.165 | 93.42 | −0.887 |
| QPSK | 20.00 | 25.00 | −86.165 | 93.42 | −0.887 |
| 16-QAM | 10.00 | 12.50 | −82.432 | 70.15 | −4.620 |
| 64-QAM | 6.67 | 8.33 | −78.187 | 50.64 | −8.865 |

![Same raw bit rate, different nominal bandwidth and coverage.](../results/fixed_rate_tradeoffs.png)

## Evaluate alternatives

| Option | EIRP (dBm) | NF (dB) | BW (MHz) | Residual (dB) | Feasible |
|---|---:|---:|---:|---:|---|
| Original 16-QAM | 22 | 5 | 12.5 | −4.62 | No |
| Increase EIRP 5 dB | 27 | 5 | 12.5 | +0.38 | Yes |
| Reduce NF 3 dB | 22 | 2 | 12.5 | −1.62 | No |
| Increase EIRP 2 dB and reduce NF 3 dB | 24 | 2 | 12.5 | +0.38 | Yes |
| QPSK 20 Mbaud | 22 | 5 | 25 | −0.89 | No |
| QPSK 20 Mbaud and NF 4 dB | 22 | 4 | 25 | +0.11 | Yes |

## Python
```python
from dataclasses import replace
from projects.project02_rf_link_budget.rf_link import (
    RFConfig, compare_fixed_rate, evaluate
)
cfg = RFConfig()
for row in compare_fixed_rate(40, 100, cfg, 25e6):
    print(row["mode"], round(row["residual_margin_db"], 2),
          row["bandwidth_mhz"], row["feasible"])

better = replace(cfg, symbol_rate=20e6, nf_db=4)
print(evaluate(4, 100, better, 25e6)["feasible"]) # True
print(evaluate(4, 100, better, 20e6)["feasible"]) # False
```

The original 16-QAM design provides 40 Mbps but has insufficient reserve even though its nominal BER is far below target. QPSK at 20 Mbaud plus a 1 dB NF improvement meets the model target without raising EIRP, using twice the original bandwidth. Its 0.11 dB residual beyond the reserve is narrow; hardware and environmental assumptions must be validated. BPSK would need 50 MHz and cannot fit the 25 MHz limit.

**Experiment:** in the design panel reduce NF to 4 dB, then reduce bandwidth limit from 25 to 20 MHz. Which architecture becomes impossible? Try a +5 dB EIRP design. The final choice depends on cost, energy budget, antenna/RF constraints and measured channel statistics.

[Next: end-to-end simulation](02_08_integration.md)

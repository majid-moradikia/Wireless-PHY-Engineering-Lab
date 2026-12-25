# 2.5 — Receiver sensitivity

## Engineering question
What minimum received power achieves a specified uncoded BER?

## Invert the BER model
The exact coherent Gray-coded AWGN BER functions from Project 01 are inverted numerically to obtain the required symbol SNR. For BPSK (and Gray-coded QPSK as a function of Eb/N0):

$$
P_b=Q(\sqrt{2E_b/N_0})
$$

For square higher-order QAM, the shared implementation integrates one-axis Gaussian transition probabilities with Hamming-distance weighting, including jumps over multiple decision regions. This avoids relying on a high-SNR approximation at low SNR.

For target BER 0.001:

$$
P_{\mathrm{sens,dBm}}=N_{\mathrm{th,dBm/Hz}}+NF+10\log_{10}(R_s)+\gamma_{s,\mathrm{req,dB}}
$$

Here $N_{\mathrm{th,dBm/Hz}}$ in this expression denotes thermal density before receiver noise-factor scaling (−173.975 dBm/Hz). Equivalently use effective noise density $k_BT_0F$ in linear form, $P_{\mathrm{sens}}=R_sN_0\gamma_{s,\mathrm{req}}$.

| Mode | Required Es/N0 (dB) | Sensitivity (dBm), NF 5 dB, Rs 10 Mbaud |
|---|---:|---:|
| BPSK | 6.790 | −92.186 |
| QPSK | 9.800 | −89.175 |
| 16-QAM | 16.543 | −82.432 |
| 64-QAM | 22.549 | −76.426 |

## Python
```python
from shared_phy.adaptation import calculate_thresholds
from projects.project02_rf_link_budget.rf_link import RFConfig, sensitivity_dbm

cfg = RFConfig()
th = calculate_thresholds(cfg.target_ber)
for M in [2, 4, 16, 64]:
    print(M, round(th[M], 3), round(sensitivity_dbm(M, cfg, th), 3))
```

Output is the table above. A stricter BER target raises the required SNR, and doubling symbol rate increases required input power by 3.01 dB. Neither change is an extra "margin."

Real sensitivity is measured using defined packet/BLER/PER/throughput and receiver test conditions; the value here is an ideal uncoded AWGN threshold, not a product specification.

**Experiment:** select another BER target in the lab and compare required receiver power for all four modes.

[Next: link margin and coverage](02_06_coverage.md)

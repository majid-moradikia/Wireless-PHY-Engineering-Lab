# 2.6 — Link margin and maximum coverage

## Engineering question
How far can the link communicate while meeting a specified deterministic reliability reserve?

## Margins and boundary
$$
L_{\mathrm{raw}}=P_r-P_{\mathrm{sens}}
$$

$$
L_{\mathrm{residual}}=P_r-P_{\mathrm{sens}}-L_{\mathrm{reserve}}
$$

The design meets its criterion if residual margin is nonnegative. Solving for the maximum distance:

$$
d_{\max}=d_0 10^{(\mathrm{EIRP}+G_{r,\mathrm{net}}-P_{\mathrm{sens}}-L_{\mathrm{reserve}}-PL(d_0))/(10n)}
$$

If available power at $d_0$ is below sensitivity plus reserve, there is no valid modeled coverage (the function returns None). A link that misses reserve may still communicate at nominal conditions. A fixed 10 dB reserve does not define outage probability without a stochastic loss model.

| Modulation | Raw rate (Mbps) | Raw margin at 100 m (dB) | Residual margin (dB) | 10 dB-reserved range (m) |
|---|---:|---:|---:|---:|
| BPSK | 10 | 15.134 | 5.134 | 148.29 |
| QPSK | 20 | 12.123 | 2.123 | 117.70 |
| 16-QAM | 40 | 5.380 | −4.620 | 70.15 |
| 64-QAM | 60 | −0.626 | −10.626 | 44.24 |

![Coverage with and without a 10 dB reserve under the same model.](../results/coverage.png)

## Python
```python
from projects.project02_rf_link_budget.rf_link import evaluate, max_distance
row = evaluate(16, 100)
print(round(row["raw_margin_db"], 2))       # 5.38
print(round(row["residual_margin_db"], 2))  # -4.62
print(round(max_distance(16), 2))            # 70.15
```

At 100 m only BPSK and QPSK satisfy the margin requirement; choose QPSK for the higher fixed-symbol-rate raw rate. Adaptive selection is a policy, not proof of packet reliability. A 3 dB link budget improvement multiplies range by $10^{3/(10n)}$; with $n=3$, approximately 1.259.

**Experiment:** change reserve from 10 to 0 dB, then compare ideal sensitivity range and engineered range. This is not a measured coverage map.

[Next: engineering trade-offs](02_07_tradeoffs.md)

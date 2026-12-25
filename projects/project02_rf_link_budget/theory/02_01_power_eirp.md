# 2.1 — Power units and EIRP

## Engineering question
How do we convert a transmitter's conducted RF power to a power budget at the receiver without mixing units?

## Power conversions
Watts describe absolute power. The dBm unit expresses power relative to 1 mW. A dB is a dimensionless ratio, dBi is antenna gain relative to an isotropic radiator.

$$
P_{\mathrm{dBm}}=10\log_{10}(P_{\mathrm{W}})+30
$$

$$
P_{\mathrm{W}}=10^{(P_{\mathrm{dBm}}-30)/10}
$$

For a ratio of powers, $G_{\mathrm{dB}}=10\log_{10}(P_2/P_1)$. Add gains and subtract losses expressed in dB; do not add two absolute dBm values to sum physical powers. For two independent equal-power sources, total power doubles (+3.01 dB).

## Equivalent isotropically radiated power
$$
\mathrm{EIRP}=P_{\mathrm{TX,dBm}}+G_{\mathrm{TX,dBi}}-L_{\mathrm{TX,dB}}
$$

Example: 20 dBm conducted transmitter power, 3 dBi TX antenna gain, 1 dB TX feeder loss yields 22 dBm EIRP (158.49 mW isotropic-equivalent radiated power, not actual PA output). At the receiver, 2 dBi antenna gain minus 1 dB feeder loss gives net gain +1 dB.

$$
P_r=\mathrm{EIRP}+G_{r,\mathrm{net}}-PL
$$

The receiver input is after the feeder. All RX gains/losses are in net gain once; NF is referenced at the subsequent receiver input. Assume the reference source at 290 K.

## Python implementation and output
```python
from projects.project02_rf_link_budget.rf_link import (
    dbm_to_w, w_to_dbm, eirp_dbm
)

tx = dbm_to_w(20)
eirp = eirp_dbm(20, 3, 1)

print(round(tx, 3), eirp, round(dbm_to_w(eirp), 5))
# 0.1 22.0 0.15849
print(round(w_to_dbm(0.2), 3))
# 23.01
```

The conversion uses 10 log for power; 20 log applies to amplitude ratios when impedance/normalization makes power proportional to squared amplitude. EIRP is an equivalent directional power description, not power consumption. Battery cost and regulatory compliance require separate PA efficiency, antenna and region-specific analysis.

**Experiment:** In the lab power converter, increase conducted power by 3 dB. Compare watts, EIRP, and the range improvement in Step 2.6.

[Next: path loss](02_02_path_loss.md)

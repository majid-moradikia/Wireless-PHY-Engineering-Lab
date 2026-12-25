# 2.2 — Path loss and propagation

## Engineering question
How much of the radiated power reaches the receiver as frequency and distance change?

## Friis and free-space path loss
For far-field unobstructed propagation with matched polarization:

$$
P_r=P_tG_tG_r\left(\frac{c}{4\pi f_cd}\right)^2
$$

where powers and gains are linear, $c$ is propagation speed in vacuum (299792458 m/s), $f_c$ is frequency in Hz and $d$ is distance in m. Thus:

$$
PL_{\mathrm{FS}}=20\log_{10}\left(\frac{4\pi f_cd}{c}\right)
$$

Using GHz and km gives approximately $PL_{\mathrm{FS}}=92.45+20\log_{10}(f_{\mathrm{GHz}})+20\log_{10}(d_{\mathrm{km}})$.

## Log-distance model
For $d$ at least $d_0$, use a free-space reference plus an empirical exponent $n$:

$$
PL(d)=PL_{\mathrm{FS}}(d_0)+10n\log_{10}(d/d_0)
$$

At 2.4 GHz and 1 m, reference loss is 40.052 dB. At 100 m with $n=3$, loss is 100.052 dB, so received power is 22 + 1 − 100.052 = −77.052 dBm. At $n=2$ it is −57.052 dBm; at $n=4$ it is −97.052 dBm. Do not extrapolate the model below the reference distance.

![Path loss as frequency and distance change. All antenna gains and path exponents are held equal.](../results/path_loss.png)

## Python
```python
from projects.project02_rf_link_budget.rf_link import (
    fspl_db, path_loss_db, link_state
)
print(f"{fspl_db(2.4e9, 1):.3f}")             # 40.052
print(f"{path_loss_db(2.4e9, 100, 3):.3f}")  # 100.052
print(f"{link_state(100).pr_dbm:.3f}")        # -77.052
```

At equal antenna gains and exponent, 5 GHz instead of 2.4 GHz adds 6.38 dB reference loss; 6 GHz adds 7.96 dB. Real antenna gains, penetration, fading and interference vary by band; this comparison is deliberately controlled. The log-distance exponent is an assumption, not a measured site characterization.

**Experiment:** vary frequency and exponent in the path-loss chart; compare the receive power at a fixed distance and the slope against log distance.

[Next: thermal noise](02_03_thermal_noise.md)

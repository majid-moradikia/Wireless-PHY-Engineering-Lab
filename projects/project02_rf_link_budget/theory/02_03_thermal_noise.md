# 2.3 — Receiver thermal noise and noise figure

## Engineering question
Why can the same received signal have different performance at different receivers?

## Temperature, bandwidth and NF
At a matched thermal source of temperature $T_0=290$ K, the available noise density is:

$$
N_{\mathrm{thermal}}=k_BT_0
$$

where $k_B=1.380649\times10^{-23}$ J/K. In dBm/Hz the value is −173.975 (often rounded to −174). For the conventional noise factor $F$, defined as input SNR divided by output SNR under the reference source:

$$
F=10^{NF/10}
$$

$$
N_0=k_BT_0F
$$

$$
P_n=N_0B_n
$$

The noise measurement bandwidth $B_n$ is in Hz. Effective input-referred noise density $N_0$ is in W/Hz, dimensionally joules. For arbitrary source temperature the expression would be $k_B(T_s+(F-1)T_0)$; here the source is fixed at $T_0$.

For 5 dB NF and 20 MHz noise measurement bandwidth:

$$
P_{n,\mathrm{dBm}}=-173.975+5+10\log_{10}(20\times10^6)
$$

Noise power is −95.965 dBm. Doubling the measurement bandwidth raises integrated noise by 3.010 dB. Increasing NF by 3 dB likewise raises the noise floor by 3 dB.

## Cascaded noise factor (conceptual)
For linearly expressed stage noise factors and power gains, Friis' noise formula is:

$$
F_{\mathrm{total}}=F_1+\frac{F_2-1}{G_1}+\frac{F_3-1}{G_1G_2}
$$

A low-noise, high-gain first stage can reduce the influence of later stages. The input NF used here is a single effective value; we do not simulate a cascade. Do not add a feeder loss into both the net receiver power gain and the same receiver NF. Reference planes must match.

## Python
```python
from projects.project02_rf_link_budget.rf_link import (
    noise_density, noise_floor_dbm
)
print(f"{noise_density(5):.4e}")   # 1.2661e-20 W/Hz
print(f"{noise_floor_dbm(5,20e6):.3f}")  # -95.965
print(f"{noise_floor_dbm(5,40e6):.3f}")  # -92.955
```

**Engineering point:** The noise measurement bandwidth in this equivalent symbol-rate model is not the nominal signal bandwidth. Its effect on in-band RF SNR is distinct from the matched-filter symbol SNR. We assume the signal is fully captured; narrowing a physical receiver enough to truncate the waveform would invalidate the model.

[Next: RF and energy SNR](02_04_snr_energy.md)

# 2.8 — End-to-end RF link simulator

## Signal and control chain

**Signal:** random bits → normalized BPSK/QAM mapper → physical received energy determined by RF model → complex AWGN → ideal normalization → nearest constellation / slicer → recovered bits.

**Control:** EIRP, distance, NF, frequencies, gain and rates → receiver SNR → threshold plus reserve → highest eligible modulation at a fixed symbol rate. Known reference bits and symbols feed measurement only, never the detector.

## Physical signal to normalized symbol model
For uniformly mapped symbols $x_k$ with mean energy 1, received energy per symbol is $E_{s,r}=P_r/R_s$. At matched-filter output:

$$
r_k=\sqrt{E_{s,r}}x_k+w_k
$$

$$
w_k=\sqrt{N_0/2}(u_k+jv_k)
$$

with independent standard normal real components $u_k,v_k$. Effective $N_0=k_BT_0F$ has units J. Total complex variance is $N_0$, not $2N_0$; amplitude is scaled by the square root of received energy. This is an ideal symbol-domain model, not a sampled RF waveform.

With perfect channel gain and phase:

$$
y_k=r_k/\sqrt{E_{s,r}}=x_k+\widetilde{w}_k
$$

$$
\mathbb E[|\widetilde{w}_k|^2]=N_0/E_{s,r}
$$

The receiver returns nearest constellation labels. Calculate error bits and normalized reference EVM:

$$
\widehat P_b=N_{\mathrm{errors}}/N_{\mathrm{bits}}
$$

$$
\mathrm{EVM}_{\mathrm{RMS}}=\sqrt{\frac{\sum_k|y_k-x_k|^2}{\sum_k|x_k|^2}}
$$

Ideal AWGN EVM in fractional units is $1/\sqrt{E_s/N_0}$. Multiply by 100 for percent. Different modulations can have the same EVM and different BER because the decision region geometry differs.

## Source code walkthrough
```python
from projects.project02_rf_link_budget.rf_link import link_state
from projects.project02_rf_link_budget.end_to_end import (
    simulate, run_adaptive
)
link = link_state(100)
result = simulate(64, link, n_symbols=200_000, seed=2026)
print(result["errors"], round(result["ber"], 7))
# 2305 0.0019208
print(round(result["ber_theory"], 7))
# 0.0018868
best = run_adaptive(100)
print(best["mode"], best["rate_mbps"], best["errors"])
# QPSK 20.0 0
```

Inside `simulate`, `modulate` produces unit-average-energy complex symbols; `sqrt(er)*x` maps to physical received energy; the existing `add_awgn` generates physical noise using the link-derived Es/N0; divide by `sqrt(er)` before slicing. The physical density is checked separately from the simulated noise sample variance. See [implementation](../end_to_end.py) and [RF core](../rf_link.py).

## Forced modes at 100 m
200,000 symbols per mode, seed 2026. Using the same seed across distance cases deliberately pairs noise and symbols within each modulation; individual symbols are independent; the cases should not be treated as independent aggregate trials.

| Mode | Bits | Errors | Simulated BER | Theory | EVM simulation / theory (%) |
|---|---:|---:|---:|---:|---:|
| BPSK | 200,000 | 0 | 0 observed | 5.35e−70 | 8.018 / 8.014 |
| QPSK | 400,000 | 0 | 0 observed | 4.90e−36 | 8.014 / 8.014 |
| 16-QAM | 800,000 | 0 | 0 observed | 8.99e−9 | 7.998 / 8.014 |
| 64-QAM | 1,200,000 | 2,305 | 0.001921 | 0.001887 | 8.023 / 8.014 |

A zero observation is not zero true BER. With independent symbols, zero symbol errors in $N_s$ trials gives an exact one-sided 95% symbol error upper bound and, since BER is no larger than SER, a conservative BER bound:

$$
P_b\leq 1-0.05^{1/N_s}
$$

For 200,000 symbols this is 1.498e−5. The BER distance sweep uses downward triangles only for these bounds, circles for measured nonzero BER, and lines for theory. Approximate nonzero error intervals are based on the standard error of per-symbol fractions of bit errors, not independent bits. They are illustrative (especially at low event counts); no precision claim is made for rare BER beyond sample size.

![BER by distance: triangles mark zero-error upper bounds and may sit above analytical curves.](../results/ber_distance.png)

## Sensitivity round-trip validation
At each mode's zero-reserve sensitivity distance (different distances, same target 0.001), transmit 200,000 symbols.

| Mode | Sensitivity distance (m) | Errors | Measured BER |
|---|---:|---:|---:|
| BPSK | 319.488 | 206 | 0.001030 |
| QPSK | 253.578 | 397 | 0.0009925 |
| 16-QAM | 151.126 | 783 | 0.00097875 |
| 64-QAM | 95.310 | 1,196 | 0.00099667 |

The threshold calculation and physical simulation agree within sampling variability. Validate physical noise scaling, sample noise variance, EVM, threshold roundtrip and BER error on this boundary—not only when no errors are observed.

## Policy versus nominal performance
The policy admits $M$ when $\gamma_s(d)\geq\gamma_{s,\mathrm{req}}(M)+L_{\mathrm{reserve}}$. It selects the largest eligible modulation at fixed symbol rate. The reserve is a criterion, **not artificial attenuation added to the waveform**. At 100 m, 16-QAM meets the nominal modeled BER target but misses the 10 dB reserve; QPSK is selected. At 150 m no mode meets the reserve, so no bits are sent; BER and EVM are undefined, not zero.

![Available symbol SNR and rate policy at fixed symbol rate.](../results/adaptive_rate.png)

## Diagnose a real link
Compare calibrated RX power with the link budget; inspect noise floor and NF; compare EVM with AWGN-based prediction; investigate synchronization, distortion, channel estimation or interference if excess EVM persists; verify modulation margin. Field reliability and packet-level performance require additional random channels, coding, hardware and protocol models. The next project models channel variability explicitly.

[Back to project](../README.md)

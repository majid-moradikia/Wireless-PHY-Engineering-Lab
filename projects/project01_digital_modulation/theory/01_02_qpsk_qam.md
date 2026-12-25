# 1.2 — QPSK and QAM: constellation design

[Previous: BPSK](01_01_bpsk.md) · [Next: AWGN](01_03_awgn.md)

## Engineering question

How do additional constellation points increase raw rate, and why do they change error performance at a fixed average symbol energy?

For square $M$-QAM, $M\in\lbrace 4,16,64\rbrace$, define $L=\sqrt M$ levels per axis and $k=\log_2 M$ bits per symbol. QPSK is the normalized four-point case. Split each bit group into two $k/2$-bit labels, one for the real axis and one for the imaginary axis. With Gray assignment, consecutive amplitude levels differ in exactly one label bit.

A valid descending 16-QAM amplitude labeling is:

| Label | Axis amplitude |
|---|---:|
| 00 | +3 |
| 01 | +1 |
| 11 | −1 |
| 10 | −3 |

The implementation's lookup is indexed by binary label value, not physical amplitude order. In 16-QAM the array is therefore $[3,1,-3,-1]$.

## Normalization

The unnormalized odd-integer levels are $\lbrace -(L-1),-(L-3),\ldots,L-1\rbrace$. Their mean square is

$$
\frac{1}{L}\sum_i a_i^2=\frac{L^2-1}{3}.
$$

Two axes give mean unnormalized symbol energy $2(M-1)/3$. The balanced normalized mapper uses

$$
x=\sqrt{\frac{3E_s}{2(M-1)}}(I+jQ),
\qquad
\mathbb E[|x|^2]=E_s.
$$

At $E_s=1$, the QPSK amplitudes are $\pm 1/\sqrt2$, not $\pm1$. Square QAM's minimum distance is

$$
d_{\min}=\sqrt{\frac{6E_s}{M-1}}.
$$

| Modulation | $k$ | $d_{\min}$ at $E_s=1$ | Raw rate at 10 Msymbol/s | Nominal efficiency at $\alpha=0.25$ |
|---|---:|---:|---:|---:|
| BPSK | 1 | 2.000 | 10 Mbps | 0.8 bit/s/Hz |
| QPSK | 2 | 1.414 | 20 Mbps | 1.6 bit/s/Hz |
| 16-QAM | 4 | 0.632 | 40 Mbps | 3.2 bit/s/Hz |
| 64-QAM | 6 | 0.309 | 60 Mbps | 4.8 bit/s/Hz |

The nominal spectral efficiency assumes a raised-cosine occupied bandwidth $(1+\alpha)R_s$; pulse shaping and actual occupied spectrum are not simulated here. Gray coding reduces bit penalties from nearest-neighbor errors; it does not change Euclidean symbol detection regions.

![Normalized reference constellations](../results/constellations.png)

*All four modes use average symbol energy one. The reduced physical spacing reflects constellation density, not a reduction of average symbol energy.*

### Peak symbol power

For square QAM, the ratio of maximum constellation-point power to mean reference-symbol power is

$$
\frac{\max_{x\in\mathcal C}|x|^2}{E_s}
=\frac{3(\sqrt M-1)}{\sqrt M+1}.
$$

This ratio in dB is 0.00 for QPSK, 2.55 for 16-QAM and 3.68 for 64-QAM (BPSK is also constant symbol magnitude, 0.00 dB). It indicates greater peak amplitude requirements for larger constellations. It is **not** the actual waveform PAPR; filtering, pulse overlap, oversampling and OFDM superposition can change that quantity.

## Implementation

```python
import numpy as np
from shared_phy.modem import constellation, modulate
from shared_phy.receiver import detect_slicer

for M in (2, 4, 16, 64):
    symbols, labels = constellation(M)
    tx = modulate(labels.ravel(), M)
    _, recovered = detect_slicer(tx, M)
    assert np.allclose(tx, symbols)
    assert np.array_equal(recovered, labels.ravel())
    assert np.isclose(np.mean(np.abs(symbols)**2), 1.0)
```

## Validation

Enumerate every symbol and label rather than validating only a random sample. Check normalization over the full reference constellation, Gray adjacency along both physical axes and noise-free decoding. A finite random QAM block has fluctuating average energy; it should not be artificially renormalized before every noise realization when targeting nominal $E_s$.

**Implementation:** [modem.py](../../../shared_phy/modem.py) · [receiver.py](../../../shared_phy/receiver.py)

**Interview takeaway:** at equal $E_b/N_0$, coherent Gray QPSK has the same ideal BER as BPSK. At equal $E_s/N_0$, QPSK carries twice as many bits but has less energy per bit. State the comparison condition before claiming one modulation is more reliable.

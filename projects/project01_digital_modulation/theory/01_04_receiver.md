# 1.4 — Digital receiver: ML detection and soft decisions

[Previous: AWGN](01_03_awgn.md) · [Next: BER](01_05_ber.md)

## Engineering question

How do we recover the transmitted symbol and bit label, and how can a detector express confidence instead of only a hard decision?

For coherent AWGN with equal symbol priors,

$$
p(y\mid a)=\frac{1}{\pi N_0}\exp\left(-\frac{|y-a|^2}{N_0}\right).
$$

Maximizing the likelihood is equivalent to minimum Euclidean distance:

$$
\hat a=\arg\min_{a\in\mathcal C}|y-a|^2.
$$

The generic ML detector compares all $M$ reference points. For rectangular QAM the cost separates:

$$
|y-a|^2=(\operatorname{Re}y-I_a)^2+(\operatorname{Im}y-Q_a)^2.
$$

The same solution can be obtained with two nearest-level decisions, reducing comparison counts from $M$ to approximately $2\sqrt M$ in a straightforward implementation. A direct threshold slicer can reduce operations further.

## Soft decisions

Let $\mathcal C_{i,b}$ contain symbols whose $i$-th bit equals $b$. Using the zero-favoring LLR convention and uniform priors:

$$
L_i=\log\frac{P(b_i=0\mid y)}{P(b_i=1\mid y)}=
\log\sum_{a\in\mathcal C_{i,0}}e^{-|y-a|^2/N_0}
-\log\sum_{a\in\mathcal C_{i,1}}e^{-|y-a|^2/N_0}.
$$

The max-log approximation is

$$
L_i\approx\frac{
\min_{a\in\mathcal C_{i,1}}|y-a|^2-
\min_{a\in\mathcal C_{i,0}}|y-a|^2}{N_0}.
$$

These define the mathematical sign convention; reversing the convention is acceptable if the downstream decoder knows it. An exact bitwise MAP decision inferred from an LLR need not always equal the corresponding bit from a joint ML symbol decision.

With BPSK's $0\mapsto+\sqrt{E_s}$ mapping,

$$
L=\frac{4\sqrt{E_s}\operatorname{Re}(y)}{N_0}.
$$

The receiver's soft confidence grows when the observation moves away from the decision boundary and when the noise variance decreases.

## Implementation

```python
import numpy as np
from shared_phy.modem import constellation
from shared_phy.receiver import detect_ml, detect_slicer

ref, labels = constellation(16)
rng = np.random.default_rng(42)
rx = ref + 0.08*(rng.standard_normal(ref.size)
                 + 1j*rng.standard_normal(ref.size))

ml_symbols, ml_bits = detect_ml(rx, 16)
fast_symbols, fast_bits = detect_slicer(rx, 16)
assert np.array_equal(ml_bits, fast_bits)
assert np.array_equal(ml_symbols, fast_symbols)
```

For the received point $y=0.54-j0.20$ and $N_0=0.04$, the nearest normalized 16-QAM symbol is $(1-j)/\sqrt{10}$ (label 0111, squared distance 0.063583). The next candidate, label 0011, has distance 0.180531.

```python
from shared_phy.receiver import bit_llr

y = [0.54 - 0.20j]
print(bit_llr(y, 16, n0=0.04).round(4))
print(bit_llr(y, 16, n0=0.04, max_log=True).round(4))
```

Exact LLR: `[17.1286, -2.9237, -6.3246, -13.6772]`; max-log: `[17.0763, -2.9237, -6.3246, -13.6754]`. Both favor 0111; the second bit has the weakest evidence. See [recorded values](../results/results.json).

For uniform-prior AWGN, the reference ML and fast slicer should agree except for equally valid tie conventions at exact decision boundaries. No true carrier phase, channel gain or timing estimator is implemented here; their residual errors can change the decision geometry.

## Validation and complexity

Check all noise-free reference points, randomized received points, tie behavior, label order and both soft-likelihood magnitudes and signs. Use a numerically stable log-sum-exp for exact soft likelihoods to avoid underflow at high SNR.

**Implementation:** [receiver.py](../../../shared_phy/receiver.py) · [modem.py](../../../shared_phy/modem.py)

**Interview takeaway:** nearest-neighbor decisions are ML here because the channel is coherent, the noise is circular white Gaussian and symbols have uniform priors. Colored noise, unequal priors, channel uncertainty and ISI can change the optimal detector.

"""Gray-labeled BPSK and square QAM; expected symbol energy = 1."""
import numpy as np

# Entries indexed by the unsigned integer represented by each axis's bits.
LEVELS = {
    4: np.array([-1, 1]),
    16: np.array([-3, -1, 3, 1]),
    64: np.array([-7, -5, -1, -3, 7, 5, 1, 3]),
}
MODULATIONS = (2, 4, 16, 64)


def bits_per_symbol(M):
    if M not in MODULATIONS:
        raise ValueError("M must be 2, 4, 16 or 64")
    return int(np.log2(M))


def _bits(bits):
    a = np.asarray(bits)
    if a.ndim != 1 or a.size == 0 or not np.all((a == 0) | (a == 1)):
        raise ValueError("bits must be a nonempty one-dimensional binary array")
    return a.astype(np.int64)


def _labels(indices, p):
    weights = 2 ** np.arange(p - 1, -1, -1)
    return (indices[:, None] // weights) % 2


def normalization(M):
    bits_per_symbol(M)
    return 1.0 if M == 2 else np.sqrt(2 * (M - 1) / 3)


def modulate(bits, M):
    """Map a 1-D bit sequence to normalized complex symbols, MSB first."""
    k = bits_per_symbol(M)
    b = _bits(bits)
    if b.size % k:
        raise ValueError("bit count must be divisible by log2(M)")
    if M == 2:
        return (2 * b - 1).astype(complex)
    p = k // 2
    groups = b.reshape(-1, k)
    weights = 2 ** np.arange(p - 1, -1, -1)
    levels = LEVELS[M]
    I = levels[groups[:, :p] @ weights]
    Q = levels[groups[:, p:] @ weights]
    return (I + 1j * Q) / normalization(M)


def demodulate(received, M):
    """Hard minimum-distance detection under ideal synchronization/AWGN."""
    k = bits_per_symbol(M)
    r = np.asarray(received, dtype=complex)
    if r.ndim != 1 or r.size == 0 or not np.all(np.isfinite(r)):
        raise ValueError("received must be a finite nonempty 1-D vector")
    if M == 2:
        return (r.real >= 0).astype(np.int64)
    p = k // 2
    z = r * normalization(M)
    a = LEVELS[M]
    i = np.argmin((z.real[:, None] - a[None, :]) ** 2, axis=1)
    q = np.argmin((z.imag[:, None] - a[None, :]) ** 2, axis=1)
    return np.column_stack((_labels(i, p), _labels(q, p))).ravel()


def constellation(M):
    """Return all M reference symbols and their bit labels in binary-index order."""
    k = bits_per_symbol(M)
    labels = _labels(np.arange(M), k)
    return modulate(labels.ravel(), M), labels

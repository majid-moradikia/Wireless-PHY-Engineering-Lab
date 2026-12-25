"""Binary and reflected-Gray square QAM with normalized complex symbols."""
import numpy as np

MODULATIONS = (2, 4, 16, 64)


def bits_per_symbol(M):
    if isinstance(M, (bool, np.bool_)) or not isinstance(M, (int, np.integer)) or M not in MODULATIONS:
        raise ValueError("M must be 2, 4, 16 or 64")
    return int(np.log2(M))


def _energy(value):
    if not np.isscalar(value) or not np.isreal(value) or not np.isfinite(value) or value <= 0:
        raise ValueError("Energy must be positive and finite")
    return float(value)


def _binary(bits):
    b = np.asarray(bits)
    if b.ndim != 1 or b.size == 0 or not np.all(np.isin(b, [0, 1])):
        raise ValueError("Expected a nonempty 1-D binary vector")
    return b.astype(np.int64)


def _labels(indices, p):
    return (np.asarray(indices)[:, None] >> np.arange(p-1, -1, -1)) & 1


def normalization(M):
    bits_per_symbol(M)
    return 1.0 if M == 2 else np.sqrt(2 * (M - 1) / 3)


def bpsk_map(bits, eb=1.0):
    b = _binary(bits)
    return (np.sqrt(_energy(eb)) * (1.0 - 2.0 * b)).astype(np.complex128)


def gray_levels(M):
    """Axis amplitudes indexed by the unsigned MSB-first Gray bit label."""
    bits_per_symbol(M)
    if M not in (4, 16, 64):
        raise ValueError("Square QAM requires M = 4, 16 or 64")
    L = int(np.sqrt(M))
    positions = np.arange(L)
    gray = positions ^ (positions >> 1)
    lookup = np.empty(L, dtype=float)
    lookup[gray] = L - 1 - 2 * positions
    return lookup


def qam_map(bits, M, es=1.0):
    levels = gray_levels(M)
    b = _binary(bits)
    k = bits_per_symbol(M)
    if b.size % k:
        raise ValueError("Bit count must be divisible by log2(M)")
    p = k // 2
    groups = b.reshape(-1, k)
    weights = 2 ** np.arange(p - 1, -1, -1)
    I = levels[groups[:, :p] @ weights]
    Q = levels[groups[:, p:] @ weights]
    return np.sqrt(_energy(es)) * (I + 1j * Q) / normalization(M)


def modulate(bits, M, es=1.0):
    bits_per_symbol(M)
    return bpsk_map(bits, eb=es) if M == 2 else qam_map(bits, M, es)


def constellation(M, es=1.0):
    k = bits_per_symbol(M)
    labels = _labels(np.arange(M), k)
    return modulate(labels.ravel(), M, es), labels


reference_constellation = constellation


def bpsk_waveform(symbols, samples_per_bit=128, cycles_per_bit=3):
    """Real passband visualization with normalized Tb=1 and rectangular pulses."""
    s = np.asarray(symbols, dtype=complex)
    if s.ndim != 1 or s.size == 0 or not np.all(np.isfinite(s)):
        raise ValueError("Expected finite nonempty symbols")
    if not isinstance(samples_per_bit, (int, np.integer)) or samples_per_bit <= 0:
        raise ValueError("samples_per_bit must be a positive integer")
    if not np.isfinite(cycles_per_bit) or not 0 < cycles_per_bit < samples_per_bit / 2:
        raise ValueError("Carrier must be positive and below Nyquist frequency")
    t = np.arange(s.size * samples_per_bit) / samples_per_bit
    u = np.repeat(s, samples_per_bit)
    return t, np.sqrt(2) * np.real(u * np.exp(1j*2*np.pi*cycles_per_bit*t))

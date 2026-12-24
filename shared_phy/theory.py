"""Analytical AWGN BER: exact BPSK/QPSK and transition-based square QAM."""
import numpy as np
from scipy.special import erfc, ndtr
from scipy.optimize import brentq
from .modem import LEVELS, MODULATIONS, bits_per_symbol, normalization


def Q(x):
    return 0.5 * erfc(np.asarray(x) / np.sqrt(2))


def ber_approx(M, EsN0_db):
    """Nearest-neighbor Gray-QAM approximation; exact for BPSK/QPSK."""
    k = bits_per_symbol(M)
    gamma = 10 ** (np.asarray(EsN0_db) / 10)
    if M == 2:
        return Q(np.sqrt(2 * gamma))
    if M == 4:
        return Q(np.sqrt(gamma))
    return (4 / k) * (1 - 1 / np.sqrt(M)) * Q(np.sqrt(3 * gamma / (M - 1)))


def ber_reference(M, EsN0_db):
    """Exact average hard-decision BER for equally likely symbols.

    For square QAM integrate the 1-D Gaussian density over every decision
    interval. Weight transition probabilities by Hamming distance.
    Symmetric independent I/Q give the same per-bit BER on either axis.
    """
    k = bits_per_symbol(M)
    if M in (2, 4):
        return float(ber_approx(M, EsN0_db))
    p = k // 2
    order = np.argsort(LEVELS[M])
    a = LEVELS[M][order] / normalization(M)
    boundaries = np.r_[-np.inf, (a[:-1] + a[1:]) / 2, np.inf]
    sigma = np.sqrt(10 ** (-float(EsN0_db) / 10) / 2)
    total = 0.0
    for i, s in enumerate(a):
        for j in range(len(a)):
            if i == j:
                continue
            lo = (boundaries[j] - s) / sigma
            hi = (boundaries[j + 1] - s) / sigma
            # Complementary CDF avoids cancellation in the positive tail.
            prob = ndtr(-lo) - ndtr(-hi) if lo >= 0 else ndtr(hi) - ndtr(lo)
            h = int(int(order[i]) ^ int(order[j])).bit_count()
            total += prob * h
    return float(total / (len(a) * p))


def required_esn0(M, target_ber, exact=False):
    """Threshold in dB for a practical uncoded BER target (0, 0.1]."""
    bits_per_symbol(M)
    if not 0 < target_ber <= 0.1:
        raise ValueError("target BER must lie in (0, 0.1]")
    f = ber_reference if exact else ber_approx
    return float(brentq(lambda x: f(M, x) - target_ber, -20, 80))


def select_modulation(EsN0_db, target_ber=1e-3, exact=False):
    """Highest bits/symbol satisfying predicted BER; None if no choice."""
    if not 0 < target_ber <= 0.1:
        raise ValueError("target BER must lie in (0, 0.1]")
    f = ber_reference if exact else ber_approx
    return max((M for M in MODULATIONS if f(M, EsN0_db) <= target_ber), default=None)

"""Symbol-level complex AWGN; no waveform sampling or multipath."""
import numpy as np
from .modem import bits_per_symbol


def ebn0_to_esn0(EbN0_db, M):
    """Only valid for uncoded data symbols (no framing or coding overhead)."""
    return np.asarray(EbN0_db) + 10 * np.log10(bits_per_symbol(M))


def add_awgn(symbols, EsN0_db, rng=None, Es=1.0):
    """Return y=s+n where E|n|²=Es/10^(EsN0_db/10).

    Es is the reference ensemble-average symbol energy, not per-packet
    renormalization. Both I and Q components have variance N0/2.
    """
    s = np.asarray(symbols, dtype=complex)
    if s.ndim != 1 or s.size == 0 or not np.all(np.isfinite(s)):
        raise ValueError("symbols must be a finite nonempty 1-D vector")
    if not np.isfinite(Es) or Es <= 0 or not np.isfinite(EsN0_db):
        raise ValueError("Es must be positive and SNR finite")
    rng = np.random.default_rng() if rng is None else rng
    sigma = np.sqrt(Es * 10 ** (-float(EsN0_db) / 10) / 2)
    return s + sigma * (rng.standard_normal(s.shape) + 1j * rng.standard_normal(s.shape))

"""Bit errors and reference-normalized RMS error vector magnitude."""
import numpy as np


def _aligned(tx, rx):
    a, b = np.asarray(tx), np.asarray(rx)
    if a.shape != b.shape or a.ndim != 1 or a.size == 0:
        raise ValueError("nonempty aligned one-dimensional arrays are required")
    if not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError("arrays must contain finite values")
    return a, b


def ber(tx_bits, rx_bits):
    a, b = _aligned(tx_bits, rx_bits)
    if not np.all((a == 0) | (a == 1)) or not np.all((b == 0) | (b == 1)):
        raise ValueError("BER expects bit arrays")
    errors = int(np.count_nonzero(a != b))
    return {"errors": errors, "n_bits": a.size, "ber": errors / a.size}


def evm(tx, rx):
    s, y = _aligned(tx, rx)
    ref = float(np.mean(np.abs(s) ** 2))
    if ref <= 0:
        raise ValueError("reference energy must be positive")
    error = float(np.mean(np.abs(y - s) ** 2))
    rms = np.sqrt(error / ref)
    return {"evm_linear": float(rms), "evm_percent": float(100 * rms),
            "evm_db": float(20 * np.log10(rms)) if rms > 0 else -np.inf,
            "reference_energy": ref, "error_energy": error}

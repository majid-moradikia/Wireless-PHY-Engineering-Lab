"""Symbol-domain complex AWGN. N0 denotes total complex noise variance."""
import numpy as np


def noise_variance(snr_db, *, k, es=1.0, reference="ebn0"):
    if not np.isfinite(snr_db) or not np.isfinite(es) or es <= 0:
        raise ValueError("Invalid SNR or symbol energy")
    if not isinstance(k, (int, np.integer)) or k < 1:
        raise ValueError("k must be a positive integer")
    if reference not in ("ebn0", "esn0"):
        raise ValueError("reference must be ebn0 or esn0")
    with np.errstate(over="ignore", under="ignore", divide="ignore"):
        gamma = np.power(10., snr_db / 10)
        gamma_s = k * gamma if reference == "ebn0" else gamma
        n0 = es / gamma_s
    if not np.isfinite(n0) or n0 <= 0:
        raise ValueError("Noise variance outside representable positive range")
    return float(n0)


def add_awgn(tx, snr_db, *, k, es=1.0, reference="ebn0", rng):
    tx = np.asarray(tx, dtype=complex)
    if tx.ndim != 1 or tx.size == 0 or not np.all(np.isfinite(tx)):
        raise ValueError("tx must be a finite nonempty 1-D vector")
    n0 = noise_variance(snr_db, k=k, es=es, reference=reference)
    sigma = np.sqrt(n0 / 2)
    noise = sigma * (rng.standard_normal(tx.size) + 1j*rng.standard_normal(tx.size))
    return tx + noise, noise, n0

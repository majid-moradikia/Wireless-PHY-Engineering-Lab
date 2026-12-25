"""Reference ML, separable QAM slicer, and exact/max-log bit LLRs."""
import numpy as np
from scipy.special import logsumexp
from .modem import constellation, gray_levels, normalization


def _received(rx):
    r = np.asarray(rx, dtype=complex)
    if r.ndim != 1 or r.size == 0 or not np.all(np.isfinite(r)):
        raise ValueError("rx must be a finite nonempty 1-D vector")
    return r


def _block_size(block):
    if not isinstance(block, (int, np.integer)) or block <= 0:
        raise ValueError("block must be a positive integer")
    return block


def detect_ml(rx, M, es=1.0, block=4096):
    r = _received(rx)
    s, labels = constellation(M, es)
    block = _block_size(block)
    indices = np.empty(r.size, dtype=np.int64)
    for start in range(0, r.size, block):
        end = min(start + block, r.size)
        d2 = np.abs(r[start:end, None] - s[None, :])**2
        indices[start:end] = np.argmin(d2, axis=1)
    return s[indices], labels[indices].ravel()


def detect_slicer(rx, M, es=1.0):
    r = _received(rx)
    s, labels = constellation(M, es)
    if M == 2:
        idx = (r.real < 0).astype(np.int64)
    else:
        L = int(np.sqrt(M))
        levels = gray_levels(M) * np.sqrt(es) / normalization(M)
        ii = np.argmin((r.real[:, None] - levels[None, :])**2, axis=1)
        qi = np.argmin((r.imag[:, None] - levels[None, :])**2, axis=1)
        idx = ii * L + qi
    return s[idx], labels[idx].ravel()


def bit_llr(rx, M, n0, es=1.0, max_log=False, block=4096):
    """LLR log P(bit=0|y)/P(bit=1|y), equiprobable symbols."""
    r = _received(rx)
    s, labels = constellation(M, es)
    if not np.isfinite(n0) or n0 <= 0:
        raise ValueError("n0 must be positive and finite")
    block = _block_size(block)
    out = np.empty((r.size, labels.shape[1]))
    for start in range(0, r.size, block):
        end = min(start + block, r.size)
        score = -np.abs(r[start:end, None] - s[None, :])**2/n0
        for b in range(labels.shape[1]):
            z, o = score[:, labels[:, b] == 0], score[:, labels[:, b] == 1]
            if max_log:
                out[start:end, b] = z.max(axis=1) - o.max(axis=1)
            else:
                out[start:end, b] = logsumexp(z, axis=1) - logsumexp(o, axis=1)
    return out.ravel()

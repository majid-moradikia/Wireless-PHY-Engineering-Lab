"""Reference-based signal/bit metrics; statistical units are explicit."""
import numpy as np
from scipy.stats import beta
from .modem import bits_per_symbol


def calculate_ber(tx_bits, rx_bits):
    x, y = np.asarray(tx_bits), np.asarray(rx_bits)
    if x.shape != y.shape or x.size == 0:
        raise ValueError("Bit arrays must be nonempty and equal in shape")
    if not np.all(np.isin(x,[0,1])) or not np.all(np.isin(y,[0,1])):
        raise ValueError("Expected binary arrays")
    return float(np.mean(x != y))


def _pair(tx, rx):
    x,y=np.asarray(tx,complex),np.asarray(rx,complex)
    if x.shape!=y.shape or x.ndim!=1 or x.size==0 or not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("Reference and received symbols must be finite nonempty equal 1-D vectors")
    den=np.vdot(x,x).real
    if den<=0: raise ValueError("Reference energy must be positive")
    return x,y,den


def evm_rms(tx, rx):
    x,y,den=_pair(tx,rx)
    e=y-x
    return float(np.sqrt(np.vdot(e,e).real/den))


def evm_to_snr(evm):
    if not np.isfinite(evm) or evm<0: raise ValueError("EVM must be finite and nonnegative")
    return np.inf if evm == 0 else float(-20*np.log10(evm))


def estimate_complex_gain(tx, rx):
    x,y,den=_pair(tx,rx)
    return np.vdot(x,y)/den


def ber_standard_error(h, M):
    """One independent sampling unit per symbol; within-symbol errors may correlate."""
    h=np.asarray(h)
    k=bits_per_symbol(M)
    if h.ndim!=1 or h.size<2 or not np.all(np.isfinite(h)) or not np.all((h>=0)&(h<=k)&(h==np.floor(h))):
        raise ValueError("Expected at least two integer per-symbol error counts")
    return float(np.std(h/k,ddof=1)/np.sqrt(h.size))


def zero_error_upper(n, alpha=.05):
    """Exact one-sided upper bound for zero events in n independent trials."""
    if not isinstance(n,(int,np.integer)) or n<1 or not 0<alpha<1:
        raise ValueError("Invalid trial count or significance")
    return float(-np.expm1(np.log(alpha)/n))


def bit_error_interval_exact(errors, n, alpha=.05):
    """Two-sided Clopper–Pearson interval for independent Bernoulli bit errors.

    Zero counts use the separately reported one-sided bound in the BER sweep.
    Both boundary cases are supported here for general binomial use.
    """
    if (not isinstance(n, (int, np.integer)) or n < 1
            or not isinstance(errors, (int, np.integer)) or not 0 <= errors <= n
            or not 0 < alpha < 1):
        raise ValueError("Invalid count, trial count or significance")
    low = beta.ppf(alpha / 2, errors, n - errors + 1) if errors else 0.
    high = beta.ppf(1 - alpha / 2, errors + 1, n - errors) if errors < n else 1.
    return float(low), float(high)

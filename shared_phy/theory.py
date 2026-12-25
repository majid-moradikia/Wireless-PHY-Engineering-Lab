"""Analytical uncoded coherent AWGN BER and SER references."""
import numpy as np
from scipy.special import ndtr
from .modem import bits_per_symbol, gray_levels, normalization


def Q(x):
    return ndtr(-np.asarray(x))


def ber_bpsk(ebn0_db):
    return Q(np.sqrt(2 * 10.0**(np.asarray(ebn0_db)/10)))


def ber_qam_approx(M, ebn0_db):
    k = bits_per_symbol(M)
    if M == 2:
        return ber_bpsk(ebn0_db)
    g = 10.0**(np.asarray(ebn0_db)/10)
    return 4/k*(1-1/np.sqrt(M))*Q(np.sqrt(3*k*g/(M-1)))


def _qam_exact_scalar(M, ebn0_db):
    k = bits_per_symbol(M)
    if M in (2, 4):
        return float(ber_bpsk(ebn0_db))
    p = k // 2
    L = int(np.sqrt(M))
    levels = gray_levels(M) / normalization(M)
    order = np.argsort(levels)
    a = levels[order]
    labels = (order[:, None] >> np.arange(p-1,-1,-1)) & 1
    edges = np.r_[-np.inf, (a[:-1]+a[1:])/2, np.inf]
    sigma = np.sqrt(1/(2*k*10.0**(ebn0_db/10)))
    lower = (edges[:-1][None,:]-a[:,None])/sigma
    upper = (edges[1:][None,:]-a[:,None])/sigma
    P = np.where(lower>=0, ndtr(-lower)-ndtr(-upper), ndtr(upper)-ndtr(lower))
    H = np.count_nonzero(labels[:,None,:]!=labels[None,:,:],axis=2)
    return float(np.sum(H*P)/(L*p))


def ber_qam_exact(M, ebn0_db):
    """Exact BER from one-axis Gray transition matrix, including long jumps."""
    bits_per_symbol(M)
    x = np.asarray(ebn0_db)
    if not np.all(np.isfinite(x)):
        raise ValueError("SNR must be finite")
    if x.ndim == 0:
        return _qam_exact_scalar(M, float(x))
    return np.array([_qam_exact_scalar(M,float(t)) for t in x.ravel()]).reshape(x.shape)


def theoretical_ber_ebn0(M, ebn0_db):
    return ber_qam_exact(M, ebn0_db)


def theoretical_ber_esn0(M, esn0_db):
    return theoretical_ber_ebn0(M, np.asarray(esn0_db)-10*np.log10(bits_per_symbol(M)))


def symbol_error_rate(M, esn0_db):
    bits_per_symbol(M)
    g = 10.0**(np.asarray(esn0_db)/10)
    if M == 2:
        return Q(np.sqrt(2*g))
    p_axis = 2*(1-1/np.sqrt(M))*Q(np.sqrt(3*g/(M-1)))
    return p_axis*(2-p_axis)

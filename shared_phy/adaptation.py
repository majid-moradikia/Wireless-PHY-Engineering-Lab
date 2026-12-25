"""Threshold adaptation, explicit outage (M=0), hysteresis and margins."""
import numpy as np
from scipy.optimize import brentq
from .modem import MODULATIONS
from .theory import theoretical_ber_esn0


def calculate_thresholds(target_ber):
    if not np.isfinite(target_ber) or not 0<target_ber<.5:
        raise ValueError("target_ber must be between zero and 0.5")
    out={}
    for M in MODULATIONS:
        f=lambda snr: theoretical_ber_esn0(M,snr)-target_ber
        if f(-20)*f(50)>0:
            raise ValueError("Target outside supported SNR bracket [-20,50] dB")
        out[M]=brentq(f,-20,50)
    return out


def _eligible(snr, thresholds, margin):
    if not np.isfinite(snr) or not np.isfinite(margin) or margin<0:
        raise ValueError("SNR must be finite; margin nonnegative")
    if not thresholds or any(m not in MODULATIONS or not np.isfinite(t) for m,t in thresholds.items()):
        raise ValueError("Invalid threshold table")
    return [M for M,t in thresholds.items() if snr>=t+margin]


def select_modulation(estimated_snr_db, thresholds, margin_db=0):
    return max([0]+_eligible(estimated_snr_db,thresholds,margin_db))


def select_robust_modulation(estimated_snr, thresholds, previous=0, margin=1., hysteresis=1.):
    if previous not in (0,*MODULATIONS) or not np.isfinite(hysteresis) or hysteresis<0:
        raise ValueError("Invalid previous mode or hysteresis")
    f=_eligible(estimated_snr,thresholds,margin)
    if not f: return 0
    if previous not in f: return max(f)
    u=[m for m in f if m>previous and estimated_snr>=thresholds[m]+margin+hysteresis]
    return max([previous]+u)


def evaluate_policy(modes, actual_snr, symbol_rate, target_ber=1e-3):
    modes=np.asarray(modes)
    snr=np.asarray(actual_snr)
    if modes.ndim!=1 or modes.shape!=snr.shape or not modes.size or not np.all(np.isfinite(snr)) or not np.all(np.isin(modes,[0,*MODULATIONS])) or symbol_rate<=0 or not np.isfinite(symbol_rate):
        raise ValueError("Invalid mode/SNR trace or symbol rate")
    k=np.array([np.log2(m) if m else 0 for m in modes])
    p=np.array([theoretical_ber_esn0(m,s) if m else 0 for m,s in zip(modes,snr)])
    return {"rate_mbps":float(symbol_rate/1e6*np.mean(k)),
            "active_intervals":int(np.count_nonzero(k)),
            "violations":int(np.count_nonzero((k>0)&(p>target_ber+1e-12))),
            "aggregate_ber":float(np.sum(k*p)/np.sum(k)) if np.sum(k)>0 else None,
            "switches":int(np.count_nonzero(modes[1:]!=modes[:-1]))}

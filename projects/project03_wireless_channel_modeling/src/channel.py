"""Discrete CIR/CFR and normalized power-delay profiles."""
import numpy as np
from scipy.optimize import brentq

DELAYS_NS=np.array([0.,100.,300.])
REL_POWERS=np.array([1.,.5,.25])
POWERS=REL_POWERS/REL_POWERS.sum()

def cfr(f_hz, delays_s, taps):
    f=np.asarray(f_hz); t=np.asarray(delays_s); h=np.asarray(taps)
    return np.exp(-2j*np.pi*f[...,None]*t)@h

def pdp_stats(delays_s,powers):
    t=np.asarray(delays_s); p=np.asarray(powers,dtype=float)
    if t.shape!=p.shape or np.any(p<0) or p.sum()<=0: raise ValueError("Invalid PDP")
    p=p/p.sum(); mean=p@t
    return float(mean),float(np.sqrt(p@((t-mean)**2))),float(t[p>0].max()-t[p>0].min())

def freq_corr(f_sep_hz,delays_s=DELAYS_NS*1e-9,powers=POWERS):
    p=np.asarray(powers,dtype=float)
    return cfr(f_sep_hz,delays_s,p/p.sum())

def coherence_bw(threshold, delays_s=DELAYS_NS*1e-9,powers=POWERS):
    """First magnitude crossing on a fine search grid; None if absent in search range."""
    if not 0<threshold<1: raise ValueError("threshold must be in (0,1)")
    delays=np.asarray(delays_s)
    spread=np.ptp(delays)
    if spread==0:return None
    grid=np.linspace(0,20/spread,20001)
    y=np.abs(freq_corr(grid,delays,powers))-threshold
    ix=np.flatnonzero(y<0)
    if not ix.size:return None
    j=ix[0]
    return float(brentq(lambda f:abs(freq_corr(f,delays,powers))-threshold,grid[j-1],grid[j]))

def convolution_matrix(n_symbols,delays,taps):
    delays=np.asarray(delays)
    if n_symbols<1 or len(delays)==0 or np.any(delays<0) or np.any(delays!=np.floor(delays)):raise ValueError("nonnegative integer symbol delays required")
    delays=delays.astype(int)
    if len(delays)!=len(taps):raise ValueError("one coefficient per path")
    H=np.zeros((n_symbols+max(delays),n_symbols),complex)
    for delay,tap in zip(delays,taps):
        H[np.arange(n_symbols)+delay,np.arange(n_symbols)]+=tap
    return H

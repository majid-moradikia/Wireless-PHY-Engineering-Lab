"""Normalized marginal and time-correlated fading models."""
import numpy as np
from scipy.special import j0
from scipy.stats import ncx2,gamma

def generate_fading(model,n,rng,K_db=6.0,m=2.0):
    g=(rng.standard_normal(n)+1j*rng.standard_normal(n))/np.sqrt(2)
    if model=="none":return np.ones(n,complex)
    if model=="rayleigh":return g
    if model=="rician":
        K=0 if K_db==-np.inf else 10**(K_db/10)
        return np.sqrt(K/(1+K))+g/np.sqrt(1+K)
    if model=="nakagami":
        if m<.5: raise ValueError("Nakagami shape must be >=.5")
        return np.sqrt(rng.gamma(m,1/m,n))*np.exp(1j*rng.uniform(0,2*np.pi,n))
    raise ValueError("unknown fading model")

def gain_cdf(g,model,K_db=6.,m=2.):
    g=np.maximum(np.asarray(g,dtype=float),0)
    if model=="none":return (g>1).astype(float) # strict outage; mass at 1
    if model=="rayleigh":return -np.expm1(-g)
    if model=="rician":
        K=0 if K_db==-np.inf else 10**(K_db/10)
        return ncx2.cdf(2*(1+K)*g,2,2*K)
    if model=="nakagami":return gamma.cdf(g,m,scale=1/m)
    raise ValueError("unknown fading model")

def doppler_max(fc,velocity,c=3e8):
    if velocity<0 or fc<=0:raise ValueError("nonnegative velocity and positive carrier required")
    return velocity*fc/c

def time_corr(t_s,fc=2.4e9,velocity=15):
    return j0(2*np.pi*doppler_max(fc,velocity)*np.asarray(t_s))

def temporal_fading(t_s,fc=2.4e9,velocity=15,n_paths=64,n_realizations=1,seed=2026):
    rng=np.random.default_rng(seed)
    angles=2*np.pi*(np.arange(n_paths)+.5)/n_paths
    a=(rng.standard_normal((n_realizations,n_paths))+1j*rng.standard_normal((n_realizations,n_paths)))/np.sqrt(2*n_paths)
    basis=np.exp(2j*np.pi*doppler_max(fc,velocity)*np.cos(angles)[:,None]*np.asarray(t_s))
    return a@basis

def pair_channel(h0,g,rho):
    if abs(rho)>1:raise ValueError("correlation magnitude must <=1")
    return rho*h0+np.sqrt(max(0,1-rho*rho))*g

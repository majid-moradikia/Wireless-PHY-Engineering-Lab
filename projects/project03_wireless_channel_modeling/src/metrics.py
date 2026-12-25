"""Analytic references. SNR arguments use linear Eb/N0 unless noted."""
import numpy as np
from scipy.special import erfc,gammainc,roots_hermitenorm,ndtr
from scipy.integrate import quad
from math import comb
from .fading import gain_cdf

def ber_awgn(g):return .5*erfc(np.sqrt(g))
def ber_rayleigh(g):return .5/(1+g)/(1+np.sqrt(g/(1+g))) # stable equivalent
def ber_mrc(g,L=2):
    return quad(lambda t:(np.sin(t)**2/(np.sin(t)**2+g/L))**L,0,np.pi/2,epsabs=1e-13)[0]/np.pi
def ber_sc(g,L=2):
    return sum((-1)**(k+1)*comb(L,k)*ber_rayleigh(g/(L*k)) for k in range(1,L+1))
def outage_mrc(r,L):return gammainc(L,L*np.asarray(r))
def outage_sc(r,L):return (-np.expm1(-L*np.asarray(r)))**L
def shadow_outage(margin,sigma):
    return float(ndtr(-margin/sigma)) if sigma>0 else float(margin<0)
def shadow_average(func,sigma):
    z,w=roots_hermitenorm(80)
    return np.dot(w/np.sqrt(2*np.pi),func(10**(sigma*z/10)))
def combined_outage(margin,sigma,model="rayleigh",L=1,K_db=6,m=2):
    if model=="none":return shadow_outage(margin,sigma)
    r=10**(-margin/10)
    if L!=1 and model!="rayleigh":raise ValueError("only Rayleigh MRC here")
    return float(shadow_average(lambda s:outage_mrc(r/s,L) if model=="rayleigh" else gain_cdf(r/s,model,K_db,m),sigma))
def combined_ber(g,sigma,model="rayleigh",L=1,K_db=6,m=2):
    if model=="none": return float(shadow_average(lambda s:ber_awgn(g*s),sigma))
    K=0 if K_db==-np.inf else 10**(K_db/10)
    if L!=1 and model!="rayleigh":raise ValueError("only Rayleigh MRC here")
    def f(t):
        def mgf(s):
            v=g*s/np.sin(t)**2
            if model=="rayleigh":return (1+v/L)**(-L)
            if model=="rician":return (1+K)/(1+K+v)*np.exp(-K*v/(1+K+v))
            if model=="nakagami":return (1+v/m)**(-m)
            raise ValueError("unknown model")
        return shadow_average(mgf,sigma)
    return quad(f,0,np.pi/2,epsabs=1e-12)[0]/np.pi
def aging_ber(es_linear,rho):
    return .5*(1-rho*np.sqrt(es_linear/(2+(2-rho**2)*es_linear)))
def evm_rms(x,z):return np.sqrt(np.sum(np.abs(z-x)**2)/np.sum(np.abs(x)**2))
def zero_error_upper(n,alpha=.05):return -np.expm1(np.log(alpha)/n)
def fade_duration(r,fd):
    if fd<=0:return np.inf
    return -np.expm1(-r)/(np.sqrt(2*np.pi)*fd*np.sqrt(r)*np.exp(-r))

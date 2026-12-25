"""Unit-energy Gray QPSK; coherent hard decisions only."""
import numpy as np

def modulate(bits):
    b=np.asarray(bits)
    if b.ndim==0 or b.shape[-1]!=2 or not np.all((b==0)|(b==1)):
        raise ValueError("QPSK requires pairs of binary bits")
    b=b.astype(np.int8)
    return ((2*b[...,0]-1)+1j*(2*b[...,1]-1))/np.sqrt(2)

def demodulate(z):
    return np.stack((np.real(z)>0,np.imag(z)>0),axis=-1).astype(np.int8)

def awgn(shape, variance, rng):
    if variance<0: raise ValueError("variance must be nonnegative")
    return np.sqrt(variance/2)*(rng.standard_normal(shape)+1j*rng.standard_normal(shape))

def coherent_qpsk(y,h):
    return demodulate(y*np.conj(h))

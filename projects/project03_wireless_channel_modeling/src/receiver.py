"""Ideal CSI combining and finite-block MMSE equalization."""
import numpy as np

def combine(y,h,method="mrc"):
    y=np.asarray(y);h=np.asarray(h)
    if y.shape!=h.shape:raise ValueError("same shape expected")
    if method=="mrc":return np.sum(np.conj(h)*y,axis=-1)
    if method=="egc":
        return np.sum(np.exp(-1j*np.angle(h))*y,axis=-1)
    if method=="sc":
        idx=np.argmax(np.abs(h)**2,axis=-1,keepdims=True)
        return np.take_along_axis(np.conj(h)*y,idx,axis=-1).squeeze(-1)
    raise ValueError("unknown combining method")

def mmse_weights(H,noise_var):
    return np.linalg.solve(H.conj().T@H+noise_var*np.eye(H.shape[1]),H.conj().T)

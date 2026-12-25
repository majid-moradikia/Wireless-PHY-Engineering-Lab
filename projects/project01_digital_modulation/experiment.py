"""Reproducible symbol-domain experiments; no hardware measurement claims."""
import numpy as np
from shared_phy.modem import bits_per_symbol, constellation, modulate
from shared_phy.channel import add_awgn
from shared_phy.receiver import detect_slicer
from shared_phy.theory import theoretical_ber_esn0
from shared_phy.metrics import calculate_ber, evm_rms, ber_standard_error, zero_error_upper, bit_error_interval_exact
from shared_phy.adaptation import calculate_thresholds, select_modulation
from shared_phy.link_budget import calculate_link_snr


def _count(n_bits, k):
    if not isinstance(n_bits,(int,np.integer)) or n_bits<2*k or n_bits%k:
        raise ValueError("n_bits must give at least two whole symbols")


def _observations(tx, rx, truth, M):
    k=bits_per_symbol(M)
    _, recovered=detect_slicer(rx,M)
    h=np.count_nonzero(truth.reshape(-1,k)!=recovered.reshape(-1,k),axis=1)
    errors=int(h.sum())
    symbol_errors=int(np.count_nonzero(h))
    ber=errors/truth.size
    # No zero-width interval after zero observed errors.
    se=ber_standard_error(h,M) if symbol_errors else None
    upper=zero_error_upper(truth.size if M in (2,4) else h.size) if errors==0 else None
    ci=[max(0.,ber-1.96*se),min(1.,ber+1.96*se)] if se is not None and min(symbol_errors,h.size-symbol_errors)>=50 else None
    return {"ber":float(ber),"bit_errors":errors,"symbol_errors":symbol_errors,
            "evm":evm_rms(tx,rx),"n_bits":int(truth.size),"n_symbols":int(h.size),
            "ber_se":se,"ber_upper_zero":upper,"ber_ci95_approx":ci},h


def _simulate_batch(M, ebn0_db, n_bits, rng):
    k=bits_per_symbol(M)
    _count(n_bits,k)
    ref,labels=constellation(M)
    idx=rng.integers(0,M,n_bits//k)
    tx=ref[idx]; truth=labels[idx].ravel()
    rx,noise,n0=add_awgn(tx,ebn0_db,k=k,reference="ebn0",rng=rng)
    obs,h=_observations(tx,rx,truth,M)
    esn0=float(ebn0_db+10*np.log10(k))
    obs.update(M=M,ebn0_db=float(ebn0_db),esn0_db=esn0,
               ber_theory=theoretical_ber_esn0(M,esn0),evm_theory=float(np.sqrt(n0)),
               measured_noise_esn0_db=float(10*np.log10(np.mean(abs(tx)**2)/np.mean(abs(noise)**2))))
    signal_energy=float(np.vdot(tx,tx).real)
    error=rx-tx
    error_energy=float(np.vdot(error,error).real)
    noise_energy=float(np.vdot(noise,noise).real)
    return obs,h,(signal_energy,error_energy,noise_energy)


def simulate_point(M, ebn0_db, n_bits, rng):
    obs,h,_=_simulate_batch(M,ebn0_db,n_bits,rng)
    return obs,h


def sweep_confidence(row):
    """Pointwise 95% BER inference for the iid, coherent AWGN sweep only."""
    errors=row["bit_errors"]; n=row["n_bits"]; m=row["M"]
    n_s=row["n_symbols"]; e_s=row["symbol_errors"]
    low=high=upper=None
    upper_basis=None
    if not errors:
        upper_basis="bits" if m in (2,4) else "symbols"
        upper=zero_error_upper(n if upper_basis=="bits" else n_s)
        method="zero_error_upper_bound"
    elif m in (2,4):
        low,high=bit_error_interval_exact(errors,n)
        method="clopper_pearson_bits"
    elif min(e_s,n_s-e_s)>=50 and row["ber_se"] is not None:
        p=row["ber"]; se=row["ber_se"]
        low,high=max(0.,p-1.96*se),min(1.,p+1.96*se)
        method="symbol_normal_approx"
    else:
        method="insufficient_symbol_errors"
    return {"ber_ci95_low":low,"ber_ci95_high":high,"ber_ci95_method":method,
            "ber_upper_zero":upper,"ber_upper_zero_basis":upper_basis,
            "ber_ci95_approx":[low,high] if method=="symbol_normal_approx" else None}


def simulate_sweep_point(M, ebn0_db, batch_bits, initial_rng, extra_seeds=()):
    """Aggregate fixed independent equal-sized batches, retaining the initial stream.

    Aggregate sufficient statistics instead of storing the complete Monte Carlo
    realization. Stopping is fixed by the supplied seed list, never observed errors.
    """
    row,h,energy=_simulate_batch(M,ebn0_db,batch_bits,initial_rng)
    extra_seeds=tuple(extra_seeds)
    if extra_seeds:
        k=bits_per_symbol(M)
        total_bits=row["n_bits"]
        total_symbols=row["n_symbols"]
        errors=row["bit_errors"]
        symbol_errors=row["symbol_errors"]
        sum_h_sq=int(np.dot(h,h))
        total_energy=np.array(energy,dtype=float)
        del h
        for seed in extra_seeds:
            r,h,energy=_simulate_batch(M,ebn0_db,batch_bits,np.random.default_rng(seed))
            total_bits+=r["n_bits"]
            total_symbols+=r["n_symbols"]
            errors+=r["bit_errors"]
            symbol_errors+=r["symbol_errors"]
            sum_h_sq+=int(np.dot(h,h))
            total_energy+=energy
            del h
        ber=errors/total_bits
        # Sample variance of independent per-symbol bit-error fractions Z=h/k.
        var=max(0.,(sum_h_sq/k**2-(errors/k)**2/total_symbols)/(total_symbols-1))
        se=float(np.sqrt(var/total_symbols)) if symbol_errors else None
        signal,error,noise=total_energy
        row.update(n_bits=total_bits,n_symbols=total_symbols,bit_errors=errors,
                   symbol_errors=symbol_errors,ber=ber,ber_se=se,
                   evm=float(np.sqrt(error/signal)),
                   measured_noise_esn0_db=float(10*np.log10(signal/noise)))
    row.update(sweep_confidence(row))
    return row


def simulate_ber(M, ebn0_db, n_bits, rng):
    obs,h=simulate_point(M,ebn0_db,n_bits,rng)
    return obs["ber"],obs["bit_errors"],h


def run_link(rx_power_dbm, noise_figure_db=5, symbol_rate=10e6,
             noise_bandwidth=12.5e6, target_ber=1e-3, margin_db=1,
             n_bits=600_000, seed=42, fault="none"):
    if fault not in ("none","double_noise","phase"):
        raise ValueError("Unknown fault")
    rng=np.random.default_rng(seed)
    rf,esn0=calculate_link_snr(rx_power_dbm, noise_figure_db, noise_bandwidth,symbol_rate)
    M=select_modulation(esn0,calculate_thresholds(target_ber),margin_db)
    out={"status":"active" if M else "outage","M":M,"modulation":M,"rx_power_dbm":float(rx_power_dbm),
         "rf_snr_db":rf,"esn0_db":esn0,"EsN0_dB":esn0,"fault":fault}
    if not M:
        out.update(rate_mbps=0.,raw_rate=0.,evm=None,evm_theory=None,ber=None,ber_theory=None,
                   bit_errors=None,n_bits=0,measured_noise_esn0_db=None,ber_upper_zero=None)
        return out
    k=bits_per_symbol(M); _count(n_bits,k)
    bits=rng.integers(0,2,n_bits,dtype=np.int8)
    tx=modulate(bits,M)
    rx,noise,n0=add_awgn(tx,esn0,k=k,reference="esn0",rng=rng)
    if fault=="double_noise":
        noise=noise*np.sqrt(2)
        rx=tx+noise
    elif fault=="phase":
        rx=tx*np.exp(1j*np.deg2rad(25))+noise
    obs,_=_observations(tx,rx,bits,M)
    out.update(obs)
    rate=symbol_rate*k
    out.update(rate_mbps=float(rate/1e6),raw_rate=float(rate),
               ber_theory=theoretical_ber_esn0(M,esn0),evm_theory=float(np.sqrt(n0)),
               measured_noise_esn0_db=float(10*np.log10(np.mean(abs(tx)**2)/np.mean(abs(noise)**2))))
    return out

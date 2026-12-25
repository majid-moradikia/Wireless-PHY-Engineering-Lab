"""Physical received energy -> normalized coherent detector -> BER and EVM."""
import numpy as np
from shared_phy.modem import modulate, bits_per_symbol
from shared_phy.channel import add_awgn
from shared_phy.receiver import detect_slicer
from shared_phy.metrics import calculate_ber, evm_rms, ber_standard_error, zero_error_upper
from shared_phy.adaptation import calculate_thresholds, select_modulation
from shared_phy.theory import theoretical_ber_esn0
from .rf_link import RFConfig, link_state, NAMES, TOL


def simulate(M, link, n_symbols=200_000, seed=2026):
    """Forced-mode benchmark. Each symbol is an independent statistical unit."""
    if not isinstance(n_symbols, (int, np.integer)) or n_symbols < 2:
        raise ValueError("n_symbols must be an integer >= 2")
    rng = np.random.default_rng(seed)
    q = bits_per_symbol(M)
    bits = rng.integers(0, 2, size=n_symbols*q)
    x = modulate(bits, M, es=1.)
    # E_rx is in joules, so amplitudes have units sqrt(J).
    er = link.er
    signal = np.sqrt(er)*x
    r, noise, n0_sim = add_awgn(signal, link.esn0_db, k=q, es=er,
                               reference="esn0", rng=rng)
    y = r / np.sqrt(er)  # ideal known complex gain; no estimated gain
    _, rx_bits = detect_slicer(y, M)
    errors = int(np.count_nonzero(bits != rx_bits))
    counts = (bits != rx_bits).reshape(-1, q).sum(axis=1)
    ber = calculate_ber(bits, rx_bits)
    se = ber_standard_error(counts, M)
    return dict(M=M, mode=NAMES[M], distance_m=link.distance_m, n_symbols=n_symbols,
                n_bits=int(bits.size), errors=errors, ber=ber,
                ber_theory=theoretical_ber_esn0(M, link.esn0_db),
                evm=100*evm_rms(x,y), evm_theory=100*10**(-link.esn0_db/20),
                se=se, lower95=max(0., ber-1.96*se) if errors else None,
                upper95=min(1., ber+1.96*se) if errors else None,
                upper=zero_error_upper(n_symbols) if not errors else None,
                n0_sim=float(n0_sim), n0_emp=float(np.mean(np.abs(noise)**2)),
                esn0_db=link.esn0_db, ebn0_db=link.ebn0_db(M), seed=seed)


def choose_mode(link, config, thresholds=None):
    th = calculate_thresholds(config.target_ber) if thresholds is None else thresholds
    # The tolerance handles rounding at an analytically exact boundary only.
    return select_modulation(link.esn0_db + TOL, th, margin_db=config.reserve_db)


def run_adaptive(distance_m, config=RFConfig(), n_symbols=200_000, seed=2026):
    link = link_state(distance_m, config)
    th = calculate_thresholds(config.target_ber)
    M = choose_mode(link, config, th)
    if not M:
        return dict(M=0, mode="Inactive", active=False, rate_mbps=0.,
                    ber=None, evm=None, errors=None, n_bits=0, distance_m=distance_m)
    result = simulate(M, link, n_symbols, seed)
    result.update(active=True, rate_mbps=link.rs*bits_per_symbol(M)/1e6,
                  residual_margin_db=link.esn0_db-th[M]-config.reserve_db)
    return result

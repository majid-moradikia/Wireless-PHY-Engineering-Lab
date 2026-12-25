"""Physical RF link budget; dBm for power, dB for ratios, SI internally."""
from dataclasses import dataclass
import numpy as np
from scipy.special import erfcinv

C = 299_792_458.0
KB = 1.380649e-23

@dataclass(frozen=True)
class LinkConfig:
    fc: float = 2.4e9
    eirp_dbm: float = 22.0
    rx_net_db: float = 1.0
    path_exponent: float = 3.0
    noise_figure_db: float = 5.0
    temp_k: float = 290.0
    bandwidth: float = 20e6
    symbol_rate: float = 10e6

def budget(distance_m=100.0, cfg=LinkConfig()):
    """Median received power, in-band noise, and matched-filter symbol SNR."""
    if not np.all(np.isfinite([distance_m,*vars(cfg).values()])) or distance_m < 1 or min(cfg.fc,cfg.temp_k,cfg.bandwidth,cfg.symbol_rate,cfg.path_exponent) <= 0:
        raise ValueError("Log-distance reference is 1 m; positive SI parameters required.")
    pl = 20*np.log10(4*np.pi*cfg.fc/C) + 10*cfg.path_exponent*np.log10(distance_m)
    pr = cfg.eirp_dbm + cfg.rx_net_db - pl
    n0 = KB*cfg.temp_k*10**(cfg.noise_figure_db/10)
    noise = 10*np.log10(n0*cfg.bandwidth)+30
    es = pr - (10*np.log10(n0*cfg.symbol_rate)+30)
    return dict(path_loss_db=float(pl), pr_dbm=float(pr), noise_dbm=float(noise),
                snr_db=float(pr-noise), esn0_db=float(es), ebn0_db=float(es-10*np.log10(2)),
                n0_w_hz=float(n0))

def qpsk_threshold_db(target_ber=1e-3):
    if not 0 < target_ber < .5:
        raise ValueError("target BER must be between 0 and .5")
    return float(10*np.log10(erfcinv(2*target_ber)**2))

def margin_db(distance_m=100, cfg=LinkConfig(), target_ber=1e-3):
    return budget(distance_m,cfg)["ebn0_db"]-qpsk_threshold_db(target_ber)

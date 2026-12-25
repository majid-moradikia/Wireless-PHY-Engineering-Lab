"""Bridge physical received power and noise-equivalent bandwidth to symbol SNR."""
import numpy as np


def noise_floor_dbm(noise_figure_db, noise_bandwidth_hz):
    if not np.isfinite(noise_figure_db) or not np.isfinite(noise_bandwidth_hz) or noise_bandwidth_hz<=0:
        raise ValueError("Invalid noise bandwidth or noise figure")
    return float(-174 + 10*np.log10(noise_bandwidth_hz) + noise_figure_db)


def calculate_link_snr(rx_power_dbm, noise_figure_db, noise_bandwidth_hz, symbol_rate):
    if not np.isfinite(rx_power_dbm) or not np.isfinite(symbol_rate) or symbol_rate<=0:
        raise ValueError("Invalid received power or symbol rate")
    rf=rx_power_dbm-noise_floor_dbm(noise_figure_db,noise_bandwidth_hz)
    es=rf+10*np.log10(noise_bandwidth_hz/symbol_rate)
    return float(rf),float(es)

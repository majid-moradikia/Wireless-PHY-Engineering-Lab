"""Deterministic RF budget at the receiver input; coherent symbol-level model."""
from dataclasses import dataclass, replace
import math
from shared_phy.modem import bits_per_symbol
from shared_phy.adaptation import calculate_thresholds

K_B = 1.380649e-23
T0 = 290.0
C = 299792458.0
N0_DBM_HZ = 10 * math.log10(K_B * T0) + 30
NAMES = {2: "BPSK", 4: "QPSK", 16: "16-QAM", 64: "64-QAM"}
TOL = 1e-10  # dB rounding tolerance, not extra margin


def finite(name, value):
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return float(value)


def positive(name, value):
    value = finite(name, value)
    if value <= 0:
        raise ValueError(f"{name} must be positive")
    return value


def nonnegative(name, value):
    value = finite(name, value)
    if value < 0:
        raise ValueError(f"{name} must be nonnegative")
    return value


def dbm_to_w(dbm):
    return 10 ** ((finite("dBm", dbm) - 30) / 10)


def w_to_dbm(w):
    return 10 * math.log10(positive("power (W)", w)) + 30


def eirp_dbm(tx_dbm, tx_gain_dbi, tx_loss_db):
    return finite("TX power", tx_dbm) + finite("TX gain", tx_gain_dbi) - nonnegative("TX loss", tx_loss_db)


def fspl_db(frequency_hz, distance_m):
    return 20 * math.log10(4 * math.pi * positive("frequency", frequency_hz)
                           * positive("distance", distance_m) / C)


def path_loss_db(frequency_hz, distance_m, exponent, reference_m=1.0):
    d = positive("distance", distance_m)
    d0 = positive("reference distance", reference_m)
    if d < d0:
        raise ValueError("distance must be at least the reference distance")
    return fspl_db(frequency_hz, d0) + 10 * positive("path exponent", exponent) * math.log10(d/d0)


def noise_density(nf_db):
    # Conventional NF and matched thermal source both referenced to 290 K.
    return K_B * T0 * 10 ** (nonnegative("noise figure", nf_db) / 10)


def noise_floor_dbm(nf_db, bandwidth_hz):
    return w_to_dbm(noise_density(nf_db) * positive("noise bandwidth", bandwidth_hz))


@dataclass(frozen=True)
class RFConfig:
    eirp_dbm: float = 22.0
    rx_net_gain_db: float = 1.0
    frequency_hz: float = 2.4e9
    path_exponent: float = 3.0
    reference_m: float = 1.0
    nf_db: float = 5.0
    symbol_rate: float = 10e6
    noise_bandwidth_hz: float = 20e6
    rolloff: float = .25
    reserve_db: float = 10.0
    target_ber: float = 1e-3

    def __post_init__(self):
        for key in ("eirp_dbm", "rx_net_gain_db"):
            finite(key, getattr(self, key))
        for key in ("frequency_hz", "path_exponent", "reference_m", "symbol_rate", "noise_bandwidth_hz"):
            positive(key, getattr(self, key))
        for key in ("nf_db", "reserve_db"):
            nonnegative(key, getattr(self, key))
        if not 0 <= self.rolloff <= 1:
            raise ValueError("rolloff must be in [0,1]")
        if not 0 < self.target_ber < .5:
            raise ValueError("target BER must be between zero and 0.5")


@dataclass(frozen=True)
class LinkState:
    distance_m: float
    loss_db: float
    pr_dbm: float
    pr_w: float
    noise_dbm: float
    rf_snr_db: float
    esn0_db: float
    er: float
    n0: float
    rs: float

    def ebn0_db(self, M):
        return self.esn0_db - 10 * math.log10(bits_per_symbol(M))


def link_state(distance_m, config=RFConfig()):
    loss = path_loss_db(config.frequency_hz, distance_m, config.path_exponent, config.reference_m)
    pr_dbm = config.eirp_dbm + config.rx_net_gain_db - loss
    pr_w = dbm_to_w(pr_dbm)
    n0 = noise_density(config.nf_db)
    er = pr_w / config.symbol_rate
    pn = n0 * config.noise_bandwidth_hz
    return LinkState(distance_m, loss, pr_dbm, pr_w, w_to_dbm(pn),
                     10 * math.log10(pr_w/pn), 10 * math.log10(er/n0), er, n0, config.symbol_rate)


def sensitivity_dbm(M, config=RFConfig(), thresholds=None):
    bits_per_symbol(M)
    th = calculate_thresholds(config.target_ber) if thresholds is None else thresholds
    return w_to_dbm(noise_density(config.nf_db) * config.symbol_rate * 10**(th[M]/10))


def max_distance(M, config=RFConfig(), thresholds=None):
    """Modeled boundary (m), or None if even d0 lacks the required reserve."""
    needed = sensitivity_dbm(M, config, thresholds) + config.reserve_db
    pr0 = link_state(config.reference_m, config).pr_dbm
    if pr0 < needed - TOL:
        return None
    return config.reference_m * 10**(max(0., pr0-needed)/(10*config.path_exponent))


def nominal_bandwidth_hz(config):
    return (1+config.rolloff)*config.symbol_rate


def evaluate(M, distance_m, config=RFConfig(), bandwidth_limit_hz=None, thresholds=None):
    q = bits_per_symbol(M)
    th = calculate_thresholds(config.target_ber) if thresholds is None else thresholds
    state = link_state(distance_m, config)
    sensitivity = sensitivity_dbm(M, config, th)
    raw = state.pr_dbm - sensitivity
    residual = raw - config.reserve_db
    bw = nominal_bandwidth_hz(config)
    bw_pass = bandwidth_limit_hz is None or bw <= positive("bandwidth limit", bandwidth_limit_hz) + 1e-6
    return dict(M=M, mode=NAMES[M], rate_mbps=config.symbol_rate*q/1e6,
                symbol_rate_mbaud=config.symbol_rate/1e6, bandwidth_mhz=bw/1e6,
                sensitivity_dbm=sensitivity, pr_dbm=state.pr_dbm, raw_margin_db=raw,
                residual_margin_db=residual, coverage_m=max_distance(M, config, th),
                margin_pass=bool(residual >= -TOL), bandwidth_pass=bool(bw_pass),
                feasible=bool(residual >= -TOL and bw_pass))


def compare_fixed_rate(rate_mbps, distance_m, config=RFConfig(), bandwidth_limit_hz=25e6):
    rb = positive("raw data rate", rate_mbps)*1e6
    th = calculate_thresholds(config.target_ber)
    return [evaluate(M, distance_m, replace(config, symbol_rate=rb/bits_per_symbol(M)),
                     bandwidth_limit_hz, th) for M in NAMES]

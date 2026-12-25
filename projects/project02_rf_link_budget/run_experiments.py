"""Generate immutable, seeded reference results; no network or hardware data."""
import csv
from dataclasses import asdict, replace
import json
from pathlib import Path
import numpy as np
from shared_phy.adaptation import calculate_thresholds
from shared_phy.theory import theoretical_ber_esn0
from .rf_link import (RFConfig, NAMES, link_state, evaluate, max_distance,
                      compare_fixed_rate, N0_DBM_HZ)
from .end_to_end import choose_mode, simulate

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"

def write_csv(name, rows):
    with (RESULTS/name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def build():
    RESULTS.mkdir(exist_ok=True)
    cfg = RFConfig()
    thresholds = {f"{target:.5f}".rstrip("0").rstrip("."): calculate_thresholds(target) for target in [1e-2,1e-3,1e-4,1e-5]}
    th = thresholds["0.001"]
    modes = [evaluate(M,100,cfg,thresholds=th) for M in NAMES]
    rate = compare_fixed_rate(40,100,cfg)
    sensitivity_cfg = replace(cfg,reserve_db=0)
    # Fixed seed per case is intentional to pair input/noise traces across
    # distances for each M. Within each case symbols are independent.
    forced = [simulate(M,link_state(100,cfg)) for M in NAMES]
    boundary = [simulate(M,link_state(max_distance(M,sensitivity_cfg,th), cfg)) for M in NAMES]
    sweep = []
    for M in NAMES:
        d0 = max_distance(M,sensitivity_cfg,th)
        for factor in [.5,.7,.85,1.,1.2,1.5,2.]:
            d = d0*factor
            sweep.append(simulate(M,link_state(d,cfg)))
    trace = []
    for d in range(1,351):
        state = link_state(d,cfg)
        M = choose_mode(state,cfg,th)
        trace.append(dict(distance_m=d, pr_dbm=state.pr_dbm, noise_dbm=state.noise_dbm,
                          rf_snr_db=state.rf_snr_db, esn0_db=state.esn0_db,
                          evm_theory=100*10**(-state.esn0_db/20), M=M,
                          mode=NAMES.get(M,"Inactive"), raw_rate_mbps=cfg.symbol_rate*np.log2(M)/1e6 if M else 0.,
                          predicted_ber=theoretical_ber_esn0(M,state.esn0_db) if M else None))
    tradeoffs = []
    for label, M, change in [
        ("Original 16-QAM",16,{}), ("+5 dB EIRP",16,dict(eirp_dbm=27)),
        ("NF improved by 3 dB",16,dict(nf_db=2)), ("+2 dB EIRP, -3 dB NF",16,dict(eirp_dbm=24,nf_db=2)),
        ("QPSK at 20 Mbaud",4,dict(symbol_rate=20e6)),
        ("QPSK with NF=4 dB",4,dict(symbol_rate=20e6,nf_db=4))]:
        c = replace(cfg,**change)
        tradeoffs.append(dict(option=label,eirp_dbm=c.eirp_dbm,nf_db=c.nf_db,
                              **evaluate(M,100,c,25e6,th)))
    outputs = dict(config=asdict(cfg), noise_density_dbm_hz=N0_DBM_HZ,
                   thresholds=thresholds, baseline=asdict(link_state(100,cfg)),
                   modes=modes, fixed_rate=rate, tradeoffs=tradeoffs,
                   forced=forced, boundary=boundary, sweep=sweep, trace=trace)
    for name, rows in [("mode_summary.csv",modes), ("fixed_rate.csv",rate),
                       ("tradeoffs.csv",tradeoffs), ("forced_100m.csv",forced),
                       ("sensitivity_validation.csv",boundary), ("ber_distance_sweep.csv",sweep),
                       ("adaptive_trace.csv",trace)]:
        write_csv(name,rows)
    (RESULTS/"results.json").write_text(json.dumps(outputs,indent=2,allow_nan=False)+"\n")
    return outputs

if __name__ == "__main__":
    out = build()
    print("Produced 7 CSV files and results.json")
    print("Monte Carlo trials:",len(out["sweep"])+len(out["forced"])+len(out["boundary"]))
    print("Nominal bits:",sum(r["n_bits"] for key in ("sweep","forced","boundary") for r in out[key]))

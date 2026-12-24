"""Reproduce the Project 01 figures and numeric data. Run from repo root."""
import argparse
import csv
import json
import platform
from pathlib import Path
import numpy as np
import scipy
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shared_phy import (modulate, demodulate, constellation, add_awgn, ebn0_to_esn0,
                        ber, evm, ber_reference, ber_approx, select_modulation, required_esn0)
from shared_phy.modem import MODULATIONS

NAMES = {2:"BPSK",4:"QPSK",16:"16-QAM",64:"64-QAM"}
COLORS = {2:"#2563eb",4:"#0d9488",16:"#d97706",64:"#9333ea"}
DEFAULT_OUT = Path(__file__).resolve().parent / "results"


def trial(bits, M, es_db, rng):
    s = modulate(bits, M)
    r = add_awgn(s, es_db, rng)
    recovered = demodulate(r, M)
    result = ber(bits, recovered)
    k = int(np.log2(M))
    # Within-symbol bit errors may be correlated for QAM; independent symbol trials.
    symbol_fractions = (bits != recovered).reshape(-1, k).mean(axis=1)
    result["ber_se"] = float(symbol_fractions.std(ddof=1) / np.sqrt(len(symbol_fractions)))
    result.update(evm(s,r))
    result.update({"M":M, "modulation":NAMES[M], "EsN0_db":float(es_db),
                   "EbN0_db":float(es_db - 10*np.log10(k)),
                   "ber_exact":ber_reference(M,es_db), "ber_approx":float(ber_approx(M,es_db))})
    return result


def simulate(n_bits=600_000, seed=42):
    if n_bits < 24 or n_bits % 12:
        raise ValueError("n_bits must be >=24 and divisible by 12")
    rng = np.random.default_rng(seed)
    sweeps = []
    for M in MODULATIONS:
        bits = rng.integers(0,2,n_bits)
        for eb_db in range(0,15,2):
            sweeps.append(trial(bits, M, ebn0_to_esn0(eb_db,M), rng))
    same_snr = []
    rng=np.random.default_rng(seed)
    for M in MODULATIONS:
        same_snr.append(trial(rng.integers(0,2,n_bits),M,12,rng))
    thresholds=[]
    for M in MODULATIONS:
        approx=required_esn0(M,1e-3)
        exact=required_esn0(M,1e-3,exact=True)
        thresholds.append({"M":M,"modulation":NAMES[M],"bits_per_symbol":int(np.log2(M)),
                           "approx_threshold_dB":approx,"exact_threshold_dB":exact,
                           "equiv_evm_percent":100*10**(-approx/20),"rate_Mbps":float(np.log2(M))})
    rng=np.random.default_rng(seed)
    decisions=[]
    for es_db in [0,8,12,18,24]:
        chosen=select_modulation(es_db)
        decisions.append({"EsN0_db":es_db,"selected_M":chosen,
                         **(trial(rng.integers(0,2,n_bits),chosen,es_db,rng) if chosen else {})})
    return {"config":{"n_bits":n_bits,"seed":seed,"symbol_rate_Msym_s":1,
                      "target_ber":1e-3,"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"matplotlib":matplotlib.__version__},
            "ber_sweep":sweeps,"equal_esn0":same_snr,"thresholds":thresholds,"adaptation":decisions}


def write_csv(path, rows):
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)


def make_figures(data, out):
    plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.titleweight":"bold","figure.facecolor":"white","axes.facecolor":"white"})
    fig,ax=plt.subplots(figsize=(9,5.5))
    for M in MODULATIONS:
        rows=[r for r in data["ber_sweep"] if r["M"]==M]
        x=np.array([r["EbN0_db"] for r in rows]); b=np.array([r["ber"] for r in rows])
        xx=np.linspace(0,14,141); yy=[ber_reference(M,ebn0_to_esn0(v,M)) for v in xx]
        ax.semilogy(xx,yy,"--",color=COLORS[M],alpha=.85,label=NAMES[M]+" exact theory")
        ax.semilogy(x[b>0],b[b>0],"o",color=COLORS[M],ms=5)
    ax.set(xlabel="Eb/N0 (dB)",ylabel="Bit error rate",ylim=(1e-6,1),xlim=(0,14),
           title="Uncoded Gray modulation over AWGN")
    ax.grid(True,which="both",alpha=.18); ax.legend(loc="upper right",fontsize=9)
    fig.text(.14,.01,f"Points: Monte Carlo ({data['config']['n_bits']:,} bits/point); zero errors omitted. Dashed: exact reference.\nBPSK/QPSK references coincide.",fontsize=9)
    fig.tight_layout(rect=[0,.07,1,1]);fig.savefig(out/"ber_vs_ebn0.png",dpi=180);plt.close(fig)

    rng=np.random.default_rng(data["config"]["seed"])
    fig,axs=plt.subplots(1,4,figsize=(12,4.0),sharex=True,sharey=True)
    for M,ax in zip(MODULATIONS,axs):
        bits=rng.integers(0,2,1200*int(np.log2(M)))
        s=modulate(bits,M); y=add_awgn(s,12,rng); pts,_=constellation(M)
        ax.scatter(y.real,y.imag,s=3,c=COLORS[M],alpha=.24)
        ax.scatter(pts.real,pts.imag,s=13,c="#162339",marker="+",linewidths=1.5)
        ax.set_title(NAMES[M]); ax.set_aspect("equal"); ax.grid(alpha=.18);ax.set_xlim(-1.65,1.65);ax.set_ylim(-1.65,1.65);ax.set_xlabel("I")
    axs[0].set_ylabel("Q")
    fig.suptitle("Es/N0 = 12 dB; colored dots: received; black +: reference")
    fig.subplots_adjust(left=.065,right=.985,bottom=.18,top=.80,wspace=.08);fig.savefig(out/"constellations.png",dpi=180);plt.close(fig)

    fig,axs=plt.subplots(1,2,figsize=(10,4))
    x=np.linspace(0,30,151);axs[0].plot(x,100*10**(-x/20),color="#2563eb",lw=2)
    axs[0].set(title="AWGN EVM",xlabel="Es/N0 (dB)",ylabel="RMS EVM (%)");axs[0].grid(alpha=.2)
    rows=data["equal_esn0"]; labels=[r["modulation"] for r in rows]
    axs[1].bar(labels,[r["ber"]*100 for r in rows],color=[COLORS[r["M"]] for r in rows])
    axs[1].set(title="Same Es/N0 = 12 dB",ylabel="Simulated BER (%)")
    for i,r in enumerate(rows):
        axs[1].text(i,r["ber"]*100+.2,("0 observed" if r["errors"]==0 else f"{r['ber']*100:.3g}%"),ha="center",fontsize=9)
    axs[1].set_ylim(0,max(r["ber"]*100 for r in rows)*1.2)
    fig.tight_layout();fig.savefig(out/"evm_and_ber.png",dpi=180);plt.close(fig)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n-bits",type=int,default=600000);parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--out",type=Path,default=DEFAULT_OUT)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    data=simulate(args.n_bits,args.seed)
    (args.out/"results.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    for name in ["ber_sweep","equal_esn0","thresholds","adaptation"]:
        write_csv(args.out/(name+".csv"),data[name])
    make_figures(data,args.out)
    print("Noiseless mapping and independent benchmark tests: run python -m unittest discover -s tests -v")
    print("Adaptation (target BER 1e-3):")
    for r in data["adaptation"]:
        print(r["EsN0_db"],r["selected_M"],r.get("ber"))
    print("Results:",args.out)
if __name__=="__main__":
    main()

"""Single benchmark entry point: python -m projects.project01_digital_modulation.run_experiments."""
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
from shared_phy.modem import MODULATIONS, constellation
from shared_phy.channel import add_awgn
from shared_phy.metrics import evm_rms, estimate_complex_gain
from shared_phy.theory import theoretical_ber_esn0
from shared_phy.adaptation import calculate_thresholds, select_robust_modulation, evaluate_policy
from shared_phy.receiver import detect_slicer, bit_llr
from .experiment import simulate_point, simulate_sweep_point, run_link

ROOT=Path(__file__).resolve().parent
RESULTS=ROOT/"results"
BER_BATCH_BITS=600_000
BER_EXTENDED_POINTS={(2,10),(2,12),(4,10),(4,12),(16,14),(16,16),(64,18)}
BER_EXTENDED_BATCHES=20
TRUE_SNR=np.array([4,7,9,11,12,15,16,17,19,22,24,26,25,23,22,21,19,17,16,15,14,11,10,9,8,6,7,9,11,14,18,24],float)
ESTIMATED_SNR=np.array([4.7,7.6,8.6,11.8,11.8,15.5,16.6,16.5,19.4,22.9,23.5,26.2,24.7,23.7,22.8,20.2,19.4,16.3,16.8,15.5,13.6,10.3,10.3,9.8,7.4,6.7,6.7,8.6,11.6,14.5,17.6,24.8])


def write_csv(name, rows):
    if not rows: return
    keys=list(dict.fromkeys(key for row in rows for key in row))
    with (RESULTS/(name+".csv")).open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)


def generate():
    points=np.arange(0,20,2)
    seeds=np.random.SeedSequence(2026).spawn(len(MODULATIONS)*len(points))
    ber=[]
    for i,M in enumerate(MODULATIONS):
        for j,db in enumerate(points):
            point_index=i*len(points)+j
            # Preserve the original draw at every operating point. Extended
            # points add independent streams from a disjoint SeedSequence branch.
            extra=(np.random.SeedSequence(2026,spawn_key=(40,point_index)).spawn(BER_EXTENDED_BATCHES-1)
                   if (M,db) in BER_EXTENDED_POINTS else ())
            row=simulate_sweep_point(M,float(db),BER_BATCH_BITS,
                                     np.random.default_rng(seeds[point_index]),extra)
            ber.append(row)
    s,labels=constellation(16)
    tx=np.tile(s,9375); bits=np.tile(labels,(9375,1)).ravel()
    evm=[]
    for db,ss in zip([5,10,15,20,25,30],np.random.SeedSequence(2026).spawn(6)):
        rx,_,n0=add_awgn(tx,db,k=4,reference="esn0",rng=np.random.default_rng(ss))
        errors=int(np.count_nonzero(detect_slicer(rx,16)[1]!=bits))
        evm.append({"M":16,"esn0_db":db,"evm":evm_rms(tx,rx),"evm_theory":float(np.sqrt(n0)),
                    "ber":errors/bits.size,"bit_errors":errors,"n_symbols":tx.size,"n_bits":bits.size})
    theta=np.deg2rad(15); match=2*np.sin(theta/2)
    awgn,_,_=add_awgn(tx,-20*np.log10(match),k=4,reference="esn0",rng=np.random.default_rng(42))
    matched=[]
    for case,y in [("AWGN",awgn),("15-degree phase",tx*np.exp(1j*theta))]:
        h=estimate_complex_gain(tx,y); errors=int(np.count_nonzero(detect_slicer(y,16)[1]!=bits))
        matched.append({"case":case,"evm":evm_rms(tx,y),"evm_corrected":evm_rms(tx,y/h),
                        "ber":errors/bits.size,"bit_errors":errors,"n_bits":bits.size})
    cal_tx=np.tile(s,10_000)
    cal_rx,cal_n,n0=add_awgn(cal_tx,8,k=4,reference="ebn0",rng=np.random.default_rng(42))
    P=np.mean(np.abs(cal_n)**2)
    cal={"M":16,"n_symbols":len(cal_n),"ebn0_db":8,"n0":n0,"measured_n0":float(P),
         "mean_i":float(cal_n.real.mean()),"mean_q":float(cal_n.imag.mean()),
         "var_i":float(cal_n.real.var()),"var_q":float(cal_n.imag.var()),
         "iq_correlation":float(np.corrcoef(cal_n.real,cal_n.imag)[0,1]),
         "lag1_abs":float(abs(np.mean(cal_n[1:]*np.conj(cal_n[:-1]))/n0)),
         "measured_esn0_db":float(10*np.log10(np.mean(np.abs(cal_tx)**2)/P))}
    th=[]
    for target in [1e-2,1e-3,1e-4,1e-5]:
        th.extend({"target_ber":target,"M":m,"esn0_db":float(t)} for m,t in calculate_thresholds(target).items())
    T=calculate_thresholds(1e-3); valid=[]
    for m,ss in zip(MODULATIONS,np.random.SeedSequence(2026).spawn(4)):
        rng=np.random.default_rng(ss)
        for offset in [-1,0,1]:
            esn0=T[m]+offset
            row,_=simulate_point(m,esn0-10*np.log10(np.log2(m)),600_000,rng)
            row["offset_db"]=offset
            valid.append(row)
    policies={f"Fixed {m}":np.full(len(TRUE_SNR),m,dtype=int) for m in MODULATIONS}
    for name,margin,hyst in [("Basic adaptive",0,0),("Adaptive + margin",1,0),("Adaptive + margin + hysteresis",1,1)]:
        prev=0; seq=[]
        for x in ESTIMATED_SNR:
            prev=select_robust_modulation(x,T,prev,margin,hyst); seq.append(prev)
        policies[name]=np.array(seq)
    trace=[{"interval":i+1,"true_esn0_db":float(s),"estimated_esn0_db":float(e),
            **{name:int(seq[i]) for name,seq in policies.items()}} for i,(s,e) in enumerate(zip(TRUE_SNR,ESTIMATED_SNR))]
    summary=[{"policy":name,**evaluate_policy(seq,TRUE_SNR,10e6)} for name,seq in policies.items()]
    powers=[-94,-90,-86,-82,-80,-76,-72]
    links=[run_link(p,seed=ss) for p,ss in zip(powers,np.random.SeedSequence(2026).spawn(len(powers)))]
    faults=[{"case":case,**run_link(-80,seed=42,fault=fault)} for case,fault in
            [("Healthy","none"),("Double noise","double_noise"),("25-degree phase","phase")]]
    result={"metadata":{"scope":"uncoded coherent symbol-level AWGN; synthetic RF/SNR scenarios; no hardware measurements",
              "python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"matplotlib":matplotlib.__version__,
              "seed":2026,"bit_polarity":"0 positive, reflected Gray, MSB-first","evm_units":"RMS fraction",
              "ber_sweep_batch_bits":BER_BATCH_BITS,
              "ber_sweep_extended_batches":BER_EXTENDED_BATCHES,
              "ber_sweep_extended_points":[{"M":m,"ebn0_db":db} for m,db in sorted(BER_EXTENDED_POINTS)],
              "ber_sweep_total_bits":sum(row["n_bits"] for row in ber),
              "ber_confidence":"pointwise 95%; exact Clopper-Pearson on positive independent BPSK/QPSK bit errors; approximate symbol-normal on positive higher QAM only with >=50 error and nonerror symbols; zero-error one-sided upper bound",
              "ber_zero_bound":"independent bits for BPSK/QPSK; conservative symbol-error upper bound for higher QAM",
              "fault_theory":"ber_theory and evm_theory in fault rows are the nominal healthy-reference predictions, not impairment-adjusted"},
            "ber_sweep":ber,"evm_sweep":evm,"evm_matched":matched,"noise_validation":cal,
            "receiver_example":{"received":[.54,-.20],"n0":.04,
                "exact_llr":bit_llr([.54-.20j],16,.04).tolist(),
                "maxlog_llr":bit_llr([.54-.20j],16,.04,max_log=True).tolist()},
            "thresholds":th,"threshold_validation":valid,"adaptation_trace":trace,
            "adaptation_summary":summary,"link_sweep":links,"faults":faults}
    RESULTS.mkdir(exist_ok=True)
    for name,rows in result.items():
        if isinstance(rows,list): write_csv(name,rows)
    (RESULTS/"results.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
    return result


def plot_ber_benchmark(rows):
    """Four common-scale panels: exact theory, observed BER, and sampling uncertainty.

    Zero errors have no positive observed BER; display their one-sided bounds instead.
    Return the figure so static documentation and notebooks share the same chart.
    """
    from matplotlib.ticker import LogLocator, LogFormatterMathtext
    from shared_phy.theory import theoretical_ber_ebn0

    # A different shape and semantic color for each type of evidence; identical scales
    # in all panels make differences between modulation orders directly comparable.
    theory_color, mc_color, upper_color = "#25486c", "#087c76", "#ad6323"
    fig, axs = plt.subplots(2, 2, figsize=(9.7, 7.6), sharex=True, sharey=True)
    fig.patch.set_facecolor("white")
    x_dense = np.linspace(0, 18, 361)
    handles = {}
    base_budget = min(row["n_bits"] for row in rows)
    for ax, m in zip(axs.flat, MODULATIONS):
        selected = sorted((row for row in rows if row["M"] == m), key=lambda row: row["ebn0_db"])
        line, = ax.semilogy(x_dense, theoretical_ber_ebn0(m, x_dense), color=theory_color,
                            lw=1.85, label="Exact analytical BER", zorder=2)
        handles.setdefault("theory", line)
        positive = [row for row in selected if row["bit_errors"] > 0]
        measured = ax.scatter([row["ebn0_db"] for row in positive], [row["ber"] for row in positive],
                              s=30, facecolors="white", edgecolors=mc_color, linewidths=1.35,
                              label="Observed Monte Carlo BER", zorder=5)
        handles.setdefault("measured", measured)
        ci = [row for row in positive if row.get("ber_ci95_low") is not None
              and row.get("ber_ci95_high") is not None]
        if ci:
            intervals = ax.errorbar([row["ebn0_db"] for row in ci], [row["ber"] for row in ci],
                                    yerr=[[row["ber"]-row["ber_ci95_low"] for row in ci],
                                          [row["ber_ci95_high"]-row["ber"] for row in ci]],
                                    fmt="none", ecolor=mc_color, elinewidth=1.2, capsize=4.1,
                                    capthick=1.05, label="Two-sided 95% interval", zorder=4)
            handles.setdefault("ci", intervals)
        zero = [row for row in selected if row["bit_errors"] == 0]
        if zero:
            bounds = ax.scatter([row["ebn0_db"] for row in zero],
                                [row["ber_upper_zero"] for row in zero], marker="v", s=49,
                                facecolors=upper_color, edgecolors="white", linewidths=.65,
                                label="95% zero-error upper bound", zorder=6)
            handles.setdefault("zero", bounds)

        # Expose the sparse-error diagnostic rather than implying that every
        # positive point has an interval merely hidden inside its marker.
        sparse = [row for row in positive if row.get("ber_ci95_method") == "insufficient_symbol_errors"]
        if m == 16 and len(sparse) == 1:
            point = sparse[0]
            ax.annotate(f'{point["bit_errors"]} bit errors\nInterval withheld',
                        xy=(point["ebn0_db"], point["ber"]), xytext=(8.2, 8e-8),
                        fontsize=8.4, color="#526576", ha="left", va="center",
                        arrowprops={"arrowstyle":"-", "color":"#8295a5", "lw":.9,
                                    "shrinkA":4, "shrinkB":5})

        title = "BPSK" if m == 2 else "QPSK" if m == 4 else f"{m}-QAM"
        ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color="#152e46", pad=9)
        extended = [row for row in selected if row["n_bits"] > base_budget]
        if extended:
            budget = max(row["n_bits"] for row in extended)
            dbs = ", ".join(f'{row["ebn0_db"]:g}' for row in extended)
            ax.set_title(f"{budget/1e6:g}M bits at {dbs} dB", loc="right", fontsize=9,
                         color="#526576", pad=9)
        ax.set(xlim=(-.35, 18.35), ylim=(1e-9, .5), xticks=np.arange(0, 19, 2))
        ax.yaxis.set_major_locator(LogLocator(base=10, numticks=12))
        ax.yaxis.set_major_formatter(LogFormatterMathtext(base=10))
        ax.grid(True, color="#d9e0e7", linewidth=.65, which="major")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#a5b4c2")
        ax.tick_params(axis="both", which="both", color="#a5b4c2", labelcolor="#304557", labelsize=9)
        ax.tick_params(axis="y", which="minor", left=False)

    for ax in axs[1]:
        ax.set_xlabel(r"$E_b/N_0$ (dB)", fontsize=10)
    for ax in axs[:, 0]:
        ax.set_ylabel("Bit-error rate", fontsize=10)

    fig.subplots_adjust(left=.105, right=.966, top=.78, bottom=.185, hspace=.35, wspace=.14)
    fig.text(.105, .960, "Uncoded AWGN  |  BER benchmark", fontsize=17, fontweight="bold", color="#152e46")
    fig.text(.105, .922, "Exact theory versus finite Monte Carlo trials; all four panels share one scale.",
             fontsize=10.3, color="#526576")
    legend_handles = [handles[key] for key in ("theory", "measured", "ci", "zero") if key in handles]
    fig.legend(handles=legend_handles, loc="upper left", bbox_to_anchor=(.102, .896),
               fontsize=9.1, frameon=False, ncol=2, handlelength=2.0, columnspacing=2.2,
               borderaxespad=0, labelspacing=.6)
    fig.text(.105, .101, f"Default: {base_budget/1e6:g}M bits per point. Extended fixed budgets are labeled above panels.",
             fontsize=9.2, color="#304557")
    fig.text(.105, .073, "95% intervals: exact binomial for BPSK/QPSK; QAM normal approximation only with ≥50 errored and ≥50 error-free symbols.",
             fontsize=8.7, color="#526576")
    fig.text(.105, .048, "Zero-error triangles are upper bounds (BPSK/QPSK: bit count; QAM: symbol count), not BER estimates.",
             fontsize=8.7, color="#526576")
    fig.text(.105, .023, "Bounds can rise when fewer bits are simulated. Theory below 10⁻⁹ is off scale; tiny intervals may hide inside markers.",
             fontsize=8.7, color="#526576")
    return fig


def figures(r):
    colors=["#2563a6","#168578","#b86f1e","#9c3d43"]
    plt.rcParams.update({"font.size":10,"figure.dpi":150,"axes.spines.top":False,"axes.spines.right":False})
    fig,axs=plt.subplots(1,4,figsize=(10,3.25),sharex=True,sharey=True,layout="constrained")
    for ax,m,c in zip(axs,MODULATIONS,colors):
        s,_=constellation(m); ax.scatter(s.real,s.imag,c=c,s=15)
        ax.axhline(0,color=".75",lw=.7); ax.axvline(0,color=".75",lw=.7); ax.set_aspect("equal")
        ax.set(xlim=(-1.25,1.25),ylim=(-1.25,1.25),title=("BPSK" if m==2 else "QPSK" if m==4 else f"{m}-QAM"),xlabel="I")
    axs[0].set_ylabel("Q"); fig.savefig(RESULTS/"constellations.png",bbox_inches="tight",pad_inches=.13); plt.close(fig)
    fig=plot_ber_benchmark(r["ber_sweep"])
    fig.savefig(RESULTS/"ber_vs_ebn0.png",dpi=180); plt.close(fig)
    rows=r["evm_sweep"]; fig,ax=plt.subplots(figsize=(6.3,4))
    ax.plot([x["esn0_db"] for x in rows],[100*x["evm_theory"] for x in rows],label="AWGN prediction",c=colors[0])
    ax.scatter([x["esn0_db"] for x in rows],[100*x["evm"] for x in rows],label="Monte Carlo",facecolors="none",edgecolors=colors[2])
    ax.set(xlabel="Es/N0 (dB)",ylabel="RMS EVM (%)"); ax.grid(alpha=.2); ax.legend()
    fig.tight_layout(); fig.savefig(RESULTS/"evm_vs_snr.png"); plt.close(fig)
    rows=r["link_sweep"]; fig,ax=plt.subplots(figsize=(6.5,4))
    cut=[calculate_thresholds(1e-3)[m]+1-174+5+10*np.log10(10e6) for m in MODULATIONS]
    ax.step([-96,*cut,-70],[0,10,20,40,60,60],where="post",c=colors[1],label="Analytical thresholds + 1 dB margin")
    ax.scatter([x["rx_power_dbm"] for x in rows],[x["rate_mbps"] for x in rows],c=colors[2],label="Sampled link conditions",zorder=3)
    ax.set(xlabel="Received power (dBm)",ylabel="Raw rate (Mbps)",ylim=(-2,64),xlim=(-96,-70))
    ax.grid(alpha=.2); ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(RESULTS/"link_rate.png"); plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--no-figures",action="store_true",help="Generate numerical data only")
    args=p.parse_args()
    r=generate()
    if not args.no_figures: figures(r)
    print(f"Generated {len(r['ber_sweep'])} BER points, {len(r['threshold_validation'])} threshold checks, "
          f"{len(r['link_sweep'])} link conditions and {len(r['faults'])} paired diagnostic cases.")
    print("Results:",RESULTS)


if __name__=="__main__": main()

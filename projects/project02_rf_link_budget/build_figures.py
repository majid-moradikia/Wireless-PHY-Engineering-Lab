"""Create publication-readable figures directly from recorded results."""
import json
from pathlib import Path
from dataclasses import replace
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from .rf_link import RFConfig, NAMES, path_loss_db

R = Path(__file__).resolve().parent / "results"
COLORS = {2:"#2563aa",4:"#087f77",16:"#b7791f",64:"#aa4353"}
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,
                     "axes.spines.right":False,"axes.labelcolor":"#263746","axes.titleweight":"bold",
                     "figure.facecolor":"white","axes.grid":True,"grid.alpha":.22,"savefig.dpi":160})

def save(fig,name):
    fig.tight_layout()
    fig.savefig(R/name, bbox_inches="tight")
    plt.close(fig)

def main():
    data=json.loads((R/"results.json").read_text())
    ds=np.geomspace(1,350,250)
    fig,ax=plt.subplots(figsize=(7.1,3.7))
    for f,c in [(2.4,"#2563aa"),(5,"#087f77"),(6,"#aa4353")]:
        ax.semilogx(ds,[path_loss_db(f*1e9,d,3) for d in ds],color=c,label=f"{f:g} GHz")
    ax.set(xlabel="Distance (m, log scale)",ylabel="Path loss (dB)",title="Log-distance model: fixed gains and n = 3")
    ax.legend();save(fig,"path_loss.png")

    fig,ax=plt.subplots(figsize=(7.1,4))
    xx=np.arange(4); w=.35
    ax.bar(xx-w/2,[r["distance_m"] for r in data["boundary"]],w,label="No reserve",color="#8eb3d4")
    ax.bar(xx+w/2,[r["coverage_m"] for r in data["modes"]],w,label="10 dB reserve",color="#087f77")
    ax.set_xticks(xx,list(NAMES.values())); ax.set(ylabel="Boundary distance (m)",title="Sensitivity boundary is not engineered coverage")
    ax.legend();save(fig,"coverage.png")

    fig,axs=plt.subplots(1,2,figsize=(8.3,3.7))
    labels=list(NAMES.values()); vals=data["fixed_rate"]
    for ax,key,label in [(axs[0],"bandwidth_mhz","Nominal bandwidth (MHz)"),(axs[1],"coverage_m","10 dB reserve range (m)")]:
        bars=ax.bar(labels,[r[key] for r in vals],color=list(COLORS.values()))
        ax.bar_label(bars,fmt="%.1f",padding=3,fontsize=9);ax.set_ylabel(label);ax.set_ylim(0,max(r[key] for r in vals)*1.17)
        ax.tick_params(axis="x",labelrotation=20)
    fig.suptitle("Same 40 Mbps uncoded bit rate; different bandwidth and coverage",fontweight="bold")
    save(fig,"fixed_rate_tradeoffs.png")

    fig,ax=plt.subplots(figsize=(7.6,4.6))
    for M in NAMES:
        rows=sorted([r for r in data["sweep"] if r["M"]==M],key=lambda r:r["distance_m"])
        d=np.array([r["distance_m"] for r in rows])
        y=np.array([r["ber_theory"] for r in rows])
        # Avoid extending lines down to subnormal values on a finite log axis.
        masked=np.ma.masked_where(y<1e-8,y)
        ax.plot(d,masked,"-",color=COLORS[M],label=NAMES[M]+" theory")
        pos=[r for r in rows if r["errors"]]
        z=[r for r in rows if not r["errors"]]
        ax.scatter([r["distance_m"] for r in pos],[r["ber"] for r in pos],s=30,facecolors="none",edgecolors=COLORS[M],marker="o",zorder=4)
        ax.scatter([r["distance_m"] for r in z],[r["upper"] for r in z],s=40,color=COLORS[M],marker="v",zorder=4)
    ax.axhline(.001,color="#333",linestyle="--",linewidth=1,label="BER target")
    ax.set(xlabel="Distance (m)",ylabel="Uncoded BER (log scale)",yscale="log",ylim=(1e-8,.3),
           title="Distance sweep: ○ simulated BER; ▾ zero-error upper bound")
    ax.legend(ncol=2,fontsize=8)
    save(fig,"ber_distance.png")

    fig,axs=plt.subplots(2,1,figsize=(7.8,6.0),sharex=True)
    tr=data["trace"];d=[a["distance_m"] for a in tr]
    axs[0].plot(d,[a["esn0_db"] for a in tr],color="#2563aa",label="Available Es/N0")
    for M in NAMES:
        axs[0].axhline(data["thresholds"]["0.001"][str(M)]+10,color=COLORS[M],linestyle=":",label=NAMES[M]+" + reserve")
    axs[0].set(ylabel="Es/N0 (dB)",ylim=(5,85));axs[0].legend(ncol=2,fontsize=8)
    # Exact continuous thresholds, not a discretized distance approximation.
    x=[1]+[r["coverage_m"] for r in reversed(data["modes"])]+[350]
    y=[60,40,20,10,0,0]
    axs[1].step(x,y,where="post",color="#087f77",linewidth=2.2)
    axs[1].set(xlabel="Distance (m)",ylabel="Raw PHY rate (Mbps)",ylim=(-3,65),xlim=(1,350))
    fig.suptitle("Adaptive policy: eligibility includes 10 dB reserve",fontweight="bold")
    save(fig,"adaptive_rate.png")

if __name__=="__main__": main()

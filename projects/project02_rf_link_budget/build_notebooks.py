"""Create nbformat v4 notebooks and optionally execute code cells in clean Python processes."""
import argparse
import base64
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import uuid

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
NBDIR=HERE/"notebooks"

SETUP='''from pathlib import Path
import sys
from dataclasses import replace
import numpy as np
import matplotlib.pyplot as plt

# Find the repository root from Jupyter's working directory.
cwd = Path.cwd().resolve()
root = next((p for p in [cwd, *cwd.parents]
             if (p / "shared_phy").is_dir()), None)
if root is None:
    raise RuntimeError("Open this notebook inside the extracted repository.")
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from projects.project02_rf_link_budget.rf_link import (
    RFConfig, NAMES, N0_DBM_HZ, dbm_to_w, w_to_dbm, eirp_dbm,
    link_state, fspl_db, path_loss_db, noise_floor_dbm,
    noise_density, evaluate, sensitivity_dbm, max_distance,
    compare_fixed_rate
)
from shared_phy.adaptation import calculate_thresholds

cfg = RFConfig()
th = calculate_thresholds(cfg.target_ber)
'''

def md(s):return {"cell_type":"markdown","id":uuid.uuid5(uuid.NAMESPACE_URL,s).hex[:12],"metadata":{},"source":s}
def code(s):return {"cell_type":"code","id":uuid.uuid5(uuid.NAMESPACE_URL,s).hex[:12],"metadata":{},"source":s,"execution_count":None,"outputs":[]}
def notebook(cells):
    return {"cells":cells,"metadata":{"kernelspec":{"display_name":"Python 3 (ipykernel)","language":"python","name":"python3"},"language_info":{"name":"python","version":"3.12.16","mimetype":"text/x-python","file_extension":".py","pygments_lexer":"ipython3","nbconvert_exporter":"python"}},"nbformat":4,"nbformat_minor":5}

def definitions():
    return {
    "01_rf_link_and_sensitivity.ipynb": notebook([
        md("""# 01 — RF link budget and receiver sensitivity
**Majid Moradikia · Wireless PHY Systems Engineering Lab**

**Question:** Can a realistic power and noise budget predict the minimum received power and range required by each uncoded modulation?

Reference: 2.4 GHz, 20 dBm conducted TX, +3 dBi antenna, 1 dB TX feeder, +1 dB net RX gain. Noise figure 5 dB at the receiver input after the feeder, 290 K source, 10 Mbaud, 20 MHz noise measurement bandwidth, path exponent 3, 1 m reference, target BER 0.001, reserve 10 dB.

Follow Sections 2.1–2.6 of the technical guide. All results are analytical; no channel fading or hardware measurements are modeled."""),
        code(SETUP),
        md("""## 1. Express physical power and path loss
$$P_{\\mathrm{W}}=10^{(P_{\\mathrm{dBm}}-30)/10},\\qquad PL(d)=PL(d_0)+10n\\log_{10}(d/d_0)$$
Conducted power in watts is distinct from EIRP. We fix gains and vary distance and frequency."""),
        code('''print(f"20 dBm = {dbm_to_w(20):.3f} W")
print(f"EIRP = {eirp_dbm(20,3,1):.2f} dBm")
print(f"Reference PL = {fspl_db(2.4e9,1):.3f} dB")
print(f"100 m PL = {path_loss_db(2.4e9,100,3):.3f} dB")
d = np.geomspace(1,350,160)
fig, ax = plt.subplots(figsize=(7,3.8))
for freq in [2.4,5,6]:
    ax.semilogx(d,[path_loss_db(freq*1e9,x,3) for x in d],label=f"{freq} GHz")
ax.set(xlabel="Distance (m)",ylabel="Path loss (dB)",title="Controlled frequency comparison (n = 3)")
ax.legend(); ax.grid(alpha=.25); fig.tight_layout(); plt.show()'''),
        md("""The same exponent produces equal log-distance slope and different frequency reference loss. This is not an RF survey. A higher frequency need not be worse after accounting for real antennas and interference.

## 2. Derive receiver noise and three SNR references
$N_0=k_BT_0F$ and $P_n=N_0B_n$. RF SNR uses measurement bandwidth; Es/N0 uses energy per symbol, and Eb/N0 divides by bits per symbol."""),
        code('''link = link_state(100,cfg)
print(f"Thermal density: {N0_DBM_HZ:.3f} dBm/Hz")
print(f"Effective density: {noise_density(5):.4e} W/Hz")
print(f"Received power: {link.pr_dbm:.3f} dBm")
print(f"Noise power: {link.noise_dbm:.3f} dBm")
print(f"RF SNR: {link.rf_snr_db:.3f} dB")
print(f"Es/N0: {link.esn0_db:.3f} dB")
print(f"16-QAM Eb/N0: {link.ebn0_db(16):.3f} dB")

wide = link_state(100,replace(cfg,noise_bandwidth_hz=40e6))
print(f"Doubling measurement BW: RF SNR change {wide.rf_snr_db-link.rf_snr_db:.3f} dB")
print(f"Es/N0 change {wide.esn0_db-link.esn0_db:.3f} dB")
assert np.isclose(wide.esn0_db,link.esn0_db)'''),
        md("""The last assertion checks reference conversion, not a claim that arbitrary narrow analog filters pass the waveform. Measurement bandwidth is an abstraction here; ideal matched filtering captures the entire signal.

## 3. Sensitivity and coverage
Invert the exact AWGN BER relationship from Project 1 for each $M$. Then compute $P_{\\mathrm{sens}}=N_0R_s\\gamma_{s,\\mathrm{req}}$ using linear units. Sensitivity does not include reserve; coverage does."""),
        code('''print(f"{'mode':<9}{'Es/N0 dB':>11}{'sens dBm':>11}{'raw dB':>10}{'resid dB':>11}{'range m':>11}")
for M in NAMES:
    a = evaluate(M,100,cfg,thresholds=th)
    print(f"{a['mode']:<9}{th[M]:>11.3f}{a['sensitivity_dbm']:>11.3f}{a['raw_margin_db']:>10.2f}{a['residual_margin_db']:>11.2f}{a['coverage_m']:>11.2f}")
fig, ax = plt.subplots(figsize=(7,3.8))
x = np.arange(4)
ax.bar(x-.17,[max_distance(M,replace(cfg,reserve_db=0),th) for M in NAMES],.34,label="No reserve")
ax.bar(x+.17,[max_distance(M,cfg,th) for M in NAMES],.34,label="10 dB reserve")
ax.set_xticks(x,list(NAMES.values())); ax.set(ylabel="Maximum modeled range (m)",title="Sensitivity boundary vs engineered coverage")
ax.legend(); ax.grid(axis="y",alpha=.2); fig.tight_layout(); plt.show()'''),
        md("""**Interpretation:** at 100 m, QPSK satisfies the 10 dB reserve with the largest eligible modulation order at fixed symbol rate. 16-QAM satisfies the nominal BER target but lacks reserve. Increasing EIRP, reducing NF, changing bandwidth/symbol rate, or changing modulation should be evaluated under the same constraints.

## 4. Check the coverage law
A +3 dB improvement multiplies range by $10^{3/(10n)}$. A coverage result of None would mean the 1 m reference point is already below the requirement."""),
        code('''base = max_distance(16,cfg,th)
higher_tx = max_distance(16,replace(cfg,eirp_dbm=25),th)
lower_nf = max_distance(16,replace(cfg,nf_db=2),th)
print(f"Baseline 16-QAM: {base:.2f} m")
print(f"+3 dB EIRP: {higher_tx:.2f} m; -3 dB NF: {lower_nf:.2f} m")
assert np.isclose(higher_tx,lower_nf)
assert np.isclose(higher_tx/base,10**(3/30))'''),
        md("""**Interview self-check:** Why does increasing noise measurement bandwidth decrease RF SNR without decreasing Es/N0 at fixed received power and symbol rate? Answer: integrated measurement noise changes, but symbol energy and effective noise spectral density do not under the ideal full-signal approximation.""")
    ]),
    "02_architecture_tradeoffs.ipynb": notebook([
        md("""# 02 — Architecture trade-offs: 40 Mbps at 100 m
**Majid Moradikia · Wireless PHY Systems Engineering Lab**

**Question:** Which modem architecture meets raw 40 Mbps, uncoded BER 0.001, 100 m, 10 dB reserve and maximum nominal bandwidth 25 MHz?

We hold 2.4 GHz, EIRP 22 dBm, NF 5 dB, net RX gain +1 dB, path exponent 3, source 290 K and roll-off 0.25 fixed except for explicit candidate changes. No application overhead, fading or hardware constraints are modeled. Work through Section 2.7."""),
        code(SETUP),
        md("""## 1. Same symbol rate, different raw data rates
$R_b=R_s\\log_2(M)$. With fixed symbol rate 10 Mbaud, each modulation changes raw bit rate and required signal quality."""),
        code('''for M in NAMES:
    row=evaluate(M,100,cfg,thresholds=th)
    print(f"{row['mode']:7} {row['rate_mbps']:5.1f} Mbps | range {row['coverage_m']:7.2f} m | margin {row['residual_margin_db']:6.2f} dB")'''),
        md("""## 2. Same *bit rate*, different symbol rates
At fixed 40 Mbps, $R_s=R_b/\\log_2(M)$ and nominal raised-cosine bandwidth is $(1+\\alpha)R_s$. BPSK and Gray-coded QPSK have identical ideal BER versus Eb/N0, so their fixed-rate sensitivity is identical. This comparison uses candidate-specific symbol rates, unlike the preceding cell. Noise measurement bandwidth is not an actual clipping passband."""),
        code('''rows = compare_fixed_rate(40,100,cfg,25e6)
for r in rows:
    print(f"{r['mode']:7} Rs={r['symbol_rate_mbaud']:5.2f} Mbaud | BW={r['bandwidth_mhz']:5.2f} MHz | residual={r['residual_margin_db']:6.2f} dB | feasible={r['feasible']}")
assert np.isclose(rows[0]["sensitivity_dbm"],rows[1]["sensitivity_dbm"])
assert not any(r["feasible"] for r in rows)
fig,axs=plt.subplots(1,2,figsize=(8,3.7))
labels=list(NAMES.values())
axs[0].bar(labels,[r["bandwidth_mhz"] for r in rows]); axs[0].axhline(25,ls="--",color="black",label="25 MHz limit")
axs[0].set(ylabel="Nominal bandwidth (MHz)"); axs[0].legend()
axs[1].bar(labels,[r["residual_margin_db"] for r in rows],color="#ad4452")
axs[1].axhline(0,color="black"); axs[1].set(ylabel="Residual margin (dB)")
for a in axs: a.tick_params(axis="x",labelrotation=20)
fig.suptitle("40 Mbps: no baseline candidate meets both requirements")
fig.tight_layout(); plt.show()'''),
        md("""## 3. Evaluate engineering levers
Do not change multiple parameters without identifying each. Increase EIRP, improve NF, or trade modulation for bandwidth. Feasibility checks both margin and nominal bandwidth."""),
        code('''alternatives=[
    ("16-QAM reference",16,cfg),
    ("+5 dB EIRP",16,replace(cfg,eirp_dbm=27)),
    ("-3 dB NF",16,replace(cfg,nf_db=2)),
    ("+2 EIRP, -3 NF",16,replace(cfg,eirp_dbm=24,nf_db=2)),
    ("QPSK 20 Mbaud",4,replace(cfg,symbol_rate=20e6)),
    ("QPSK 20 Mbaud, NF=4",4,replace(cfg,symbol_rate=20e6,nf_db=4))
]
for label,M,candidate in alternatives:
    r=evaluate(M,100,candidate,25e6)
    print(f"{label:24} EIRP={candidate.eirp_dbm:4.0f} dBm NF={candidate.nf_db:3.0f} dB BW={r['bandwidth_mhz']:4.1f} MHz residual={r['residual_margin_db']:6.2f} dB {r['feasible']}")
improved = replace(cfg,symbol_rate=20e6,nf_db=4)
assert evaluate(4,100,improved,25e6)["feasible"]
assert not evaluate(4,100,improved,20e6)["feasible"]'''),
        md("""## 4. Design-space view
Explore a continuous set of bit-rate goals. The upper curves for BPSK and QPSK coincide under ideal coherent AWGN. The 25 MHz nominal bandwidth constraint is not included in these *link-only* range curves; use the candidate feasibility test above to impose bandwidth."""),
        code('''rates=np.linspace(5,80,60)
fig,ax=plt.subplots(figsize=(7,4))
for M in NAMES:
    dist=[max_distance(M,replace(cfg,symbol_rate=r*1e6/np.log2(M)),th) for r in rates]
    ax.plot(rates,dist,label=NAMES[M],ls="--" if M==2 else "-")
ax.axvline(40,ls=":",color="gray");ax.axhline(100,ls=":",color="gray")
ax.set(xlabel="Raw PHY bit rate (Mbps)",ylabel="Link-only range (m)",title="Rate–range trade space (no bandwidth cap)")
ax.grid(alpha=.25);ax.legend();fig.tight_layout();plt.show()'''),
        md("""**Decision:** QPSK at 20 Mbaud with NF=4 dB provides a modeled 0.11 dB residual beyond the allocated 10 dB reserve without higher EIRP. It uses 25 MHz nominal bandwidth. A +5 dB EIRP 16-QAM architecture uses half that bandwidth but requires more TX RF power. Neither option is automatically optimal in a product: compare hardware cost, RF power/DC efficiency, linearity, availability of spectrum and field reliability. The small model residual demands measurement and uncertainty analysis before release.""")
    ]),
    "03_end_to_end_validation.ipynb": notebook([
        md("""# 03 — End-to-end RF and modem validation
**Majid Moradikia · Wireless PHY Systems Engineering Lab**

**Question:** Does a physical link-budget prediction agree with decoded-bit and reference-symbol metrics from the previously validated modem? And does policy selection reflect a deterministic reserve?

Reference: 2.4 GHz, 22 dBm EIRP, +1 dB net RX gain, n=3, NF=5 dB, T=290 K, 10 Mbaud, 20 MHz noise measurement BW, BER 0.001, reserve 10 dB. Ideal synchronization, known gain, independent AWGN and uncoded uniform bits. Every forced trial has 200,000 symbols and seed 2026; reuse intentionally pairs realizations across distances within each modulation; do not aggregate as independent cases."""),
        code(SETUP+'''
from projects.project02_rf_link_budget.end_to_end import (
    simulate, choose_mode, run_adaptive
)
'''),
        md("""## 1. Bridge physical energy and the normalized modem
$$E_{s,r}=P_r/R_s,\\qquad r_k=\\sqrt{E_{s,r}}x_k+w_k,\\qquad y_k=r_k/\\sqrt{E_{s,r}}$$
The effective complex noise variance is $N_0=k_BT_0F$ at the matched-filter output; after normalization it is $N_0/E_{s,r}$. Compare requested and generated noise in physical units."""),
        code('''link=link_state(100,cfg)
forced = [simulate(M,link) for M in NAMES]
print(f"Received symbol energy = {link.er:.5e} J")
print(f"Effective noise density = {link.n0:.5e} W/Hz")
print(f"{'mode':<9}{'errors':>8}{'bits':>12}{'observed':>15}{'theory':>15}{'EVM %':>9}")
for r in forced:
    obs=f"{r['ber']:.4e}" if r["errors"] else "0 observed"
    print(f"{r['mode']:<9}{r['errors']:>8}{r['n_bits']:>12}{obs:>15}{r['ber_theory']:>15.4e}{r['evm']:>9.4f}")
    assert np.isclose(r["n0_sim"]/link.n0,1,rtol=1e-12)
    assert abs(r["n0_emp"]/link.n0-1)<.02
print(f"Conservative zero-error upper bound: {forced[0]['upper']:.4e}")'''),
        md("""A zero measured error count only bounds BER; independent symbols are the sampling unit because bit errors within a QAM symbol may be correlated. A zero symbol error upper bound also upper-bounds BER. Compare the 64-QAM case with many errors rather than assuming a zero-error trial proves its tiny theoretical BER.

## 2. Validate the sensitivity boundary, not just favorable SNR
Set the engineering reserve to zero to find the distance with nominal target BER. Generate a separate forced-mode simulation at each boundary; validate predicted BER and EVM."""),
        code('''boundary=[]
for M in NAMES:
    d=max_distance(M,replace(cfg,reserve_db=0),th)
    r=simulate(M,link_state(d,cfg))
    boundary.append(r)
    assert np.isclose(r["ber_theory"],cfg.target_ber,rtol=1e-9)
    assert abs(r["ber"]-r["ber_theory"])<4*r["se"]
    assert abs(r["evm"]/r["evm_theory"]-1)<.02
    print(f"{r['mode']:7} d={d:7.2f} m | {r['errors']:4d} errors | BER={r['ber']:.7f} | EVM={r['evm']:.3f}%")
fig,ax=plt.subplots(figsize=(7,3.8))
x=np.arange(4)
ax.errorbar(x,[r["ber"]*1e3 for r in boundary],yerr=[1.96*r["se"]*1e3 for r in boundary],fmt="o",capsize=4,label="Simulation ± approx. 95%")
ax.axhline(1,ls="--",color="black",label="Target")
ax.set_xticks(x,list(NAMES.values()));ax.set(ylabel="BER (×10⁻³)",title="Sensitivity round-trip validation")
ax.legend();ax.grid(alpha=.25);fig.tight_layout();plt.show()'''),
        md("""The intervals use sample fractions of erroneous bits per independent symbol, not independent-bit binomial intervals. These are approximate at nonzero counts. The test compares against four estimated standard errors; it is a seeded model consistency check, not formal hardware conformance.

## 3. Adaptive policy
The reserve is only an eligibility test. Do not reduce the simulated signal by 10 dB to represent a reserve. Use zero raw rate and undefined BER/EVM when no mode is eligible."""),
        code('''for d in (20,50,100,120,150):
    s=link_state(d,cfg)
    M=choose_mode(s,cfg,th)
    rate=cfg.symbol_rate*np.log2(M)/1e6 if M else 0
    print(f"{d:3d} m | {NAMES.get(M,'Inactive'):8} | {rate:4.0f} Mbps")
active=run_adaptive(100,cfg)
inactive=run_adaptive(150,cfg)
assert active["M"]==4
assert inactive["M"]==0 and inactive["ber"] is None
print(f"100 m QPSK residual = {active['residual_margin_db']:.3f} dB")
print(f"150 m inactive BER = {inactive['ber']}")
edges=[1]+[max_distance(M,cfg,th) for M in reversed(NAMES)]+[350]
fig,ax=plt.subplots(figsize=(7,3.5))
ax.step(edges,[60,40,20,10,0,0],where="post")
ax.set(xlabel="Distance (m)",ylabel="Raw PHY rate (Mbps)",title="Adaptive policy with 10 dB reserve")
ax.grid(alpha=.25);fig.tight_layout();plt.show()'''),
        md("""**Takeaway:** at 100 m 16-QAM nominal BER is favorable, but the deterministic 10 dB reserve causes the policy to select QPSK. At 150 m the policy is inactive, not necessarily a physical outage. A real wireless system needs stochastic fading/interference, timing and channel estimation, coding/packet overhead and measured receiver characteristics to estimate field reliability.""")
    ])
    }

def execute(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    nb=json.loads(path.read_text())
    namespace={"__name__":"__main__"}
    count=0
    for cell in nb["cells"]:
        if cell["cell_type"]!="code": continue
        count+=1
        outputs=[]
        buf=io.StringIO()
        def flush():
            s=buf.getvalue()
            if s: outputs.append({"output_type":"stream","name":"stdout","text":s})
            buf.seek(0);buf.truncate(0)
        def show(*args,**kwargs):
            flush()
            for num in plt.get_fignums():
                img=io.BytesIO()
                plt.figure(num).savefig(img,format="png",dpi=120,bbox_inches="tight")
                outputs.append({"output_type":"display_data","metadata":{},"data":{
                    "image/png":base64.b64encode(img.getvalue()).decode(),
                    "text/plain":f"<Figure {num}>"}})
            plt.close("all")
        original=plt.show
        plt.show=show
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(cell["source"],f"{path.name}:cell{count}","exec"),namespace)
                if plt.get_fignums(): show()
            flush()
        finally:
            plt.show=original
        cell["execution_count"]=count
        cell["outputs"]=outputs
    path.write_text(json.dumps(nb,indent=1,ensure_ascii=False)+"\n")
    print(f"{path.name}: {count} code cells executed successfully")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--execute",action="store_true")
    p.add_argument("--single",type=Path,help=argparse.SUPPRESS)
    args=p.parse_args()
    if args.single:
        execute(args.single)
        return
    for name,nb in definitions().items():
        path=NBDIR/name
        path.write_text(json.dumps(nb,indent=1,ensure_ascii=False)+"\n")
        if args.execute:
            subprocess.run([sys.executable,str(Path(__file__).resolve()),"--single",str(path)],cwd=NBDIR,check=True)
if __name__=="__main__":main()

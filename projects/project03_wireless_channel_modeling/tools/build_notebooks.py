"""Build source notebooks (no downloads) and execute ordinary Python cells in isolated namespaces."""
import base64, contextlib, io, json, os, pathlib, sys, traceback
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=pathlib.Path(__file__).resolve().parents[1]
os.chdir(ROOT);sys.path.insert(0,str(ROOT))
plt.rcParams.update({"figure.dpi":115,"axes.grid":True,"grid.alpha":.18,"font.size":10,"axes.spines.top":False,"axes.spines.right":False})
C="#137e76";B="#316ca5";O="#b57425";R="#9d4052"
def md(s):return {"cell_type":"markdown","metadata":{},"source":s.strip().splitlines(keepends=True)}
def code(s):return {"cell_type":"code","metadata":{},"execution_count":None,"outputs":[],"source":s.strip().splitlines(keepends=True)}
intro=code("""from pathlib import Path
import sys
root = Path.cwd()
if not (root / "src").is_dir():
    root = root.parent
assert (root / "src").is_dir(), "Run from the project root or notebooks directory."
sys.path.insert(0, str(root))
import numpy as np
import matplotlib.pyplot as plt
from src.link_budget import budget, margin_db
from src.channel import DELAYS_NS, POWERS
np.set_printoptions(precision=5, suppress=True)
colors = ["#137e76", "#316ca5", "#b57425", "#9d4052"]""")
books=[]
def add(name,cells):
    books.append((name,[cells[0],intro]+cells[1:]))
add("01_multipath_cir_cfr",[
md(r"""# 3.1 — Multipath propagation: CIR and CFR

**Engineering question:** Why can the received power differ across frequency even at a fixed distance?

Project 2 established a median RF link budget. This project separates the propagation channel from that budget. We start with a two-path, time-invariant equivalent complex baseband channel. This is a deliberately unnormalized illustrative example; stochastic fading is normalized later. The common physical reference is 2.4 GHz; baseband frequency below is an offset from the carrier. Carrier propagation phase is included in the complex tap coefficient, not applied a second time.

## Channel impulse response

The received sample contains delayed copies of the transmitted signal. The continuous-time impulse response and frequency response are Fourier-transform pairs.

$$
h(t)=\sum_{\ell=0}^{L-1} a_\ell\delta(t-\tau_\ell),\qquad H(f)=\sum_{\ell=0}^{L-1} a_\ell e^{-j2\pi f\tau_\ell}.
$$

The tap coefficients are complex amplitudes; power gain is squared magnitude. The two-path example has amplitudes 1 and 0.5, excess delay 100 ns, and zero relative phase at the reference frequency.

$$
H(f)=1+0.5e^{-j2\pi f(100\ \mathrm{ns})}.
$$

At 20 MHz sampling, the delayed path lands two samples after the first. The discrete channel is [1, 0, 0.5]. A 10 MHz change of baseband frequency rotates the delayed path by a full cycle."""),
code("""from src.channel import cfr
fs=20e6
delays=np.array([0,100e-9])
taps=np.array([1,.5])
f=np.linspace(-10e6,10e6,1001)
H=cfr(f,delays,taps)
g_db=20*np.log10(np.abs(H))
print(f"Delay samples: {delays*fs}")
print(f"Maximum gain: {g_db.max():.3f} dB; minimum gain: {g_db.min():.3f} dB")
fig,ax=plt.subplots(1,2,figsize=(10,3.2))
ax[0].stem(delays*1e9,taps,basefmt=" ")
ax[0].set(xlabel="Excess delay (ns)",ylabel="Tap amplitude",title="Two-path CIR")
ax[1].plot(f/1e6,g_db,color=colors[0])
ax[1].set(xlabel="Baseband frequency (MHz)",ylabel="Power gain (dB)",title="Channel frequency response")
fig.tight_layout()
plt.show()"""),
md(r"""## Validate, interpret, decide

Constructive addition gives a magnitude of 1.5 at zero offset; destructive addition gives 0.5 at 5 MHz. The gain ripple is therefore 10 MHz periodic. An average received-power estimate does not reveal a spectral notch. A narrowband signal centered on a notch can fail even if another frequency works.

A channel model expresses relative amplitudes. The example's total tap power is 1.25 and is not used as an extra free link-budget gain in later normalized simulations."""),
code("""x=np.array([1+1j,1-1j,-1+1j])
y=np.convolve(x,[1,0,.5])
print("Input:",x);print("Output:",y)
np.testing.assert_allclose(np.abs(cfr([0,5e6],delays,taps)),[1.5,.5])
assert len(y)==len(x)+2
print("Verified exact two-path response and convolution length.")"""),
md("""## Interview checkpoint
- **Why does a reflected path create frequency selectivity?** Its delay produces a frequency-dependent phase rotation relative to the direct path.
- **Does a path delay determine its complex coefficient?** No. The coefficient includes propagation loss and phase, while delay sets phase slope over frequency.
- **What causes inter-symbol interference (ISI)?** Delayed copies overlap adjacent symbols when the delay is significant relative to the symbol duration.
- **Try it:** replace the echo amplitude 0.5 by 0.9. Predict the minimum gain before re-running the frequency-response calculation. Next: quantify delay spread from a power delay profile.""")
])
add("02_power_delay_profile",[
md(r"""# 3.2 — Power delay profile (PDP) and RMS delay spread

**Engineering question:** How do we characterize a multipath environment without listing every instantaneous complex tap?

A PDP is expected power versus excess delay: it does not specify instantaneous path phase. Here the excess delays are 0, 100 and 300 ns; relative powers are 1, 0.5 and 0.25. Normalize their sum for statistical modeling. The normalized powers are 4/7, 2/7 and 1/7.

$$
p_\ell=\frac{P_\ell}{\sum_i P_i},\quad \bar\tau=\sum_\ell p_\ell\tau_\ell,\quad \sigma_\tau=\sqrt{\sum_\ell p_\ell(\tau_\ell-\bar\tau)^2}.
$$

Mean excess delay is a delay-weighted average; RMS delay spread measures dispersion about that mean. Maximum excess delay is the span from the earliest to latest nonzero-power path, not the RMS value. In measured PDPs the selected noise threshold matters.

At the common 10 Mbaud symbol rate, symbol duration is 100 ns. Compare the path delays to that symbol duration."""),
code("""from src.channel import pdp_stats
tau=DELAYS_NS*1e-9
p=POWERS
mean,rms,span=pdp_stats(tau,p)
print("Normalized powers:",p,"sum:",p.sum())
print(f"Mean {mean*1e9:.3f} ns, RMS {rms*1e9:.3f} ns, span {span*1e9:.3f} ns")
fig,ax=plt.subplots(figsize=(7,3.4))
ax.stem(DELAYS_NS,p,basefmt=" ")
ax.axvline(mean*1e9,color=colors[2],ls="--",label="Mean excess delay")
ax.set(xlabel="Excess delay (ns)",ylabel="Normalized path power",ylim=(0,.65),title="Reference PDP")
ax.legend();fig.tight_layout();plt.show()"""),
md(r"""## Design interpretation

RMS spread characterizes channel frequency selectivity statistically; the maximum delay is relevant to finite guard coverage. Neither alone specifies an exact BER. For a fixed PDP, changing the phase of a path leaves the PDP unchanged but changes the instantaneous frequency response.

$$
T_s=1/R_s=100\ \mathrm{ns}.
$$"""),
code("""print("Delay, in symbol periods:",DELAYS_NS/100)
for last in [0.01,0.25,1.0]:
    power=np.array([1,.5,last])
    print(f"Late-path relative power={last:4.2f}: RMS delay = {pdp_stats(tau,power)[1]*1e9:6.2f} ns")
np.testing.assert_allclose(pdp_stats(tau+1e-6,p)[1],rms)
print("Verified: adding a common time delay leaves RMS spread unchanged.")"""),
md("""## Interview checkpoint
- **Why use RMS rather than maximum delay?** RMS weights delay by path power; maximum delay describes support and can be dominated by a weak late path.
- **Does a PDP tell us the phase of each multipath component?** No; it is power versus delay.
- **Can two different PDPs have the same RMS spread?** Yes, and their frequency correlation can differ.
- **Try it:** vary the delayed path power and predict whether the RMS spread increases. Next: convert PDP into frequency correlation.""")
])
add("03_coherence_bandwidth",[
md(r"""# 3.3 — Coherence bandwidth and frequency selectivity

**Engineering question:** When can a signal be approximated as experiencing one complex channel coefficient?

For uncorrelated, zero-mean complex multipath taps with normalized expected powers, the normalized frequency correlation is the Fourier transform of the PDP.

$$
\rho_H(\Delta f)=\mathbb E[H(f+\Delta f)H^*(f)]=\sum_\ell p_\ell e^{-j2\pi\Delta f\tau_\ell}.
$$

The denominator is one because the mean channel power is normalized. Coherence bandwidth is defined here by the first positive crossing of the correlation magnitude. We report both 0.9 and 0.5 thresholds; textbook estimates such as 1/(5 RMS delay spread) depend on convention and are not exact for arbitrary PDPs.

A narrow occupied band compared with coherence bandwidth generally supports a flat-channel model. A wide signal requires a frequency-selective model. Frequency correlation is an ensemble statistic, not the magnitude of a single CFR."""),
code("""from src.channel import freq_corr, coherence_bw, cfr
f=np.linspace(0,20e6,1001)
rho=freq_corr(f)
b90=coherence_bw(.9);b50=coherence_bw(.5)
print(f"First crossing at |rho|=.9: {b90/1e6:.4f} MHz")
print(f"First crossing at |rho|=.5: {b50/1e6:.4f} MHz")
fig,ax=plt.subplots(figsize=(7,3.4))
ax.plot(f/1e6,np.abs(rho),color=colors[0],label="PDP-derived correlation")
for th,b,c in [(.9,b90,colors[2]),(.5,b50,colors[1])]:
    ax.axhline(th,color=c,ls="--",alpha=.7);ax.axvline(b/1e6,color=c,ls=":")
    ax.scatter(b/1e6,th,color=c,zorder=3)
ax.set(xlabel="Frequency separation (MHz)",ylabel="Correlation magnitude",ylim=(0,1.05))
ax.legend();fig.tight_layout();plt.show()"""),
md("""## One instantaneous frequency response, versus a statistical correlation

For illustration, fix the normalized tap phases at zero and examine frequency response across symmetric signal bands. This selected realization is not the ensemble-average channel response. Then estimate correlation using many independent complex Gaussian tap sets."""),
code("""for bw in [.2,1,20]:
    ff=np.linspace(-bw*5e5,bw*5e5,10001)
    v=20*np.log10(np.maximum(np.abs(cfr(ff,DELAYS_NS*1e-9,np.sqrt(POWERS))),1e-15))
    print(f"{bw:g} MHz: selected-CFR gain variation {np.ptp(v):.3f} dB")
rng=np.random.default_rng(2026)
h=(rng.standard_normal((40000,3))+1j*rng.standard_normal((40000,3)))*np.sqrt(POWERS/2)
sep=np.linspace(0,10e6,41)
H=h@np.exp(-2j*np.pi*DELAYS_NS[:,None]*1e-9*sep)
est=np.mean(H*np.conj(H[:,0,None]),axis=0)/np.mean(np.abs(H[:,0])**2)
rmse=np.sqrt(np.mean(np.abs(est-freq_corr(sep))**2))
print(f"Complex correlation RMSE: {rmse:.4f}")
fig,ax=plt.subplots(figsize=(7,3.4))
ax.plot(sep/1e6,abs(freq_corr(sep)),label="Theory",color=colors[0])
ax.scatter(sep/1e6,abs(est),s=12,facecolors="none",edgecolors=colors[1],label="Monte Carlo")
ax.set(xlabel="Frequency separation (MHz)",ylabel="Correlation magnitude");ax.legend();fig.tight_layout();plt.show()"""),
md("""## Interview checkpoint
- **Is coherence bandwidth equal to occupied bandwidth?** No; the former is a propagation property, the latter a signal-design parameter.
- **Why is a wideband channel not one scalar?** Different frequencies can experience different complex gains.
- **Does a CP eliminate all channel effects?** No; a suitable cyclic prefix enables per-subcarrier equalization in OFDM, but not removal of noise or deep spectral fades.
- **Try it:** change the PDP delay scale by two. What happens to the coherence bandwidth? Next: large-scale shadowing.""")
])
add("04_shadowing",[
md(r"""# 3.4 — Large-scale fading and log-normal shadowing

**Engineering question:** How much margin is needed to meet a coverage probability rather than only a median link budget?

At 100 m, the reference Project 2 QPSK link uses EIRP 22 dBm, net receive gain 1 dB, 2.4 GHz, path exponent 3, 290 K, NF 5 dB, 20 MHz measurement bandwidth and 10 Mbaud. The raw margin excludes any extra design reserve; explicit stochastic shadowing replaces that simplified reserve for this experiment.

$$
P_r(d)=\bar P_r(d)+X_\sigma,\qquad X_\sigma\sim\mathcal N(0,\sigma^2).
$$

A Gaussian dB variation corresponds to a log-normal **power** gain in linear units, and the dBm reference is the median linear power, not the arithmetic mean. Use the power multiplier $10^{X_\sigma/10}$ or amplitude multiplier $10^{X_\sigma/20}$.

For raw margin $M$, the probability of crossing the ideal receiver threshold is

$$
P_{\mathrm{out,sh}}=\Phi(-M/\sigma),\qquad M_{\mathrm{req}}=\sigma\Phi^{-1}(A),
$$

where availability $A=1-P_{\mathrm{out,sh}}$. Shadowing is simulated independently across drops; this is not a spatial trace. A spatial model could correlate shadowing with distance; we do not claim measured calibration."""),
code("""from src.metrics import shadow_outage
from scipy.stats import norm
b=budget(100); M=margin_db()
print(b)
print(f"Raw QPSK margin {M:.4f} dB")
rng=np.random.default_rng(2026)
X=6*rng.standard_normal(200000)
received=b["pr_dbm"]+X
sensitivity=b["pr_dbm"]-M
out=np.mean(received<sensitivity)
print(f"Shadow mean {received.mean():.4f} dBm, std {received.std():.4f} dB")
print(f"Outage: {np.count_nonzero(received<sensitivity)}/{len(received)} = {100*out:.4f}%; theory {100*shadow_outage(M,6):.4f}%")
fig,ax=plt.subplots(figsize=(7,3.4))
xx=np.linspace(received.min(),received.max(),400)
ax.hist(received,bins=85,density=True,color=colors[1],alpha=.35,label="Monte Carlo")
ax.plot(xx,norm.pdf(xx,b["pr_dbm"],6),color=colors[0],label="Analytical density")
ax.axvline(sensitivity,color=colors[2],ls="--",label="Sensitivity threshold")
ax.set(xlabel="Received power (dBm)",ylabel="Density (1/dB)");ax.legend();fig.tight_layout();plt.show()"""),
code("""for A in [.90,.95,.99]:
    required=6*norm.ppf(A)
    max_d=100*10**((M-required)/30)
    print(f"{100*A:.0f}% availability: required margin={required:.2f} dB, predicted range={max_d:.2f} m")
d=np.linspace(20,250,250)
fig,ax=plt.subplots(figsize=(7,3.3))
for sigma,c in zip([3,6,9],colors):
    ax.plot(d,100*norm.cdf(-(M-30*np.log10(d/100))/sigma),label=f"{sigma} dB",color=c)
ax.set(xlabel="Distance (m)",ylabel="Shadow-only outage (%)");ax.legend(title="Shadow sigma");fig.tight_layout();plt.show()"""),
md("""## Interview checkpoint
- **Why is the dBm mean a median in linear power?** A symmetric Gaussian in log power maps nonlinearly to positive, skewed power.
- **Do shadowing and path loss refer to the same phenomenon?** Path loss gives the median trend with distance; shadowing represents large-scale variation around it.
- **Is violation of a 10 dB reserve an actual BER outage?** No. Outage here crosses sensitivity. A reserve violation crosses sensitivity plus reserve.
- **Try it:** compare required 99% availability margin at sigma 3 and 9 dB. Next: small-scale channel gains.""")
])
add("05_small_scale_fading",[
md(r"""# 3.5 — Rayleigh, Rician and Nakagami small-scale fading

**Engineering question:** How can equal average power produce different reliability?

The normalized narrowband channel multiplies the transmitted symbol and has unit mean power; this avoids counting propagation loss twice.

$$
y=h x+w,\qquad \mathbb E[|h|^2]=1,\quad G=|h|^2.
$$

**Rayleigh:** diffuse scattering with no deterministic dominant component. Draw independent standard Gaussian in-phase and quadrature components and divide by square root of 2. The resulting envelope density and power CDF are

$$
f_R(r)=2r e^{-r^2},\quad F_G(g)=1-e^{-g},\qquad r,g\geq0.
$$

**Rician:** a deterministic dominant component plus diffuse scattering. K is the dominant-to-diffuse power ratio in linear units; 0 dB means K=1, not Rayleigh. The complex Gaussian component below has unit mean power.

$$
h=\sqrt{\frac{K}{1+K}}e^{j\phi_0}+\sqrt{\frac{1}{1+K}}g,\quad g\sim\mathcal{CN}(0,1).
$$

Rician gain CDF is the noncentral chi-square CDF at $2(1+K)G$, with two degrees of freedom and noncentrality $2K$. At K=0 (linear), the envelope is Rayleigh.

**Nakagami:** a flexible envelope model, not a specular-plus-diffuse physical decomposition. Its power gain has shape m and scale 1/m. Phase is not specified by the envelope model; uniform phase is an explicit assumption here.

$$
G\sim\mathrm{Gamma}(m,1/m),\quad m\geq\tfrac12,\qquad \operatorname{Var}(G)=1/m.
$$

Rayleigh power variance is 1. Rician variance is (1+2K)/(1+K)^2. Nakagami m=1 has Rayleigh envelope. All models use unit expected power."""),
code("""from src.fading import generate_fading,gain_cdf
rng=np.random.default_rng(2026)
N=200000
models=["rayleigh","rician","nakagami"]
# Separate independent draws; same ordering as approved comparison.
channels={name:generate_fading(name,N,rng) for name in models}
threshold=10**(-margin_db()/10)
f=np.linspace(-25,8,350);g=10**(f/10)
fig,ax=plt.subplots(figsize=(7,3.6))
for name,c in zip(models,colors):
    power=abs(channels[name])**2
    count=np.count_nonzero(power<threshold)
    print(f"{name}: mean={power.mean():.5f}, var={power.var():.5f}, outages {count}/{N} = {100*count/N:.4f}%, theory={100*gain_cdf(threshold,name):.4f}%")
    ax.plot(f,gain_cdf(g,name),color=c,label=name)
    assert abs(power.mean()-1)<.02
ax.axvline(10*np.log10(threshold),color="#555555",ls="--",label="Reference QPSK threshold")
ax.set(xlabel="Power gain (dB)",ylabel="CDF",ylim=(0,1));ax.legend();fig.tight_layout();plt.show()"""),
md(r"""## SNR outage and design implications

When local mean SNR is fixed, instantaneous SNR equals local mean SNR times normalized gain. For Rayleigh:

$$
P_{\mathrm{out}}=1-\exp(-\gamma_{\mathrm{th}}/\bar\gamma).
$$

At 100 m with shadowing fixed at its median, QPSK threshold is 12.123 dB below the nominal SNR. Rayleigh requires nearly 20 dB margin for 99% instantaneous SNR availability. It is not valid to add these outage probabilities to independent shadow-only outage; condition on shadowing first, as in 3.8."""),
code("""for name in models:
    print(name, "P(gain < -10 dB) =", f"{gain_cdf(.1,name):.5f}")
print("Rayleigh margin for 99%:",-10*np.log10(-np.log(.99)))
grid=np.logspace(-4,1,41)
np.testing.assert_allclose(gain_cdf(grid,"rayleigh"),gain_cdf(grid,"rician",K_db=-np.inf))
np.testing.assert_allclose(gain_cdf(grid,"rayleigh"),gain_cdf(grid,"nakagami",m=1))
print("Verified limiting CDFs.")"""),
md("""## Interview checkpoint
- **AWGN versus fading?** AWGN adds noise; fading multiplies the complex signal.
- **Rayleigh versus Rician?** Rician has a dominant deterministic component; Rayleigh is the zero-dominant limit.
- **Why normalize?** Separate average path loss/shadowing power from random small-scale gain.
- **Try it:** increase K or m and check the probability of a deep fade. Next: give channel coefficients a time structure.""")
])
add("06_doppler_coherence_time",[
md(r"""# 3.6 — Doppler, coherence time and channel aging

**Engineering question:** How long can the receiver trust a previous channel estimate?

Motion changes path phases. The Doppler shift of one path has magnitude up to velocity divided by wavelength. With the angle convention chosen so zero angle corresponds to positive shift:

$$
f_D=(v f_c/c)\cos\theta,\qquad f_{\max}=v f_c/c.
$$

Use c approximately 3e8 m/s for this demonstration. Isotropic arrival directions generate shifts from minus to plus maximum Doppler (full spectral support width 2 maximum Doppler); a single path can have shift but no spread. CFO is a common frequency offset, not multipath Doppler spread.

For the classical diffuse Clarke isotropic model, the normalized complex temporal correlation and ideal Doppler power spectrum are

$$
\rho_h(\Delta t)=J_0(2\pi f_{\max}\Delta t),\qquad S_h(f)=\frac{1}{\pi f_{\max}\sqrt{1-(f/f_{\max})^2}},\quad |f|<f_{\max}.
$$

The spectrum is zero outside that interval. Complex correlation may be negative. Coherence time here is the first positive crossing of correlation magnitude 0.9 or 0.5; numerical factors are 0.10196 and 0.24210 divided by maximum Doppler. The widely used 0.423/fmax approximation follows a different convention."""),
code("""from src.fading import doppler_max,time_corr,temporal_fading
from scipy.optimize import brentq
from scipy.special import j0
for fc in [2.4e9,5e9,6e9]:
    fd=doppler_max(fc,15)
    t90=brentq(lambda z:j0(z)-.9,0,2.4)/(2*np.pi*fd)
    t50=brentq(lambda z:j0(z)-.5,0,2.4)/(2*np.pi*fd)
    print(f"{fc/1e9:g} GHz: fd={fd:.1f} Hz; Tc(.9)={1e3*t90:.3f} ms, Tc(.5)={1e3*t50:.3f} ms")
t=np.arange(81)*.00025
h=temporal_fading(t,n_realizations=8192)
est=np.mean(h*np.conj(h[:,0,None]),axis=0)/np.mean(abs(h[:,0])**2)
theory=time_corr(t)
print(f"Mean channel power={np.mean(abs(h)**2):.6f}; complex correlation RMSE={np.sqrt(np.mean(abs(est-theory)**2)):.6f}")
fig,ax=plt.subplots(1,2,figsize=(10,3.4))
ax[0].plot(t*1e3,10*np.log10(np.maximum(np.abs(h[0])**2,1e-12)),color=colors[0])
ax[0].set(xlabel="Time (ms)",ylabel="Gain (dB)",title="One realization")
ax[1].plot(t*1e3,theory,color=colors[1],label="Theory")
ax[1].scatter(t[::4]*1e3,est.real[::4],s=15,facecolors="none",edgecolors=colors[0],label="Monte Carlo (real)")
ax[1].set(xlabel="Separation (ms)",ylabel="Signed correlation");ax[1].legend()
fig.tight_layout();plt.show()"""),
md(r"""## From correlation to CSI aging

The channel generator sums a finite set of Doppler tones with independent complex Gaussian weights normalized by square root of number of paths. The approximation is validated over the tested 20 ms interval. The receiver has ideal CSI at an earlier instant. For unit-power channel:

$$
\mathrm{NMSE}_{\mathrm{stale}}=2(1-\mathrm{Re}\{\rho\}),\qquad
\mathrm{NMSE}_{\mathrm{pred}}=1-|\rho|^2.
$$

The second result assumes one-observation MMSE prediction with known correlation and perfect initial measurement. This is channel-estimation mismatch, not symbol EVM or BER. For pilot spacing, the performance threshold depends on the receiver tracking/interpolation strategy. At 10 Mbaud the signal spans many symbols within even a sub-millisecond coherence interval."""),
code("""age=np.linspace(0,3e-3,151);rho=time_corr(age)
fig,ax=plt.subplots(figsize=(7,3.4))
ax.plot(age*1e3,2*(1-rho),label="Reuse old estimate",color=colors[2])
ax.plot(age*1e3,1-rho**2,label="One-observation prediction",color=colors[0])
ax.set(xlabel="CSI age (ms)",ylabel="Channel NMSE");ax.legend();fig.tight_layout();plt.show()
print("At 1 ms: rho =",time_corr(.001),"stale NMSE =",2*(1-time_corr(.001)))"""),
md("""## Interview checkpoint
- **Coherence time vs bandwidth?** Time correlation is controlled by Doppler; frequency correlation by delay spread.
- **What happens to Doppler if carrier doubles at constant speed?** It doubles; the defined coherence times halve.
- **Does motion change the marginal Rayleigh distribution here?** No; it changes temporal correlation.
- **Try it:** calculate 90% coherence time at 30 m/s and 6 GHz. Would 1 ms old CSI be reliable? Next: translate channel statistics into modem errors.""")
])
add("07_ber_outage_diversity",[
md(r"""# 3.7 — BER, outage and fading mitigation

**Engineering question:** What receiver technique improves reliability when average SNR is unchanged?

For coherent BPSK or Gray-coded QPSK with independent equal-variance receiver noise and perfect current CSI, the AWGN conditional BER and Rayleigh average BER are

$$
P_b(\gamma_b)=Q(\sqrt{2\gamma_b}),\quad \bar P_{b,R}=\tfrac12\left(1-\sqrt{\frac{\bar\gamma_b}{1+\bar\gamma_b}}\right).
$$

Outage measures threshold violations, not average BER or packet error rate. The MRC receiver uses conjugate channel weights; SC selects the highest SNR branch; EGC corrects phase and equally weights magnitudes.

$$
\gamma_{SC}=\max_i\gamma_i,\quad \gamma_{EGC}=\frac{(\sum_i\sqrt{\gamma_i})^2}{L},\quad \gamma_{MRC}=\sum_i\gamma_i.
$$

For controlled comparison, keep the total available average branch SNR fixed (branch average = total/L). This isolates diversity gain from the average-power gain a real extra antenna may provide. SC discards branches; MRC preserves the full sum. Under independent Rayleigh branches, MRC has diversity order L (asymptotic slope). With QPSK unit symbol energy, complex noise variance = 1/(2 Eb/N0)."""),
code("""from src.simulator import diversity_once
from src.metrics import ber_awgn,ber_rayleigh,ber_sc,ber_mrc,zero_error_upper
N=1_000_000;rng=np.random.default_rng(2026)
snrs=np.array([0,5,10,15,20]);counts=[]
for s in snrs:
    e=diversity_once(s,N,rng);counts.append(e)
    print(f"{s:2d} dB:",{k:f"{v}/{2*N}" for k,v in e.items()})
f=np.linspace(0,25,151);g=10**(f/10)
fig,ax=plt.subplots(figsize=(8,4.5))
models={"AWGN":ber_awgn,"Rayleigh":ber_rayleigh,"SC":lambda q:ber_sc(q,2),"MRC":lambda q:ber_mrc(q,2)}
for (name,fun),c in zip(models.items(),colors):
    curve=np.array([fun(q) for q in g])
    ax.semilogy(f,curve,color=c,label=name+" theory")
    ct=np.array([r[name] for r in counts])
    mask=ct>0
    ax.semilogy(snrs[mask],ct[mask]/(2*N),"o",mfc="none",mec=c,ls="none",label="MC (nonzero errors)" if name=="AWGN" else None)
    # Only independent AWGN zero-error upper bounds, marked distinctly.
    if name=="AWGN":
        ax.semilogy(snrs[~mask],np.full((~mask).sum(),zero_error_upper(2*N)),"v",color=c,ls="none",label="AWGN zero-error 95% upper bound")
ax.set(xlabel="Total available average Eb/N0 (dB)",ylabel="BER",ylim=(1e-7,.4))
ax.legend(fontsize=8);fig.tight_layout();plt.show()
print("AWGN zero-error bound:",zero_error_upper(2*N))
print("EGC results are reported in the console only; the plotted comparisons have analytical benchmarks.")"""),
md(r"""## Outage, duration and packet errors

For threshold ratio r = required bit SNR / total nominal mean bit SNR:

$$
P_{\mathrm{out,SC}}=(1-e^{-Lr})^L,\qquad P_{\mathrm{out,MRC}}=1-e^{-Lr}\sum_{k=0}^{L-1}\frac{(Lr)^k}{k!}.
$$

For ideal Clarke Rayleigh fading, downward level crossing rate and average fade duration are

$$
N_F(r)=\sqrt{2\pi}f_{\max}\sqrt r e^{-r},\qquad T_F=P_{\mathrm{out}}/N_F.
$$

A slow fade lasts longer at the same marginal outage. For a 200-bit uncoded BPSK packet, independent fading per bit produces packet failure probability $1-(1-\bar P_b)^{N_b}$; block-shared fading gives $1-\mathbb E[(1-P_b(G))^{N_b}]$. Error independence cannot be assumed for an actual packet just from average BER."""),
code("""from src.metrics import outage_mrc,outage_sc,fade_duration
from scipy.special import erfc
r=10**(-margin_db()/10)
print("100 m, without shadowing:")
for L in [1,2,3,4]:
    print(f"L={L} MRC outage {100*outage_mrc(r,L):.5f}%")
print("2 branch SC outage",100*outage_sc(r,2))
for v in [1.5,15,30]:
    print(f"v={v}: average fade duration {1e3*fade_duration(r,8*v):.3f} ms")
rng=np.random.default_rng(2026);n=200;N=200000;g=100
iid=rng.binomial(n,ber_rayleigh(g),N)
block=rng.binomial(n,.5*erfc(np.sqrt(g*rng.exponential(size=N))))
for name,e in [("independent",iid),("block-shared",block)]:
    print(f"{name}: BER={e.sum()/(N*n):.6f}, PER={(e>0).mean():.5f}, errors/failed packet={e[e>0].mean():.2f}")"""),
md("""## Interview checkpoint
- **SC vs MRC?** SC discards branches; MRC coherently weights all branches and maximizes output SNR in white independent equal-variance noise.
- **Does adding antennas guarantee independent fades?** No; correlation and hardware loss can reduce practical diversity.
- **Why don't identical BERs imply identical packet errors?** Correlated/clustered bit errors change the error-count distribution.
- **Try it:** compare 1, 2 and 4 branch MRC at the same total average SNR. Next: apply all components to a single reference link.""")
])
add("08_end_to_end_simulator",[
md(r"""# 3.8 — End-to-end wireless channel simulator

**Engineering question:** Why does the reference 100 m link fail, and which intervention addresses the reason?

We separate three modeling modes rather than use one unnecessarily complex engine: independent flat-channel drops for statistical coverage; finite single-carrier convolution blocks for ISI/equalization; two-time correlated snapshots for CSI aging. These use the same RF operating point but intentionally isolate impairments. This is an uncoded, ideal-synchronization educational baseband simulator, not a complete Wi-Fi/cellular modem.

Median RF budget: 2.4 GHz, EIRP 22 dBm, net RX gain 1 dB, exponent 3, 290 K and NF 5 dB, 20 MHz measurement BW, 10 Mbaud QPSK. The reference 100 m threshold is ideal uncoded BER 1e−3; extra fixed 10 dB reserve is omitted when explicit fading is enabled.

$$
N_{0,\mathrm{eff}}=k_BT_0F,\qquad \bar\gamma_s=\frac{\bar P_r}{R_sN_{0,\mathrm{eff}}},\qquad \bar\gamma_b=\bar\gamma_s/2.
$$

All power quantities inside the ratio are linear. Signal SNR in bandwidth B differs from matched-filter symbol SNR by factor B/Rs. Normalized complex noise variance is inverse nominal symbol SNR.

$$
y_k=10^{X_\sigma/20}h_kx_k+w_k,\quad
w_k\sim\mathcal{CN}(0,1/\bar\gamma_s),\qquad
\gamma_{b,k}=\bar\gamma_b10^{X_\sigma/10}|h_k|^2 .
$$

A complex gain uses amplitude scaling, not the dB power ratio. The following experiment uses 20,000 independent drops, 128 symbols per drop; each drop has one channel/shadow sample. It is an ensemble, not a continuous time trajectory. Current channel is perfectly known for coherent detection. BER uncertainty is computed across drops, not independent bits. Median per-drop EVM after equalization describes a typical drop; global ideal Rayleigh zero-forcing EVM second moment can diverge."""),
code("""from src.simulator import flat,selective,aging
from src.metrics import combined_outage,combined_ber,aging_ber,zero_error_upper
from scipy.optimize import brentq
import json
b=budget();M=margin_db();gb=10**(b["ebn0_db"]/10)
print("Link budget:",b)
print(f"Raw margin: {M:.4f} dB")
scenarios=[("none",0),("none",6),("rayleigh",0),("rayleigh",6),("rician",6),("nakagami",6)]
labels=["AWGN","Shadow only","Rayleigh","Rayleigh + shadow","Rician + shadow","Nakagami + shadow"]
rows=[]
for label,(model,sigma) in zip(labels,scenarios):
    r=flat(model=model,sigma=sigma)
    p=combined_outage(M,sigma,model);pb=combined_ber(gb,sigma,model)
    row=dict(name=label,**r,theory_outage=p,theory_BER=pb)
    rows.append(row)
    print(f"{label:18s} errors={r['errors']}/{r['bits']}, BER={r['BER']:.6g}, theory={pb:.6g}, outage={100*r['outage']:.3f}% / {100*p:.3f}%, median EVM={100*r['median_EVM']:.2f}%")
    if r["errors"]>0:
        print(f"  drop-level BER SE={r['ber_se']:.3g}")
print("AWGN independent-bit zero error 95% bound:",zero_error_upper(rows[0]["bits"]))
fig,ax=plt.subplots(figsize=(8,3.8))
ix=np.arange(len(labels))
ax.barh(ix-.17,[100*r["outage"] for r in rows],height=.32,label="Simulated",color=colors[0])
ax.barh(ix+.17,[100*r["theory_outage"] for r in rows],height=.32,label="Analytical",color=colors[1])
ax.set(yticks=ix,yticklabels=labels,xlabel="SNR outage (%)");ax.invert_yaxis();ax.legend();fig.tight_layout();plt.show()"""),
md(r"""## Interpret the reference result

Joint shadowing plus Rayleigh fading yields approximately 11.81% analytical SNR outage and average BER 0.00745, so neither 99% availability nor the 0.001 average BER target is met. A 95% availability requirement would still not be satisfied. Shadowing alone gives 2.17% outage and does meet 95% availability, but not 99%. The ideal conditional BER threshold defining outage and the ensemble-average BER are different requirements.

Inspect `src/simulator.py::flat` and `src/metrics.py::combined_outage` for the complete implementation (also embedded in the technical guide appendix).

## Statistical coverage and mitigation

The shadowing-only, Rayleigh-only and joint outage events cannot be added. For fixed local shadow gain, Rayleigh outage is conditional; average over shadowing.

$$
P_{\mathrm{out}}=\mathbb E_X\left[1-\exp\left(-\frac{\gamma_{\mathrm{th}}}{\bar\gamma_b 10^{X/10}}\right)\right].
$$

For independent Rayleigh branches sharing the same shadow sample and fixed total average available SNR, normalized MRC gain is Gamma(shape L, scale 1/L). We calculate coverage numerically. Distance predictions below are model outputs, not measured product coverage."""),
code("""coverage=[]
for L in [1,2,3,4]:
    p=combined_outage(M,6,L=L)
    d=brentq(lambda d:combined_outage(margin_db(d),6,L=L)-.01,1,1000)
    coverage.append(dict(branches=L,outage_100m=p,range_99_m=d))
    print(f"L={L}: outage at 100 m={100*p:.4f}%, 99% range={d:.3f} m")
print("Even four branches do not meet 99% at 100 m under this model.")"""),
md(r"""## Frequency-selective receiver

Reference PDP has 0, 100 and 300 ns excess delays; at 10 Mbaud these are 0, 1 and 3 symbol periods. For a known fixed channel with taps equal to square root of normalized powers and zero phases, represent linear convolution as a matrix H. Use 64 symbols plus 3 guard symbols per block and observe the full tail. The 20 Mbps gross rate excludes guards; with guards alone it would be about 19.10 Mbps.

$$
\mathbf y=\mathbf H\mathbf x+\mathbf w,\qquad
\hat{\mathbf x}=(\mathbf H^H\mathbf H+\bar\gamma_s^{-1}\mathbf I)^{-1}\mathbf H^H\mathbf y.
$$

The actual implementation solves the linear system instead of taking a numerical matrix inverse. This is a deterministic stress case with known CSI, not a random channel-average benchmark."""),
code("""sel=[]
for d in [100,200]:
    r=selective(d)
    for name,v in r.items():
        print(d,name,v)
        sel.append(dict(distance=d,receiver=name,**v))
fig,ax=plt.subplots(figsize=(7,3.4))
for i,d in enumerate([100,200]):
    ax.bar(np.array([0,1])+(i-.5)*.32,[100*x["EVM"] for x in sel if x["distance"]==d],width=.32,label=f"{d} m",color=colors[i])
ax.set(xticks=[0,1],xticklabels=["Without ISI mitigation","MMSE"],ylabel="RMS EVM (%)");ax.legend();fig.tight_layout();plt.show()
print("At 100 m no equalized bit errors were observed; this is not proof of zero BER. Within-block errors may correlate.")
print("Unequalized BER can decrease with added noise in this constructed case; EVM nevertheless worsens.")"""),
md(r"""## Mobility and outdated CSI

With correlation derived from the isotropic Clarke model, a two-time Gaussian snapshot pair can be generated by

$$
h_t=\rho h_0+\sqrt{1-\rho^2}g,\qquad
P_{b,\mathrm{stale}}=\frac12\left(1-\rho\sqrt{\frac{\bar\gamma_s}{2+(2-\rho^2)\bar\gamma_s}}\right).
$$

The second equation applies to a coherent QPSK detector that blindly reuses the previous phase estimate, with known old CSI, unit-energy constant-envelope modulation and two-time Rayleigh pairs. Negative rho is meaningful. This is not a complete trajectory, and current CSI remains the ideal benchmark."""),
code("""age_rows=aging()
for a in age_rows:
    a["theory_stale_BER"]=float(aging_ber(10**(b["esn0_db"]/10),a["rho"]))
    print(a)
fig,ax=plt.subplots(figsize=(7,3.4))
ax.plot([a["age_ms"] for a in age_rows],[a["theory_stale_BER"] for a in age_rows],label="Stale theory (sampled)",color=colors[2])
ax.scatter([a["age_ms"] for a in age_rows],[a["stale_BER"] for a in age_rows],mfc="none" if False else None,color=colors[2],label="Stale MC",s=20)
ax.scatter([a["age_ms"] for a in age_rows],[a["ideal_BER"] for a in age_rows],color=colors[0],label="Current CSI MC",s=20)
ax.set(xlabel="CSI age (ms)",ylabel="BER");ax.legend();fig.tight_layout();plt.show()
# Persist traceable benchmark data only when running explicitly as this notebook.
(root/"results").mkdir(exist_ok=True)
(root/"results"/"capstone.json").write_text(json.dumps({"budget":b,"flat":rows,"coverage":coverage,"selective":sel,"aging":age_rows},indent=2))
print("Saved results/capstone.json")""".replace(',mfc="none" if False else None','')),
md("""## Architectural conclusion and interview checkpoint

1. **Coverage:** at 100 m, Rayleigh plus shared shadowing produces about 11.8% SNR outage; explicit shadowing remains even with independent spatial diversity. Reduce range, improve placement, increase permitted margin, or choose a robust mode if coverage is the bottleneck.
2. **ISI:** the deterministic multipath case can fail at strong nominal SNR. Receiver equalization addresses ISI; increasing power alone is not a reliable fix. OFDM is the next project.
3. **Channel aging:** at 15 m/s, even 1 ms of outdated CSI increases BER dramatically; choose pilot/feedback intervals and channel tracking based on performance requirements.
4. **What would you validate on hardware?** Actual loss/NF, calibrated fading and spatial correlations, channel estimates, error bursts and rate including overhead, not just a simulated mean.
5. **What is not modeled?** Fractional delays, pulse shaping, synchronization, coding, protocol scheduling, measured environment, imperfect CSI and spatial correlation.

**Try it:** choose a 99% SNR availability requirement and compare coverage with 1 and 2 branches. Then halve the pilot age and evaluate the analytical stale-CSI BER. Use the interactive laboratory for quick hypotheses; use these notebooks to reproduce and validate them.""")
])

def generate():
    for name,cells in books:
        for i,c in enumerate(cells):c["id"]=f"p3-{name[:2]}-{i:02d}"
        nb={"nbformat":4,"nbformat_minor":5,"metadata":{"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python","version":sys.version.split()[0]}}, "cells":cells}
        path=ROOT/"notebooks"/(name+".ipynb")
        path.write_text(json.dumps(nb,indent=1,ensure_ascii=False)+"\n")
    print(f"Created {len(books)} notebook sources.")
if __name__=="__main__":generate()

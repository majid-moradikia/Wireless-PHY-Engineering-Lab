# Technical interview review | Project 01

[Project overview](README.md) · [Interactive laboratory](https://majid-moradikia.github.io/Wireless-PHY-Engineering-Lab/)

## Formula reference

| Concept | Formula / convention |
|---|---|
| Uncoded bits per symbol | $k=\log_2M$ |
| Raw bit rate | $R_b=kR_s$ |
| Nominal raised-cosine bandwidth | $B_{\mathrm{occ}}=(1+\alpha)R_s$ |
| BPSK normalized mapper | $x=\sqrt{E_s}(1-2b)$ |
| Square-QAM normalized mapper | $x=\sqrt{3E_s/[2(M-1)]}(I+jQ)$ |
| Square-QAM minimum distance | $d_{\min}=\sqrt{6E_s/(M-1)}$ |
| Symbol/bit SNR | $E_s/N_0=k(E_b/N_0)$ |
| Complex AWGN | $n_I,n_Q\sim\mathcal N(0,N_0/2)$ independently |
| Hard maximum-likelihood decision | minimize squared Euclidean distance |
| Coherent BPSK or Gray-QPSK BER | $Q(\sqrt{2E_b/N_0})$ |
| Nearest-neighbor square-QAM BER | $\frac4k(1-1/\sqrt M)Q(\sqrt{3k\gamma_b/(M-1)})$ |
| RMS EVM | $\sqrt{\sum \lvert y-x\rvert^2/\sum \lvert x\rvert^2}$ |
| AWGN-only EVM to SNR | $\gamma_{s,\mathrm{dB}}=-20\log_{10}(\mathrm{EVM}_{\mathrm{RMS}})$ |
| RF receiver noise | $P_N=-174+10\log_{10}B_N+NF$ dBm |
| RF-to-symbol SNR | $\gamma_{s,\mathrm{dB}}=P_{RX}-P_N+10\log_{10}(B_N/R_s)$ |
| Adaptation | Highest feasible $k$ meeting the target BER and configured margin |

## Questions and defensible answers

**Why do QPSK and BPSK share a BER curve?** At equal bit SNR, coherent Gray QPSK is equivalent to two orthogonal BPSK dimensions. This is not an equal-symbol-SNR comparison.

**What is wrong with comparing unnormalized modulation points?** Higher-order QAM naturally has higher average unnormalized energy. Normalizing the reference means a performance difference is not an unintended power advantage.

**Why the factor of two in complex AWGN generation?** Each real component has half the total complex variance. Assigning total variance to each component doubles noise power and introduces a 3.01 dB penalty.

**When is the Euclidean receiver optimal?** With coherent known symbols, uniform priors and circular white Gaussian noise. The square-QAM geometry separates the I and Q costs. Colored noise, unequal priors and channel uncertainty can alter the optimum.

**Why use soft decisions?** They expose confidence to a downstream decoder. Magnitudes depend on distances and noise scale, and exact soft computations need numerical stability at high SNR.

**What is wrong with a simulated BER of zero?** With zero observed errors we have a finite-sample result, not proof of zero true error probability. State the trial count and an upper bound. For ideal BPSK/QPSK, independent bits give an exact one-sided 95% upper bound of $1-0.05^{1/N_b}$. For higher QAM, apply the bound to independent symbols, conservatively bounding BER via SER.

**How do you show uncertainty at positive BER?** Choose the trial units before calculating the interval: exact Clopper–Pearson for independent BPSK/QPSK bits, approximate symbol-level normal intervals for higher QAM (only with at least 50 error-containing and 50 error-free symbols). A sparse QAM estimate remains visible without a claimed interval. Fix the sample budget in advance and report actual counts.

**Can EVM predict BER?** Under calibrated AWGN, EVM establishes equivalent symbol SNR, after which the selected constellation determines BER. Other distortions may have very different error distributions, so EVM alone cannot predict BER universally.

**How would you react to acceptable SNR but poor BER?** Verify bit/symbol SNR units, noise-referenced measurements, mapping and receiver settings. Inspect the constellation or error-vector residuals for phase, gain, timing, CFO, interference and nonlinear distortion. Reproduce a controlled fault and measure the effect.

**Why use an adaptation margin?** A threshold trained on an ideal channel can be too aggressive for noisy, delayed or biased SNR estimation. Margin reduces this risk but costs transmission rate/activity.

**Why use hysteresis?** Without a separated upgrade threshold, noisy estimates around the decision boundary induce repeated mode switching. Avoid delaying necessary downgrades.

**Can the highest feasible modulation maximize goodput?** Not necessarily. Packet overhead, coding, failure probability, scheduling and retransmissions determine successful payload delivery. This project maximizes raw rate subject to an uncoded BER constraint, not standards-specific throughput.

**How is RF SNR related to $E_s/N_0$?** RF SNR integrates noise over the specified noise-equivalent bandwidth $B_N$. The symbol-energy ratio adds $10\log_{10}(B_N/R_s)$ to that in-band SNR in dB.

## Whiteboard scenario

A receiver has −80 dBm received power, 5 dB noise figure, 10 Msymbol/s and a 12.5 MHz equivalent noise bandwidth.

1. Input-referred noise is about −98.03 dBm.
2. RF SNR is 18.03 dB; symbol SNR is 19.00 dB.
3. For target uncoded BER $10^{-3}$ and a 1 dB margin, 16-QAM is feasible; 64-QAM is not.
4. The predicted raw rate is 40 Mbps; population noise-only EVM is 11.22%.
5. Verify the receiver against exact BER theory and finite Monte Carlo uncertainty. If observed EVM is 44.7% at the same noise-only SNR, a controlled 25° constant phase-error injection is one candidate that reproduces this signature; it is not a unique diagnosis.

Review [Section 1.8](theory/01_08_integration.md) for the complete controlled experiment.

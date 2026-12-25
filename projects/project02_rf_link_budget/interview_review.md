# Interview review — RF link design and validation

Use the answers to reason through the design, not memorize a chart.

## Formula reference
- Power: $P_{\mathrm{W}}=10^{(P_{\mathrm{dBm}}-30)/10}$; ratios use dB.
- Transmit link: EIRP = conducted TX + antenna gain − feeder loss; RX power = EIRP + net RX gain − path loss.
- Path loss: $PL(d)=20\log_{10}(4\pi f_cd_0/c)+10n\log_{10}(d/d_0)$.
- Effective noise density: $N_0=k_BT_0F$, $F=10^{NF/10}$.
- RF SNR: $P_r/(N_0B_n)$; symbol SNR: $P_r/(N_0R_s)$; bit SNR: symbol SNR divided by bits per symbol.
- Sensitivity: $P_{\mathrm{sens}}=N_0R_s\gamma_{s,\mathrm{req}}$ in watts, linear SNR.
- Residual margin: received dBm − sensitivity dBm − design reserve dB.
- Nominal raised-cosine bandwidth $B_{\mathrm{signal}}=(1+\alpha)R_s$; raw rate $R_b=R_s\log_2(M)$.

## Practical questions and answers

**A radio has 20 dBm conducted power and a 3 dBi antenna with 1 dB feeder loss. What is EIRP?** 22 dBm. Net receiver gain must be applied at the proper reference plane; do not count feeder loss twice.

**Does doubling TX RF power double coverage?** No. +3.01 dB improves range by a factor of two raised to the inverse path exponent (1.26 at n=3). PA DC power and thermal cost depend on efficiency; the result says nothing about legal limits.

**Is 3 dB higher EIRP equivalent to 3 dB lower NF?** For the modeled one-direction link margin, yes. Product-level cost, DC power, transmitted interference, receiver linearity and the benefited direction are different.

**Why distinguish RF SNR and Es/N0?** RF SNR integrates noise over a measurement bandwidth; symbol energy depends on symbol rate and received power. The dB difference is 10 log10(B/Rs). Doubling measurement bandwidth alone does not change ideal matched-filter symbol SNR if the signal is fully captured.

**Why do BPSK and QPSK have the same ideal sensitivity at a fixed bit rate?** Same coherent Gray-coded BER versus Eb/N0, and therefore same required input power given effective noise density and bit rate. QPSK needs half the symbol rate. At a fixed symbol rate, the required QPSK symbol energy is 3.01 dB higher.

**A 40 Mbps, 100 m design has 4.62 dB insufficient margin using 16-QAM. What would you do?** Explore +5 dB EIRP, combined RF-chain improvement, or QPSK at 20 Mbaud with 1 dB lower NF and 25 MHz nominal bandwidth. The last option consumes twice the original band, and passes by only 0.11 dB beyond the allocated reserve.

**At 100 m, 16-QAM has almost no predicted errors. Why does the system select QPSK?** The adaptation policy requires an additional 10 dB reserve. Nominal BER does not account for unforeseen attenuation; QPSK leaves 2.12 dB beyond reserve. This does not establish outage probability.

**How do you cross-check a receiver simulator?** Independently derive received energy and effective noise variance; compare generated noise, EVM, and Monte Carlo BER with analytical references; test at sensitivity boundaries with a meaningful nonzero error count; check the policy at range boundaries and inactive state.

**No bit errors in 400,000 QPSK bits. Is BER zero?** No. Use the independent symbol sampling unit (200,000 in the reference case) and a conservative one-sided 95% upper bound of 1.498e−5. Downward triangles in the BER chart are bounds, not measurements.

**A field link has much worse BER than predicted. What next?** Confirm calibrated input power, noise measurement bandwidth/NF and interference, then compare excess EVM, synchronization, channel estimation, nonlinearity and selected modulation. Introduce measured fading/interference/coding rather than tune the AWGN model to force agreement.

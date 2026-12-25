# 2.4 — RF SNR, Es/N0 and Eb/N0

## Engineering question
How do the signal power and noise floor of a physical radio determine the noise variance of our digital modem?

## Three distinct SNR references
$$
\mathrm{SNR}_{\mathrm{RF}}=\frac{P_r}{N_0B_n}
$$

$$
E_s=\frac{P_r}{R_s}
$$

$$
\gamma_s=\frac{E_s}{N_0}=\frac{P_r}{R_sN_0}
$$

For $q=\log_2(M)$ bits per symbol, raw bit rate is $R_b=qR_s$. Therefore $E_b=E_s/q$ and:

$$
\gamma_{s,\mathrm{dB}}=\mathrm{SNR}_{\mathrm{RF,dB}}+10\log_{10}(B_n/R_s)
$$

$$
\gamma_{b,\mathrm{dB}}=\gamma_{s,\mathrm{dB}}-10\log_{10}(q)
$$

At 100 m, RX power −77.052 dBm and noise floor −95.965 dBm yield RF SNR 18.913 dB. With 20 MHz measurement bandwidth and 10 Mbaud, symbol SNR is 21.923 dB; 16-QAM bit SNR is 15.903 dB. For normalized constellation symbols with mean energy 1, complex normalized AWGN variance equals $1/\gamma_s$.

## Python and verification
```python
from projects.project02_rf_link_budget.rf_link import link_state

link = link_state(100)
print(f"{link.rf_snr_db:.3f}")  # 18.913
print(f"{link.esn0_db:.3f}")     # 21.923
print(f"{link.ebn0_db(16):.3f}") # 15.903
```

If the independent noise measurement bandwidth doubles, RF SNR falls 3.01 dB but symbol SNR remains unchanged at fixed received power, noise density and symbol rate, assuming matched filtering and a fully captured signal. Doubling the actual symbol rate reduces received energy per symbol by 3.01 dB.

**Interview trap:** never feed RF SNR into a function expecting Eb/N0, or multiply by bits per symbol twice. State the reference and whether rates are uncoded.

[Next: receiver sensitivity](02_05_sensitivity.md)

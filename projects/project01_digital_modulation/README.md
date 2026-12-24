# Project 01 — End-to-end digital modulation

## Engineering question

Given a fixed transmit-power and symbol-rate assumption, how should we select a modulation that increases raw data rate without exceeding a target bit error rate?

## 1. Architecture and assumptions

```text
random bits -> Gray mapper -> complex AWGN -> hard demapper -> recovered bits
                   |                            |
                   +---- aligned reference ----+--> RMS EVM / BER
```

- Uncoded BPSK, QPSK, 16-QAM and 64-QAM; equiprobable bits; expected symbol energy Es = 1.
- Complex symbol-rate samples, identity channel, perfect alignment and carrier synchronization.
- No framing, pulse shaping or coding in the simulation. These are separate future projects.
- SNR explicitly means Es/N0 unless the axis is labeled Eb/N0. At fixed symbol rate and power, compare Es/N0. For uncoded modulation, Es/N0(dB) = Eb/N0(dB) + 10 log10(k), where k = log2(M).

## 2. Gray mapping and normalization

BPSK: s = 2b − 1. Square M-QAM: split each bit group into two equal-length binary indices, look up the I and Q amplitude values, then normalize:

`s = (I + jQ) / sqrt(2(M−1)/3)`

The Gray mapping uses ascending-amplitude bit strings that differ by one bit between adjacent levels. The actual indexing tables in `shared_phy/modem.py` use binary-index order, not ascending amplitude. Average symbol energy is one over all equally likely reference points; finite data blocks can differ slightly.

![Constellations at common Es/N0](results/constellations.png)

## 3. Channel and receiver

The channel model is y = s + n with n = nI + jnQ. Both components are independent Gaussian samples with mean zero and variance N0/2.

`N0 = Es / 10^(EsN0_dB/10)`, `sigma = sqrt(N0/2)`.

The receiver minimizes |y − a|² over possible reference symbols a. For square QAM the I and Q decisions separate into two nearest-amplitude searches. BPSK and QPSK use the same distance rule. Symbol decisions map back to the original Gray labels.

## 4. Metrics and analytical validation

BER = number of incorrect bits divided by total bits. EVM = sqrt(mean(|y−s|²)/mean(|s|²)); multiply by 100 for percent and apply 20 log10 for dB. Under this noise-only model, population RMS EVM = 1/sqrt(Es/N0). EVM is measured against aligned transmitted reference symbols, not decision-directed estimates.

Define Q(x) = erfc(x/sqrt(2))/2.

- BPSK: Pb = Q(sqrt(2 Es/N0)).
- QPSK: Pb = Q(sqrt(Es/N0)).
- Square Gray QAM approximation: Pb ≈ (4/k)(1−1/sqrt(M)) Q(sqrt(3 Es/N0/(M−1))).

The benchmark also evaluates the **exact** uncoded square-QAM hard-decision BER. For each axis, integrate the Gaussian density over every decision region, multiply the transition probability by the Hamming distance between labels, then average over transmitted amplitudes and bits per axis. This avoids confusing the nearest-neighbor approximation error at low SNR with a modem implementation defect.

![BER vs Eb/N0](results/ber_vs_ebn0.png)

With 600,000 bits per point, zero observed errors do not establish zero underlying BER. For independent BPSK/QPSK bit trials, a zero-count 95% upper bound is approximately 3/N. QAM bit errors within one symbol can be correlated; the CSV's BER standard error uses independent symbol-level error fractions, not an independent-bit assumption. The simulation plots omit zero counts on logarithmic axes.

## 5. EVM is not a universal BER predictor

At common Es/N0 = 12 dB, the expected EVM is 25.119%; measured values are approximately 25% for every modulation. However, 64-QAM is far more sensitive to that distortion than QPSK.

![EVM and BER](results/evm_and_ber.png)

EVM includes distortion from several possible mechanisms, so equivalent EVM-derived SNR is a noise-only interpretation; a phase or gain impairment need not have the same BER as AWGN at the same EVM.

## 6. Modulation decision

For target uncoded BER 10^-3, use the highest log2(M) satisfying the predicted BER. The threshold table uses the nearest-neighbor approximation for QAM, exact for BPSK/QPSK; the results also include exact threshold values for comparison.

| Modulation | Required Es/N0 (dB, approximate for QAM) | Raw Mbps at 1 Msymbol/s |
|---|---:|---:|
| BPSK | 6.79 | 1 |
| QPSK | 9.80 | 2 |
| 16-QAM | 16.54 | 4 |
| 64-QAM | 22.55 | 6 |

The tested decisions at 8, 12, 18 and 24 dB selected BPSK, QPSK, 16-QAM and 64-QAM, respectively. All observed BERs were below 10^-3. At 0 dB no modulation qualified. These are illustrative AWGN decisions, not standard-mandated MCS thresholds.

Raw bit rate is Rs × log2(M). With an assumed raised-cosine waveform (not implemented in this project), nominal spectral efficiency is log2(M)/(1+roll-off). Real payload throughput is lower because of protocol overhead and packet losses. Independent-bit PER estimates are only approximations for QAM; real packet and coding experiments follow later.

## 7. Reproduce

Run the root commands in the repository README. The tests cover every noiseless constellation point, energy, Gray labels, AWGN statistics, EVM, BER, analytical benchmarks, selection thresholds and invalid inputs. Generated results are included as CSV and JSON, with simulation seed and dependency versions in the JSON. The browser demo performs a separate 600-symbol live experiment; its small-sample BER is not the Python benchmark.

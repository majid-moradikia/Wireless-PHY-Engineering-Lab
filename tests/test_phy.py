"""Independent regression and characterization checks for the uncoded PHY lab.

Run from the repository root: python -m unittest discover -s tests -v
Normal Monte Carlo tolerances use deterministic random streams and are intentionally
wider than a single 95% interval to avoid a fragile statistical regression gate.
The analytical QAM reference is evaluated independently from explicit Gray tables.
"""
import math
import unittest

import numpy as np
from scipy.special import erfc, logsumexp
from scipy.stats import norm

from shared_phy import modem, channel, receiver, theory, metrics, adaptation, link_budget

MODES = (2, 4, 16, 64)

# Explicit independent physical axis tables. Entries ordered from high to low
# amplitude, bit labels read MSB first. Do not derive these from modem.gray_levels.
_AXIS_LABELS = {
    4: ((1, "0"), (-1, "1")),
    16: ((3, "00"), (1, "01"), (-1, "11"), (-3, "10")),
    64: ((7, "000"), (5, "001"), (3, "011"), (1, "010"),
         (-1, "110"), (-3, "111"), (-5, "101"), (-7, "100")),
}


def _independent_constellation(M, es=1.0):
    """Return labels in all binary-index order independently of modem API."""
    k = int(math.log2(M))
    labels = [f"{i:0{k}b}" for i in range(M)]
    if M == 2:
        symbols = np.array([1, -1], dtype=complex) * math.sqrt(es)
    else:
        lookup = {b: a for a, b in _AXIS_LABELS[M]}
        # Compute normalization from the explicit reference amplitudes.
        mean_energy = 2 * sum(a*a for a in lookup.values()) / len(lookup)
        symbols = np.array([
            lookup[b[:k//2]] + 1j*lookup[b[k//2:]] for b in labels
        ]) * math.sqrt(es / mean_energy)
    return symbols, np.array([[int(bit) for bit in b] for b in labels])


def _independent_exact_ber(M, ebn0_db):
    """Independent PAM conditional Gaussian rectangle probabilities.

    Uses explicit physical labels and direct scalar survival/CDF differences.
    This is separate from production vectorization and does not use production
    constellation, slicing, likelihood, or BER functions.
    """
    k = int(math.log2(M))
    gamma_b = 10 ** (ebn0_db / 10)
    if M == 2:
        return float(erfc(math.sqrt(gamma_b)) / 2)
    axis = sorted(_AXIS_LABELS[M])  # ascending physical amplitudes
    energy = 2 * sum(a*a for a, _ in axis) / len(axis)
    a = [v/math.sqrt(energy) for v, _ in axis]
    eps = math.sqrt(1/(2*k*gamma_b))
    edges = [-math.inf] + [(v+w)/2 for v,w in zip(a,a[1:])] + [math.inf]
    total = 0.0
    for i, ai in enumerate(a):
        for j in range(len(a)):
            low, high = (edges[j]-ai)/eps, (edges[j+1]-ai)/eps
            probability = ((norm.sf(low)-norm.sf(high)) if low >= 0
                           else (norm.cdf(high)-norm.cdf(low)))
            hamming = sum(b != c for b,c in zip(axis[i][1],axis[j][1]))
            total += hamming*probability
    return total / (len(a) * (k//2))


class TestModulator(unittest.TestCase):
    def test_modulation_orders_bits_and_normalization(self):
        self.assertEqual(tuple(modem.MODULATIONS), MODES)
        for M, k, normfactor in zip(MODES, (1,2,4,6), (1,np.sqrt(2),np.sqrt(10),np.sqrt(42))):
            with self.subTest(M=M):
                self.assertEqual(modem.bits_per_symbol(M), k)
                self.assertAlmostEqual(modem.normalization(M), normfactor)

    def test_known_mapping_unsigned_bits(self):
        # Positive axis for label 0, including uint8 input to catch underflow.
        np.testing.assert_allclose(modem.bpsk_map(np.array([0,1],dtype=np.uint8)), [1,-1])
        np.testing.assert_allclose(modem.qam_map([0,0,0,1,1,0,1,1],4),
            np.array([1+1j,1-1j,-1+1j,-1-1j])/np.sqrt(2))
        np.testing.assert_allclose(modem.qam_map([1,0,1,1],16), [(-3-1j)/np.sqrt(10)])
        np.testing.assert_allclose(modem.qam_map([0,0,0,1,1,0],64), [(7-1j)/np.sqrt(42)])

    def test_axis_tables(self):
        for M in (4,16,64):
            with self.subTest(M=M):
                explicit = sorted(_AXIS_LABELS[M], key=lambda q: q[1])
                np.testing.assert_array_equal(modem.gray_levels(M), [a for a,_ in explicit])

    def test_all_constellation_labels_energy_distance(self):
        for M in MODES:
            with self.subTest(M=M):
                s, labels = modem.constellation(M)
                expected_s, expected_l = _independent_constellation(M)
                self.assertEqual(len(np.unique(s)), M)
                np.testing.assert_array_equal(labels,expected_l)
                np.testing.assert_allclose(s,expected_s,rtol=1e-14)
                np.testing.assert_allclose(modem.modulate(labels.ravel(),M),s)
                self.assertAlmostEqual(np.mean(np.abs(s)**2),1,places=12)
                d = np.abs(s[:,None]-s[None,:])
                dm = d[d>0].min()
                self.assertAlmostEqual(dm, 2 if M==2 else math.sqrt(6/(M-1)), places=12)
                near = np.isclose(d,dm,atol=1e-10)
                h = np.sum(labels[:,None,:]!=labels[None,:,:],axis=2)
                self.assertTrue(np.all(h[near]==1))

    def test_energy_programming(self):
        for M in MODES:
            with self.subTest(M=M):
                s, l = modem.constellation(M, es=2.75)
                self.assertAlmostEqual(np.mean(abs(s)**2),2.75,places=12)
                np.testing.assert_allclose(modem.modulate(l.ravel(),M,es=2.75),s)
                np.testing.assert_allclose(s,_independent_constellation(M,2.75)[0])
        np.testing.assert_allclose(modem.bpsk_map([0,1],eb=4),[2,-2])

    def test_normalized_passband_energy(self):
        symbols=modem.bpsk_map([0,1,0],eb=2)
        t,s=modem.bpsk_waveform(symbols,samples_per_bit=128,cycles_per_bit=3)
        self.assertEqual(t.shape,(384,))
        self.assertEqual(s.shape,(384,))
        self.assertTrue(np.isrealobj(s))
        np.testing.assert_allclose(t,np.arange(384)/128)
        np.testing.assert_allclose(np.sum(s.reshape(-1,128)**2,axis=1)/128,2,atol=1e-12)
        self.assertAlmostEqual(s[0], 2)
        self.assertAlmostEqual(s[128], -2)

    def test_invalid_modulator_inputs(self):
        for fn,args,kwargs in [
            (modem.bits_per_symbol,(8,),{}),
            (modem.modulate,([0,1,2],2),{}),
            (modem.modulate,([0,1,0],4),{}),
            (modem.modulate,([],2),{}),
            (modem.modulate,([[0,1]],2),{}),
            (modem.modulate,([0,1],2),{"es":0}),
            (modem.qam_map,([0,1],2),{}),
            (modem.constellation,(16,),{"es":float("nan")}),
        ]:
            with self.subTest(fn=fn.__name__,args=args,kw=kwargs):
                with self.assertRaises(ValueError): fn(*args,**kwargs)


class TestAWGN(unittest.TestCase):
    def test_noise_variance_units_equality_and_scaling(self):
        for k in (1,2,4,6):
            with self.subTest(k=k):
                n0=channel.noise_variance(8,k=k,reference="ebn0",es=2)
                self.assertAlmostEqual(n0,2/(k*10**.8),places=13)
                self.assertAlmostEqual(n0, channel.noise_variance(8+10*math.log10(k),
                    k=k,reference="esn0",es=2),places=13)
        self.assertAlmostEqual(channel.noise_variance(10,k=1),0.1)

    def test_rng_reproducibility_noise_energy(self):
        s=np.tile(modem.constellation(16)[0],10000)
        y,n,n0=channel.add_awgn(s,8,k=4,rng=np.random.default_rng(42))
        y2,n2,n02=channel.add_awgn(s,8,k=4,rng=np.random.default_rng(42))
        np.testing.assert_array_equal(y,y2)
        np.testing.assert_array_equal(n,n2)
        self.assertEqual(n0,n02)
        np.testing.assert_allclose(y,s+n)
        self.assertAlmostEqual(n0,0.03962232981152783,places=12)
        self.assertLess(abs(np.mean(abs(n)**2)/n0-1),5/np.sqrt(n.size))
        # No exact per-realization renormalization of Gaussian noise.
        self.assertNotEqual(float(np.mean(abs(n)**2)),n0)

    def test_noise_gaussian_components_and_whiteness(self):
        s=np.ones(160000,complex)
        _,n,n0=channel.add_awgn(s,10,k=1,rng=np.random.default_rng(172))
        std=np.sqrt(n0/2)
        for v in [n.real,n.imag]:
            self.assertLess(abs(v.mean()),5*std/np.sqrt(v.size))
            self.assertLess(abs(v.var()/(n0/2)-1),5*np.sqrt(2/(v.size-1)))
            self.assertAlmostEqual(np.mean((v/std)**4),3,delta=.07)
        self.assertLess(abs(np.corrcoef(n.real,n.imag)[0,1]),5/np.sqrt(n.size))
        for lag in (1,3,7):
            autocorr=np.mean(n[lag:]*np.conj(n[:-lag]))/n0
            self.assertLess(abs(autocorr),6/np.sqrt(n.size-lag))
        self.assertLess(abs(np.mean(n**2))/n0,.02)

    def test_approved_awgn_example(self):
        # Exact numerical reference for seed 42 and the approved experiment.
        # Repeating the constellation fixes average transmit energy exactly.
        s=np.tile(_independent_constellation(16)[0],10000)
        _,n,n0=channel.add_awgn(s,8,k=4,rng=np.random.default_rng(42))
        self.assertAlmostEqual(np.mean(np.abs(n)**2),0.03966636,places=8)
        self.assertAlmostEqual(10*np.log10(1/np.mean(np.abs(n)**2)),14.01578,places=5)

    def test_invalid_noise_inputs(self):
        for args,kwargs in [
            ((float("nan"),),{"k":1}),
            ((10,),{"k":0}),
            ((10,),{"k":1,"es":0}),
            ((10,),{"k":1,"reference":"rf"}),
            ((10,),{"k":1.5}),
        ]:
            with self.subTest(args=args,kwargs=kwargs),self.assertRaises(ValueError):
                channel.noise_variance(*args,**kwargs)
        for tx in ([],[1+np.inf*1j], [[1,2]]):
            with self.subTest(tx=tx),self.assertRaises(ValueError):
                channel.add_awgn(tx,10,k=1,rng=np.random.default_rng(123))


class TestReceiver(unittest.TestCase):
    def test_all_labels_no_noise_and_scaling(self):
        for M in MODES:
            with self.subTest(M=M):
                s,b=_independent_constellation(M,2.2)
                for fn in [receiver.detect_ml,receiver.detect_slicer]:
                    out,bits=fn(s,M,es=2.2)
                    np.testing.assert_allclose(out,s)
                    np.testing.assert_array_equal(bits,b.ravel())

    def test_ml_slicer_and_independent_distance(self):
        rng=np.random.default_rng(122)
        y=rng.standard_normal(4099)+1j*rng.standard_normal(4099)
        for M in MODES:
            with self.subTest(M=M):
                s,b=_independent_constellation(M)
                idx=np.argmin(np.abs(y[:,None]-s[None,:])**2,axis=1)
                for fn in [receiver.detect_ml,receiver.detect_slicer]:
                    xhat,bhat=fn(y,M)
                    np.testing.assert_allclose(xhat,s[idx])
                    np.testing.assert_array_equal(bhat,b[idx].ravel())

    def test_ties_origin_choose_first_reference(self):
        # The origin is equidistant from each innermost point, so first binary
        # label is 0 for BPSK, 00 for QPSK, 0101/010010 for square QAM.
        for M,label in [(2,"0"),(4,"00"),(16,"0101"),(64,"010010")]:
            with self.subTest(M=M):
                for fn in [receiver.detect_ml,receiver.detect_slicer]:
                    _,b=fn([0+0j],M)
                    self.assertEqual("".join(str(int(c)) for c in b),label)

    def test_bpsk_llr_formula_and_scale(self):
        y=np.array([.02+.1j,.98+.1j,-.4-1j,0+.4j])
        expected=4*np.sqrt(2.5)*y.real/.2
        for use_max in (False,True):
            np.testing.assert_allclose(receiver.bit_llr(y,2,.2,es=2.5,max_log=use_max),expected)

    def test_qam_llr_independent_calculation(self):
        y=np.array([.54-.20j,-.75+.3j,.25+.1j])
        for M in (4,16,64):
            with self.subTest(M=M):
                s,b=_independent_constellation(M)
                score=-np.abs(y[:,None]-s[None,:])**2/.04
                expected=np.stack([
                    logsumexp(score[:,b[:,k]==0],axis=1)-logsumexp(score[:,b[:,k]==1],axis=1)
                    for k in range(b.shape[1])],axis=1)
                approx=np.stack([
                    score[:,b[:,k]==0].max(axis=1)-score[:,b[:,k]==1].max(axis=1)
                    for k in range(b.shape[1])],axis=1)
                np.testing.assert_allclose(receiver.bit_llr(y,M,.04,block=2),expected.ravel(),atol=1e-12)
                np.testing.assert_allclose(receiver.bit_llr(y,M,.04,max_log=True,block=2),approx.ravel(),atol=1e-12)

    def test_approved_16qam_llr_example(self):
        exact=receiver.bit_llr([.54-.20j],16,.04)
        approx=receiver.bit_llr([.54-.20j],16,.04,max_log=True)
        np.testing.assert_allclose(exact,[17.12864,-2.9237,-6.32456,-13.67723],atol=5e-5)
        np.testing.assert_allclose(approx,[17.0763,-2.9237,-6.32456,-13.67544],atol=5e-5)
        self.assertEqual("".join(str(int(x)) for x in exact<0),"0111")

    def test_receiver_invalid_inputs(self):
        for fn in (receiver.detect_ml,receiver.detect_slicer):
            for bad in ([],[[1+1j]],[complex(float("nan"),0)]):
                with self.subTest(fn=fn.__name__,bad=bad),self.assertRaises(ValueError):
                    fn(bad,4)
        for n0 in (0,-1,float("nan")):
            with self.subTest(n0=n0),self.assertRaises(ValueError):
                receiver.bit_llr([1+1j],4,n0)


class TestAnalyticalBER(unittest.TestCase):
    def test_q_function(self):
        x=np.array([-2.,0.,2.,10.])
        np.testing.assert_allclose(theory.Q(x),norm.sf(x),rtol=2e-13)
        self.assertAlmostEqual(theory.Q(0),.5)

    def test_bpsk_and_qpsk_anchor_points(self):
        for db, expected in [(0,.0786496035251426),(6,.00238829078093280),(10,3.872108215522e-6)]:
            with self.subTest(db=db):
                self.assertAlmostEqual(theory.ber_bpsk(db),expected,places=14)
                self.assertAlmostEqual(theory.theoretical_ber_ebn0(2,db),expected,places=14)
                self.assertAlmostEqual(theory.theoretical_ber_ebn0(4,db),expected,places=14)
                self.assertAlmostEqual(theory.theoretical_ber_esn0(4,db+10*np.log10(2)),expected,places=14)

    def test_qam_exact_independent_reference(self):
        for M in (16,64):
            for db in (-10,0,6,12,18):
                with self.subTest(M=M,ebn0_db=db):
                    expected=_independent_exact_ber(M,db)
                    actual=theory.ber_qam_exact(M,db)
                    np.testing.assert_allclose(actual,expected,rtol=1e-11,atol=1e-18)
                    np.testing.assert_allclose(theory.theoretical_ber_esn0(M,db+10*np.log10(np.log2(M))),expected,rtol=1e-11,atol=1e-18)

    def test_qam_approved_exact_approx_anchors(self):
        for M,exact,approx in [(16,.02787132784515,.0278713063196607),(64,.0838167831472671,.0834726667298508)]:
            with self.subTest(M=M):
                self.assertAlmostEqual(theory.ber_qam_exact(M,6),exact,places=12)
                self.assertAlmostEqual(theory.ber_qam_approx(M,6),approx,places=12)
        self.assertGreater(theory.ber_qam_exact(64,0),theory.ber_qam_approx(64,0))

    def test_monotonic_ber_no_out_of_range(self):
        for M in MODES:
            p=np.array([theory.theoretical_ber_ebn0(M,s) for s in range(-20,21,2)])
            self.assertTrue(np.all(np.diff(p)<0))
            self.assertTrue(np.all((p>=0)&(p<=.5)))

    def test_exact_ber_high_snr_tail(self):
        # P(outer conditional tail) is tiny but should remain positive.
        for M,db in [(16,20),(64,28)]:
            with self.subTest(M=M,db=db):
                expect=_independent_exact_ber(M,db)
                actual=theory.ber_qam_exact(M,db)
                self.assertGreater(actual,0)
                np.testing.assert_allclose(actual,expect,rtol=1e-10,atol=0)

    def test_monte_carlo_four_modes_against_independent_reference(self):
        n_bits=240000
        for M in MODES:
            with self.subTest(M=M):
                rng=np.random.default_rng(71+M)
                b=rng.integers(0,2,n_bits,dtype=np.int8)
                s=modem.modulate(b,M)
                r,_,_=channel.add_awgn(s,6,k=modem.bits_per_symbol(M),rng=rng)
                _,bh=receiver.detect_slicer(r,M)
                h=(b!=bh).reshape(-1,modem.bits_per_symbol(M)).sum(axis=1)
                p=np.sum(h)/n_bits
                se=metrics.ber_standard_error(h,M)
                exact=_independent_exact_ber(M,6)
                self.assertLess(abs(p-exact),6*se)


class TestMetrics(unittest.TestCase):
    def test_calculate_ber_known_counts(self):
        tx=np.array([0,1,0,1,1,0,0,1])
        rx=np.array([0,1,1,1,0,0,0,1])
        self.assertAlmostEqual(metrics.calculate_ber(tx,rx),.25)

    def test_evm_gain_phase_and_snr(self):
        s,_=_independent_constellation(16)
        self.assertEqual(metrics.evm_rms(s,s),0)
        self.assertAlmostEqual(metrics.evm_rms(s,1.1*s),.1)
        self.assertAlmostEqual(metrics.evm_rms(s,s*np.exp(1j*np.deg2rad(15))),2*np.sin(np.deg2rad(7.5)),places=12)
        self.assertAlmostEqual(metrics.evm_to_snr(.1),20,places=12)

    def test_complex_gain_correction(self):
        s,_=_independent_constellation(64)
        h=1.2*np.exp(1j*.4)
        noisy=h*s
        hhat=metrics.estimate_complex_gain(s,noisy)
        np.testing.assert_allclose(hhat,h)
        self.assertAlmostEqual(metrics.evm_rms(s,noisy/hhat),0,places=12)

    def test_per_symbol_standard_error_manual(self):
        h=np.array([0,0,1,2,0,1])
        fractions=np.array([0,0,.25,.5,0,.25])
        manual=math.sqrt(sum((v-fractions.mean())**2 for v in fractions)/(len(h)-1))/math.sqrt(len(h))
        self.assertAlmostEqual(metrics.ber_standard_error(h,16),manual)

    def test_zero_error_upper_bound(self):
        expected=-math.expm1(math.log(.05)/600000)
        self.assertAlmostEqual(metrics.zero_error_upper(600000),expected,places=14)
        self.assertAlmostEqual(metrics.zero_error_upper(10,.1),1-.1**.1)
        self.assertGreater(metrics.zero_error_upper(150000),metrics.zero_error_upper(600000))

    def test_invalid_metrics_inputs(self):
        for fn,args in [
            (metrics.calculate_ber,([1],[0,1])),
            (metrics.calculate_ber,([],[])),
            (metrics.evm_rms,([0],[1])),
            (metrics.evm_rms,([1],[0,1])),
            (metrics.evm_rms,([],[])),
            (metrics.zero_error_upper,(0,)),
        ]:
            with self.subTest(fn=fn.__name__,args=args),self.assertRaises(ValueError):
                fn(*args)


class TestAdaptivePHY(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.thresholds=adaptation.calculate_thresholds(1e-3)

    def test_thresholds_anchor_and_residual(self):
        expected=(6.7895226,9.7998226,16.543001,22.549008)
        for M,t in zip(MODES,expected):
            with self.subTest(M=M):
                self.assertAlmostEqual(self.thresholds[M],t,places=5)
                eb=self.thresholds[M]-10*math.log10(math.log2(M))
                self.assertAlmostEqual(_independent_exact_ber(M,eb),.001,places=11)

    def test_threshold_tightening_and_modes(self):
        strict=adaptation.calculate_thresholds(1e-4)
        loose=adaptation.calculate_thresholds(1e-2)
        for M in MODES:
            self.assertLess(loose[M],self.thresholds[M])
            self.assertLess(self.thresholds[M],strict[M])
        self.assertEqual([adaptation.select_modulation(s,self.thresholds)
                          for s in (0,8,12,18,24)],[0,2,4,16,64])

    def test_margin_outage_and_boundary(self):
        self.assertEqual(adaptation.select_modulation(17,self.thresholds),16)
        self.assertEqual(adaptation.select_modulation(17,self.thresholds,margin_db=1),4)
        self.assertEqual(adaptation.select_modulation(5,self.thresholds,margin_db=1),0)
        self.assertEqual(adaptation.select_modulation(self.thresholds[16],self.thresholds),16)
        self.assertEqual(adaptation.select_modulation(self.thresholds[16]-1e-8,self.thresholds),4)

    def test_hysteresis_delayed_upgrade_immediate_downgrade(self):
        t=self.thresholds[16]
        settings={"margin":1,"hysteresis":1}
        self.assertEqual(adaptation.select_robust_modulation(t+1.8,self.thresholds,previous=4,**settings),4)
        self.assertEqual(adaptation.select_robust_modulation(t+2.1,self.thresholds,previous=4,**settings),16)
        self.assertEqual(adaptation.select_robust_modulation(t+1.1,self.thresholds,previous=16,**settings),16)
        self.assertEqual(adaptation.select_robust_modulation(t+.9,self.thresholds,previous=16,**settings),4)
        self.assertEqual(adaptation.select_robust_modulation(1,self.thresholds,previous=64,**settings),0)
        # Reacquisition from outage must pick the largest feasible order.
        self.assertEqual(adaptation.select_robust_modulation(25,self.thresholds,previous=0,**settings),64)

    def test_link_budget_anchor_and_bandwidth_cancellation(self):
        rf,sym=link_budget.calculate_link_snr(-80,5,12.5e6,10e6)
        self.assertAlmostEqual(rf,18.03089986991944,places=10)
        self.assertAlmostEqual(sym,19,places=10)
        rf2,sym2=link_budget.calculate_link_snr(-80,5,25e6,10e6)
        self.assertAlmostEqual(rf2,rf-10*np.log10(2))
        self.assertAlmostEqual(sym2,sym)
        self.assertAlmostEqual(link_budget.calculate_link_snr(-80,5,12.5e6,20e6)[1],19-10*np.log10(2))

    def test_invalid_physical_link_budget(self):
        for args in [(-80,5,0,10e6),(-80,5,12.5e6,0),
                    (float("nan"),5,12.5e6,10e6)]:
            with self.subTest(args=args),self.assertRaises(ValueError):
                link_budget.calculate_link_snr(*args)


class TestIntegratedExperiment(unittest.TestCase):
    def test_simulate_ber_returns_consistent_counts(self):
        from projects.project01_digital_modulation.experiment import simulate_ber
        for M in MODES:
            with self.subTest(M=M):
                ber, errors, h = simulate_ber(M,6,60000,np.random.default_rng(2026))
                self.assertEqual(len(h),60000//modem.bits_per_symbol(M))
                self.assertEqual(errors,int(np.sum(h)))
                self.assertAlmostEqual(ber,errors/60000)
                self.assertLess(abs(ber-_independent_exact_ber(M,6)),6*metrics.ber_standard_error(h,M))

    def test_run_link_outage(self):
        from projects.project01_digital_modulation.experiment import run_link
        result=run_link(-94)
        self.assertEqual(result["status"],"outage")
        self.assertEqual(result["M"],0)
        self.assertEqual(result["raw_rate"],0)
        self.assertEqual(result["rate_mbps"],0)
        self.assertAlmostEqual(result["esn0_db"],5)
        for key in ("ber","evm","bit_errors"):
            self.assertIsNone(result[key])

    def test_run_link_power_to_modulation(self):
        from projects.project01_digital_modulation.experiment import run_link
        for pr,M in [(-90,2),(-86,4),(-82,4),(-80,16),(-76,16),(-72,64)]:
            with self.subTest(pr=pr,M=M):
                result=run_link(pr,n_bits=12000,seed=42)
                self.assertEqual(result["status"],"active")
                self.assertEqual(result["M"],M)
                self.assertAlmostEqual(result["esn0_db"],pr+99)
                self.assertAlmostEqual(result["rate_mbps"],10*math.log2(M))
                self.assertEqual(result["raw_rate"],1e6*result["rate_mbps"])
                self.assertAlmostEqual(result["ber"],result["bit_errors"]/12000)
                self.assertAlmostEqual(result["evm_theory"],10**(-(pr+99)/20))
                self.assertLess(abs(result["evm"]/result["evm_theory"]-1),.06)
                self.assertAlmostEqual(result["ber_theory"],
                    _independent_exact_ber(M,result["esn0_db"]-10*math.log10(math.log2(M))),places=12)

    def test_run_link_repeatability(self):
        from projects.project01_digital_modulation.experiment import run_link
        a=run_link(-80,n_bits=12000,seed=42)
        b=run_link(-80,n_bits=12000,seed=42)
        for key in ["M","ber","evm","bit_errors","esn0_db"]:
            self.assertEqual(a[key],b[key])

    def test_controlled_faults(self):
        from projects.project01_digital_modulation.experiment import run_link
        healthy=run_link(-80,n_bits=120000,seed=42)
        double_noise=run_link(-80,n_bits=120000,seed=42,fault="double_noise")
        phase=run_link(-80,n_bits=120000,seed=42,fault="phase")
        self.assertEqual(healthy["M"],16)
        self.assertEqual(double_noise["M"],healthy["M"])
        self.assertEqual(phase["M"],healthy["M"])
        self.assertAlmostEqual(double_noise["evm"]/healthy["evm"],math.sqrt(2),places=12)
        self.assertGreater(double_noise["ber"],healthy["ber"])
        self.assertGreater(phase["ber"],.10)
        self.assertGreater(phase["ber"],double_noise["ber"])
        self.assertAlmostEqual(phase["evm"],
            math.sqrt((2*math.sin(math.radians(12.5)))**2+10**(-1.9)),delta=.006)

    def test_policy_aggregation_independent_manual(self):
        modes=[0,2,4,16]
        snr=[0,8,12,17]
        result=adaptation.evaluate_policy(modes,snr,10e6)
        k=[1,2,4]
        expected=sum(ki*_independent_exact_ber(m,s-10*math.log10(ki))
                     for ki,m,s in zip(k,modes[1:],snr[1:]))/sum(k)
        self.assertAlmostEqual(result["aggregate_ber"],expected,places=13)
        self.assertAlmostEqual(result["rate_mbps"],10*sum(k)/len(modes))
        self.assertEqual(result["active_intervals"],3)
        self.assertEqual(result["switches"],3)

    def test_all_outage_policy_has_no_ber(self):
        result=adaptation.evaluate_policy([0,0,0],[0,1,2],10e6)
        self.assertEqual(result["rate_mbps"],0)
        self.assertEqual(result["active_intervals"],0)
        self.assertEqual(result["violations"],0)
        self.assertEqual(result["switches"],0)
        self.assertIsNone(result["aggregate_ber"])


if __name__ == "__main__":
    unittest.main()

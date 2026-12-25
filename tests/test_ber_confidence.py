"""Regression tests for fixed-budget BER inference and batch aggregation."""
import json
import unittest
from pathlib import Path
import numpy as np
from scipy.stats import binom
from shared_phy.metrics import bit_error_interval_exact, ber_standard_error, zero_error_upper
from shared_phy.modem import constellation
from shared_phy.channel import add_awgn
from shared_phy.receiver import detect_slicer
from projects.project01_digital_modulation.experiment import simulate_sweep_point, sweep_confidence
from projects.project01_digital_modulation.run_experiments import (
    BER_BATCH_BITS, BER_EXTENDED_BATCHES, BER_EXTENDED_POINTS,
)


def row(M, errors, symbol_errors, ns=1000, se=.002):
    n=ns*int(np.log2(M))
    return {"M":M,"bit_errors":errors,"n_bits":n,"symbol_errors":symbol_errors,
            "n_symbols":ns,"ber":errors/n,"ber_se":se}


class TestSweepConfidence(unittest.TestCase):
    def test_exact_binomial_tail_inversion(self):
        n,e=600_000,4
        low,high=bit_error_interval_exact(e,n)
        self.assertAlmostEqual(float(binom.sf(e-1,n,low)),.025,places=10)
        self.assertAlmostEqual(float(binom.cdf(e,n,high)),.025,places=10)
        self.assertEqual(bit_error_interval_exact(0,n)[0],0.)
        self.assertEqual(bit_error_interval_exact(n,n)[1],1.)
        with self.assertRaises(ValueError):
            bit_error_interval_exact(n+1,n)

    def test_sparse_positive_bits_get_exact_interval(self):
        for m in (2,4):
            r=row(m,1,1)
            c=sweep_confidence(r)
            self.assertEqual(c["ber_ci95_method"],"clopper_pearson_bits")
            self.assertLess(c["ber_ci95_low"],r["ber"])
            self.assertGreater(c["ber_ci95_high"],r["ber"])
            self.assertIsNone(c["ber_upper_zero"])
            self.assertIsNone(c["ber_ci95_approx"])

    def test_qam_positive_requires_both_symbol_count_thresholds(self):
        for m in (16,64):
            for bad in (1,49,951,999):
                c=sweep_confidence(row(m,bad,bad))
                self.assertEqual(c["ber_ci95_method"],"insufficient_symbol_errors")
                self.assertIsNone(c["ber_ci95_low"])
                self.assertIsNone(c["ber_ci95_high"])
            for good in (50,950):
                r=row(m,good,good)
                c=sweep_confidence(r)
                self.assertEqual(c["ber_ci95_method"],"symbol_normal_approx")
                self.assertAlmostEqual(c["ber_ci95_low"],max(0,r["ber"]-1.96*r["ber_se"]))
                self.assertAlmostEqual(c["ber_ci95_high"],min(1,r["ber"]+1.96*r["ber_se"]))
                self.assertEqual(c["ber_ci95_approx"],[c["ber_ci95_low"],c["ber_ci95_high"]])

    def test_zero_counts_have_dedicated_one_sided_bound(self):
        for m in (2,4,16,64):
            r=row(m,0,0)
            c=sweep_confidence(r)
            n=r["n_bits"] if m in (2,4) else r["n_symbols"]
            self.assertEqual(c["ber_ci95_method"],"zero_error_upper_bound")
            self.assertEqual(c["ber_upper_zero_basis"],"bits" if m in (2,4) else "symbols")
            self.assertAlmostEqual(c["ber_upper_zero"],zero_error_upper(n))
            self.assertAlmostEqual(n*np.log1p(-c["ber_upper_zero"]),np.log(.05))
            self.assertIsNone(c["ber_ci95_low"])
            self.assertIsNone(c["ber_ci95_high"])

    def test_chunk_aggregate_matches_explicit_independent_realizations(self):
        m,k,db,n=16,4,3.,12000
        seeds=np.random.SeedSequence(55).spawn(3)
        actual=simulate_sweep_point(m,db,n,np.random.default_rng(seeds[0]),seeds[1:])
        reference,labels=constellation(m)
        h=[]; signal=error=noise_energy=0.
        for seed in seeds:
            rng=np.random.default_rng(seed)
            idx=rng.integers(0,m,n//k)
            tx=reference[idx]
            truth=labels[idx]
            rx,noise,_=add_awgn(tx,db,k=k,reference="ebn0",rng=rng)
            _,bits=detect_slicer(rx,m)
            h.append(np.count_nonzero(truth!=bits.reshape(-1,k),axis=1))
            signal+=np.sum(np.abs(tx)**2)
            error+=np.sum(np.abs(rx-tx)**2)
            noise_energy+=np.sum(np.abs(noise)**2)
        h=np.concatenate(h)
        self.assertEqual(actual["n_bits"],3*n)
        self.assertEqual(actual["n_symbols"],3*n//k)
        self.assertEqual(actual["bit_errors"],int(h.sum()))
        self.assertEqual(actual["symbol_errors"],int(np.count_nonzero(h)))
        self.assertAlmostEqual(actual["ber"],float(h.sum()/(3*n)))
        self.assertAlmostEqual(actual["ber_se"],ber_standard_error(h,m))
        self.assertAlmostEqual(actual["evm"],float(np.sqrt(error/signal)))
        self.assertAlmostEqual(actual["measured_noise_esn0_db"],float(10*np.log10(signal/noise_energy)))

    def test_recorded_fixed_budget_and_bounds(self):
        result_path=Path(__file__).resolve().parents[1]/"projects/project01_digital_modulation/results/results.json"
        r=json.loads(result_path.read_text())
        points=r["ber_sweep"]
        self.assertEqual(BER_EXTENDED_POINTS,{(2,10),(2,12),(4,10),(4,12),(16,14),(16,16),(64,18)})
        self.assertEqual(BER_BATCH_BITS,600_000)
        self.assertEqual(BER_EXTENDED_BATCHES,20)
        self.assertEqual(len(points),40)
        self.assertEqual(sum(p["n_bits"] for p in points),103_800_000)
        for p in points:
            self.assertEqual(p["n_bits"],12_000_000 if (p["M"],p["ebn0_db"]) in BER_EXTENDED_POINTS else 600_000)
            self.assertEqual(p["n_bits"],p["n_symbols"]*int(np.log2(p["M"])))
            self.assertAlmostEqual(p["ber"],p["bit_errors"]/p["n_bits"])
            self.assertEqual(sweep_confidence(p),{k:p[k] for k in sweep_confidence(p)})


if __name__=="__main__":
    unittest.main()

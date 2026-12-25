"""RF/physical simulator checks, including independent numerical benchmarks."""
import json
from dataclasses import replace
from pathlib import Path
import unittest
import numpy as np
from projects.project02_rf_link_budget.rf_link import (
    RFConfig, NAMES, N0_DBM_HZ, dbm_to_w, w_to_dbm, eirp_dbm, fspl_db,
    path_loss_db, noise_density, noise_floor_dbm, link_state,
    sensitivity_dbm, max_distance, evaluate, compare_fixed_rate
)
from projects.project02_rf_link_budget.end_to_end import simulate, choose_mode, run_adaptive
from shared_phy.adaptation import calculate_thresholds

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"projects/project02_rf_link_budget"
CFG=RFConfig()
TH=calculate_thresholds(.001)

class RFTests(unittest.TestCase):
    def test_power_reference(self):
        for p in [-110,-30,0,20,30]:
            self.assertAlmostEqual(w_to_dbm(dbm_to_w(p)),p)
        self.assertAlmostEqual(eirp_dbm(20,3,1),22)
        self.assertAlmostEqual(dbm_to_w(20),.1)

    def test_path_loss(self):
        self.assertAlmostEqual(fspl_db(2.4e9,1),40.0520080561,places=8)
        self.assertAlmostEqual(path_loss_db(2.4e9,100,3),100.0520080561,places=8)
        self.assertAlmostEqual(path_loss_db(2.4e9,100,3)-path_loss_db(2.4e9,10,3),30)
        self.assertAlmostEqual(path_loss_db(5e9,100,3)-path_loss_db(2.4e9,100,3),20*np.log10(5/2.4))

    def test_exact_noise(self):
        self.assertAlmostEqual(N0_DBM_HZ,-173.975187194228,places=8)
        self.assertAlmostEqual(noise_floor_dbm(5,20e6),-95.96488723759,places=8)
        self.assertAlmostEqual(noise_density(5)/1.2661386918778057e-20,1,places=12)

    def test_reference_link(self):
        s=link_state(100)
        self.assertAlmostEqual(s.pr_dbm,-77.0520080561,places=8)
        self.assertAlmostEqual(s.rf_snr_db,18.91287918147,places=8)
        self.assertAlmostEqual(s.esn0_db,21.92317913811,places=8)
        self.assertAlmostEqual(s.esn0_db-s.rf_snr_db,10*np.log10(2))
        self.assertAlmostEqual(s.esn0_db-s.ebn0_db(16),10*np.log10(4))

    def test_bandwidth_and_rate(self):
        s=link_state(100)
        wide=link_state(100,replace(CFG,noise_bandwidth_hz=40e6))
        fast=link_state(100,replace(CFG,symbol_rate=20e6))
        self.assertAlmostEqual(s.esn0_db,wide.esn0_db)
        self.assertAlmostEqual(s.rf_snr_db-wide.rf_snr_db,10*np.log10(2))
        self.assertAlmostEqual(s.esn0_db-fast.esn0_db,10*np.log10(2))

    def test_link_levers(self):
        p=link_state(100)
        higher=link_state(100,replace(CFG,eirp_dbm=25))
        nf=link_state(100,replace(CFG,nf_db=2))
        self.assertAlmostEqual(higher.esn0_db-p.esn0_db,3)
        self.assertAlmostEqual(nf.esn0_db,higher.esn0_db)
        self.assertAlmostEqual(max_distance(16,replace(CFG,eirp_dbm=25))/max_distance(16),10**.1)

    def test_sensitivity(self):
        for M,expected in zip(NAMES,[-92.185664582,-89.175364625,-82.432186109,-76.426178893]):
            with self.subTest(M=M):
                self.assertAlmostEqual(sensitivity_dbm(M,CFG,TH),expected,places=7)

    def test_coverage_roundtrip(self):
        for M,d_expected in zip(NAMES,[148.293421,117.700566,70.146488,44.239040]):
            with self.subTest(M=M):
                d=max_distance(M,CFG,TH)
                self.assertAlmostEqual(d,d_expected,places=5)
                self.assertAlmostEqual(evaluate(M,d,CFG,thresholds=TH)["residual_margin_db"],0,places=10)
                self.assertTrue(evaluate(M,d,CFG,thresholds=TH)["feasible"])
                self.assertFalse(evaluate(M,d*1.0001,CFG,thresholds=TH)["feasible"])
                self.assertEqual(choose_mode(link_state(d),CFG,TH),M)
        self.assertIsNone(max_distance(64,replace(CFG,eirp_dbm=-200),TH))

    def test_fixed_rate(self):
        r=compare_fixed_rate(40,100)
        for a,b in zip(r,[50,25,12.5,8.333333333333333]):
            self.assertAlmostEqual(a["rate_mbps"],40)
            self.assertAlmostEqual(a["bandwidth_mhz"],b)
        self.assertAlmostEqual(r[0]["sensitivity_dbm"],r[1]["sensitivity_dbm"])
        self.assertFalse(any(a["feasible"] for a in r))
        self.assertAlmostEqual(r[2]["residual_margin_db"],-4.619821947,places=7)
        improved=replace(CFG,symbol_rate=20e6,nf_db=4)
        self.assertTrue(evaluate(4,100,improved,25e6)["feasible"])
        self.assertFalse(evaluate(4,100,improved,20e6)["feasible"])

    def test_invalid_inputs(self):
        for kwargs in [dict(frequency_hz=0),dict(nf_db=-1),dict(reserve_db=-1),dict(rolloff=1.1),dict(symbol_rate=0),dict(noise_bandwidth_hz=0),dict(eirp_dbm=float("nan")),dict(target_ber=.5),dict(path_exponent=0)]:
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError): RFConfig(**kwargs)
        with self.assertRaises(ValueError): link_state(.5)
        with self.assertRaises(ValueError): w_to_dbm(0)
        with self.assertRaises(ValueError): compare_fixed_rate(0,100)
        with self.assertRaises(ValueError): max_distance(8)

class MonteCarloTests(unittest.TestCase):
    def test_boundary_validation(self):
        for M in NAMES:
            with self.subTest(M=M):
                d=max_distance(M,replace(CFG,reserve_db=0),TH)
                link=link_state(d,CFG)
                a=simulate(M,link)
                self.assertAlmostEqual(a["ber_theory"],.001,places=11)
                self.assertAlmostEqual(a["n0_sim"]/link.n0,1,places=12)
                self.assertLess(abs(a["n0_emp"]/link.n0-1),.02)
                self.assertLess(abs(a["evm"]/a["evm_theory"]-1),.02)
                self.assertLess(abs(a["ber"]-a["ber_theory"]),4*a["se"])

    def test_forced_and_inactive(self):
        q=run_adaptive(100,n_symbols=200_000)
        self.assertEqual(q["M"],4)
        self.assertEqual(q["rate_mbps"],20)
        self.assertEqual(q["errors"],0)
        self.assertAlmostEqual(q["upper"],1.497854918818187e-5,places=15)
        idle=run_adaptive(150)
        self.assertEqual(idle["M"],0)
        self.assertIsNone(idle["ber"])
        self.assertIsNone(idle["evm"])
        self.assertEqual(idle["n_bits"],0)

    def test_saved_trials_metadata(self):
        data=json.loads((PROJECT/"results/results.json").read_text())
        all_trials=[r for key in ["forced","boundary","sweep"] for r in data[key]]
        self.assertEqual(len(all_trials),36)
        self.assertEqual(sum(r["n_bits"] for r in all_trials),23_400_000)
        self.assertEqual(set(data["thresholds"]),{"0.01","0.001","0.0001","0.00001"})
        for r in all_trials:
            with self.subTest(M=r["M"],distance=r["distance_m"]):
                self.assertEqual(r["ber"],r["errors"]/r["n_bits"])
                self.assertEqual(r["upper"] is not None,r["errors"]==0)
                self.assertEqual(r["lower95"] is None,r["errors"]==0)

if __name__=="__main__":unittest.main()

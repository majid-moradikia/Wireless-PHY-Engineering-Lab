import unittest
import numpy as np
from src.link_budget import budget,margin_db,qpsk_threshold_db
from src.channel import *
from src.fading import *
from src.modem import *
from src.receiver import *
from src.metrics import *
from src.simulator import flat,selective,aging

class Models(unittest.TestCase):
    def test_reference_budget(self):
        b=budget()
        self.assertAlmostEqual(b["pr_dbm"],-77.0520080561,9)
        self.assertAlmostEqual(b["esn0_db"],21.9231791381,8)
        self.assertAlmostEqual(qpsk_threshold_db(),6.7895226124,8)
        self.assertAlmostEqual(margin_db(),12.123356569,8)
    def test_modem(self):
        b=np.array([[0,0],[0,1],[1,0],[1,1]],dtype=np.uint8)
        x=modulate(b);np.testing.assert_array_equal(demodulate(x),b)
        self.assertAlmostEqual(np.mean(np.abs(x)**2),1)
    def test_invalid_inputs(self):
        for invalid in ([[.5,1]],[[257,0]],1):
            with self.assertRaises(ValueError):modulate(invalid)
        with self.assertRaises(ValueError):budget(float("nan"))
        with self.assertRaises(ValueError):flat(D=1)
    def test_noise(self):
        w=awgn((100000,),.2,np.random.default_rng(1))
        self.assertAlmostEqual(np.mean(np.abs(w)**2),.2,places=2)
    def test_cfr_two_path(self):
        np.testing.assert_allclose(np.abs(cfr([0,5e6],[0,100e-9],[1,.5])),[1.5,.5])
    def test_pdp(self):
        mean,rms,spread=pdp_stats(DELAYS_NS*1e-9,POWERS)
        self.assertAlmostEqual(mean*1e9,71.4285714,5)
        self.assertAlmostEqual(rms*1e9,103.0157507,5)
        self.assertAlmostEqual(spread*1e9,300)
    def test_coherence_bw(self):
        self.assertAlmostEqual(coherence_bw(.9)/1e6,.714,3)
        self.assertAlmostEqual(coherence_bw(.5)/1e6,3.968,3)
    def test_freq_corr(self):
        self.assertAlmostEqual(abs(freq_corr(0)),1)
        self.assertIsNone(coherence_bw(.5,[0],[1]))
    def test_convolution(self):
        h=np.array([.7,0,.4j]);x=np.array([1+1j,2,-1j])
        np.testing.assert_allclose(convolution_matrix(3,[0,2],[.7,.4j])@x,np.convolve(h,x))
    def test_fading_power(self):
        for model in ("rayleigh","rician","nakagami"):
            h=generate_fading(model,200000,np.random.default_rng(2026))
            self.assertLess(abs(np.mean(abs(h)**2)-1),.02)
    def test_cdf_limits(self):
        x=np.linspace(0,3,30)
        np.testing.assert_allclose(gain_cdf(x,"rayleigh"),gain_cdf(x,"rician",-np.inf))
        np.testing.assert_allclose(gain_cdf(x,"rayleigh"),gain_cdf(x,"nakagami",m=1))
    def test_shadow(self):
        self.assertAlmostEqual(shadow_outage(margin_db(),6),.02166269621,8)
        self.assertAlmostEqual(combined_outage(margin_db(),6),.1180901743,8)
    def test_temporal(self):
        t=np.arange(81)*.00025;h=temporal_fading(t,n_realizations=8192)
        r=np.mean(h*np.conj(h[:,0,None]),axis=0)/np.mean(abs(h[:,0])**2)
        self.assertLess(np.sqrt(np.mean(abs(r-time_corr(t))**2)),.025)
    def test_mrc_limit(self):
        self.assertAlmostEqual(ber_mrc(10,1),ber_rayleigh(10),12)
        self.assertAlmostEqual(ber_mrc(100,2),.0000725640853,12)
        self.assertLess(outage_mrc(.1,2),outage_sc(.1,2))
    def test_mmse(self):
        H=convolution_matrix(8,[0,1,3],np.sqrt(POWERS))
        np.testing.assert_allclose(mmse_weights(H,0)@H,np.eye(8),atol=1e-12)
    def test_selective_symbol_rate(self):
        from src.link_budget import LinkConfig
        with self.assertRaisesRegex(ValueError,"integer symbol"):
            selective(B=2,n=8,cfg=LinkConfig(symbol_rate=12e6))
        self.assertEqual(selective(B=2,n=8,cfg=LinkConfig(symbol_rate=20e6))["MMSE"]["bits"],32)
    def test_aging(self):
        self.assertAlmostEqual(aging_ber(100,1),ber_rayleigh(50))
        self.assertAlmostEqual(aging_ber(100,0),.5)
    def test_reproducible(self):
        self.assertEqual(flat(D=100,S=16),flat(D=100,S=16))
    def test_zero_upper(self):
        self.assertAlmostEqual(zero_error_upper(2_000_000),1.497865e-6,11)
if __name__=="__main__":unittest.main()

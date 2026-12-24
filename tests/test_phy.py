import unittest
import numpy as np
from shared_phy import (modulate, demodulate, constellation, add_awgn, ebn0_to_esn0,
                        ber, evm, ber_reference, ber_approx, select_modulation, required_esn0)


class TestPHY(unittest.TestCase):
    def test_all_symbols_noiseless_and_power(self):
        for M in (2, 4, 16, 64):
            with self.subTest(M=M):
                s, labels = constellation(M)
                self.assertEqual(len(np.unique(s)), M)
                np.testing.assert_array_equal(demodulate(s, M), labels.ravel())
                self.assertAlmostEqual(np.mean(np.abs(s)**2), 1.0, places=12)

    def test_gray_nearest_neighbors(self):
        for M in (4, 16, 64):
            with self.subTest(M=M):
                s, labels = constellation(M)
                d = np.abs(s[:, None] - s[None, :])
                dm = np.min(d[d > 0])
                i, j = np.where(np.isclose(d, dm, rtol=1e-8, atol=1e-9))
                self.assertTrue(np.all(np.sum(labels[i] != labels[j], axis=1) == 1))

    def test_known_mapping(self):
        self.assertEqual(modulate(np.array([0, 1], dtype=np.uint8), 2).tolist(), [-1+0j, 1+0j])
        np.testing.assert_allclose(modulate([0,0,1,1],16), [(-3+1j)/np.sqrt(10)])
        np.testing.assert_allclose(modulate([0,1,1,1,1,0],64), [(-3+1j)/np.sqrt(42)])

    def test_noise_statistics(self):
        n = add_awgn(np.zeros(400000), 10, np.random.default_rng(17))
        self.assertAlmostEqual(np.var(n.real), 0.05, delta=0.001)
        self.assertAlmostEqual(np.var(n.imag), 0.05, delta=0.001)
        self.assertAlmostEqual(np.mean(np.abs(n)**2), 0.1, delta=0.002)
        self.assertLess(abs(np.mean(n)), 0.003)

    def test_evm_and_ber(self):
        self.assertEqual(ber([0,1,1], [0,0,1])["errors"], 1)
        self.assertEqual(evm([1+0j], [1+0j])["evm_linear"], 0)
        self.assertAlmostEqual(evm([1+0j], [1+0.1j])["evm_percent"], 10.0)
        s = constellation(4)[0]
        y = add_awgn(np.tile(s, 50000), 20, np.random.default_rng(1))
        self.assertAlmostEqual(evm(np.tile(s, 50000), y)["evm_percent"], 10.0, delta=0.15)

    def test_snr_conversion(self):
        self.assertAlmostEqual(float(ebn0_to_esn0(10, 4)), 13.01029995664, places=8)
        self.assertAlmostEqual(ber_reference(2, 6), 0.00238829078, places=10)
        self.assertAlmostEqual(ber_reference(4, 6 + 10*np.log10(2)), ber_reference(2, 6))

    def test_qam_reference(self):
        for M in (16,64):
            self.assertGreater(ber_reference(M, -15), 0.4)
            self.assertLessEqual(ber_reference(M, -15), 0.51)
            self.assertAlmostEqual(ber_reference(M, 25), float(ber_approx(M,25)), delta=1e-9)
        self.assertGreater(ber_reference(64, 0), float(ber_approx(64, 0)))

    def test_monte_carlo_baselines(self):
        for M in (2,4,16,64):
            with self.subTest(M=M):
                rng=np.random.default_rng(71+M)
                b=rng.integers(0,2,240000)
                s=modulate(b,M)
                r=add_awgn(s,8,rng)
                errors=(b!=demodulate(r,M)).reshape(-1,int(np.log2(M))).mean(axis=1)
                se=errors.std(ddof=1)/np.sqrt(len(errors))
                self.assertLess(abs(errors.mean()-ber_reference(M,8)), max(5*se, 1e-4))

    def test_adaptation(self):
        self.assertEqual([select_modulation(s) for s in [0,8,12,18,24]], [None,2,4,16,64])
        self.assertAlmostEqual(required_esn0(2, 1e-3), 6.7895226, places=6)
        for M in (16,64):
            d=required_esn0(M, 1e-3, exact=True)
            self.assertAlmostEqual(ber_reference(M,d), 1e-3, places=10)

    def test_invalid_inputs(self):
        for fn,args in [(modulate,([0,1,2],2)),(modulate,([0,1,0],4)),
                        (demodulate,([],2)),(ber,([1],[0,1])),(evm,([0],[1])),
                        (add_awgn,([1],float("nan")))]:
            with self.subTest(fn=fn.__name__), self.assertRaises(ValueError):
                fn(*args)

if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Known-value tests for entropy_stats. Run with:  python3 -m unittest -v"""
import random
import unittest

from entropy_stats import (
    chi_square_uniform,
    histogram,
    mean_byte,
    runs_test,
    shannon_entropy,
    summarize,
)

UNIFORM = bytes(range(256)) * 16  # every byte value exactly 16 times, n = 4096


class TestShannonEntropy(unittest.TestCase):
    def test_single_repeated_byte_is_zero(self):
        self.assertEqual(shannon_entropy(bytes([7]) * 1000), 0.0)

    def test_uniform_is_eight_bits(self):
        self.assertAlmostEqual(shannon_entropy(UNIFORM), 8.0, places=9)

    def test_empty_is_zero(self):
        self.assertEqual(shannon_entropy(b""), 0.0)

    def test_two_equally_likely_values_is_one_bit(self):
        self.assertAlmostEqual(shannon_entropy(bytes([0, 255]) * 500), 1.0, places=9)


class TestChiSquareUniform(unittest.TestCase):
    def test_perfectly_uniform_is_zero(self):
        self.assertEqual(chi_square_uniform(UNIFORM), 0.0)

    def test_single_repeated_byte_is_huge(self):
        # n = 2560 all one value: chi2 = (n - n/256)^2/(n/256) + 255*(n/256) = 652800
        self.assertGreater(chi_square_uniform(bytes([3]) * 2560), 100_000)

    def test_seeded_random_in_healthy_range(self):
        rng = random.Random(42)
        sample = bytes(rng.randrange(256) for _ in range(100_000))
        chi2 = chi_square_uniform(sample)
        self.assertTrue(150 < chi2 < 400, f"chi2 out of healthy range: {chi2}")


class TestMeanByte(unittest.TestCase):
    def test_uniform_mean_is_ideal(self):
        self.assertEqual(mean_byte(UNIFORM), 127.5)

    def test_empty_is_zero(self):
        self.assertEqual(mean_byte(b""), 0.0)


class TestRunsTest(unittest.TestCase):
    def test_constant_bytes_have_one_run(self):
        result = runs_test(bytes([200]) * 100)
        self.assertEqual(result["runs"], 1)
        self.assertEqual(result["transition_ratio"], 0.0)

    def test_alternating_bytes_have_max_runs(self):
        result = runs_test(bytes([0, 255]) * 50)
        self.assertEqual(result["runs"], 100)
        self.assertEqual(result["transition_ratio"], 1.0)

    def test_bits_input(self):
        result = runs_test([0, 1, 1, 0, 1])
        self.assertEqual(result["n"], 5)
        self.assertEqual(result["runs"], 4)

    def test_seeded_random_z_score_unremarkable(self):
        rng = random.Random(1234)
        sample = bytes(rng.randrange(256) for _ in range(50_000))
        result = runs_test(sample)
        self.assertLess(abs(result["z_score"]), 3.0)
        self.assertTrue(0.45 < result["transition_ratio"] < 0.55)


class TestHistogramAndSummarize(unittest.TestCase):
    def test_histogram_uniform(self):
        self.assertEqual(histogram(UNIFORM, 16), [256] * 16)

    def test_summarize_uniform_values(self):
        s = summarize(UNIFORM)
        self.assertEqual(s["n"], 4096)
        self.assertAlmostEqual(s["entropy_bits_per_byte"], 8.0, places=9)
        self.assertEqual(s["chi_square"], 0.0)
        self.assertEqual(s["mean_byte"], 127.5)
        # Perfectly uniform chi2 = 0 is outside the 180-330 "excellent" band,
        # so the verdict falls to the entropy-based "Fair" branch by design.
        self.assertIn("Fair", s["verdict"])

    def test_summarize_tiny_sample(self):
        s = summarize(b"\x01\x02\x03")
        self.assertIn("Insufficient sample", s["verdict"])


if __name__ == "__main__":
    unittest.main()

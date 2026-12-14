"""Focused tests for BB84 circuit execution and security logic."""

from __future__ import annotations

import unittest

import numpy as np

from encryption import encrypt_and_decrypt
from key_sifting import choose_verification_positions, sift_key
from noise_model import NoiseSettings
from quantum_engine import run_bb84_experiment
from security_analysis import analyze_sample


class BB84ProtocolTests(unittest.TestCase):
    def test_ideal_channel_without_eve_has_zero_qber(self):
        result = run_bb84_experiment(256, eve_probability=0, seed=2026)
        self.assertEqual(result.full_qber_percent, 0.0)
        self.assertTrue(result.verification.accepted)
        self.assertEqual(result.remaining_alice_key, result.remaining_bob_key)

    def test_intercept_resend_qber_approaches_expected_rates(self):
        half_intercept = run_bb84_experiment(
            2048, eve_probability=0.5, sample_fraction=0.35, seed=81
        )
        full_intercept = run_bb84_experiment(
            2048, eve_probability=1.0, sample_fraction=0.35, seed=82
        )
        self.assertIsNotNone(half_intercept.full_qber_percent)
        self.assertIsNotNone(full_intercept.full_qber_percent)
        self.assertLessEqual(abs(half_intercept.full_qber_percent - 12.5), 3.5)
        self.assertLessEqual(abs(full_intercept.full_qber_percent - 25.0), 3.5)
        self.assertGreater(full_intercept.verification.qber_percent, 11.0)
        self.assertFalse(full_intercept.verification.accepted)
        self.assertEqual(full_intercept.eve_intercepted_count, 2048)
        self.assertTrue(all(result is not None for result in full_intercept.eve_results))

    def test_basis_sifting_retains_about_half(self):
        result = run_bb84_experiment(1024, eve_probability=0, seed=110)
        retained_fraction = result.sifted_length / result.n_qubits
        self.assertGreater(retained_fraction, 0.4)
        self.assertLess(retained_fraction, 0.6)

    def test_noisy_channel_without_eve_has_measurable_errors(self):
        result = run_bb84_experiment(
            512,
            eve_probability=0,
            noise=NoiseSettings(
                depolarizing_probability=0.01,
                readout_probability=0.02,
            ),
            seed=410,
        )
        self.assertGreater(result.full_qber_percent, 0.0)
        self.assertLess(result.full_qber_percent, 15.0)

    def test_verification_bits_are_removed_and_not_the_entire_key(self):
        rng = np.random.default_rng(42)
        positions = choose_verification_positions(list(range(20)), 0.2, rng)
        self.assertGreater(len(positions), 0)
        self.assertLess(len(positions), 20)
        matching, alice_key, bob_key = sift_key(
            [0, 1, 0, 1], ["Z", "Z", "X", "X"], ["Z", "X", "X", "Z"], [0, 1, 1, 1]
        )
        self.assertEqual(matching, [0, 2])
        self.assertEqual(alice_key, [0, 0])
        self.assertEqual(bob_key, [0, 1])

    def test_invalid_inputs_and_insufficient_one_time_pad_key(self):
        with self.assertRaises(ValueError):
            run_bb84_experiment(0)
        with self.assertRaises(ValueError):
            run_bb84_experiment(16, eve_probability=1.1)
        with self.assertRaises(ValueError):
            analyze_sample([0], [0, 1])
        with self.assertRaisesRegex(ValueError, "Insufficient key"):
            encrypt_and_decrypt("message", [0] * 8)

    def test_one_time_pad_recovers_utf8_message(self):
        message = "BB84 café"
        message_bits, ciphertext, recovered = encrypt_and_decrypt(
            message, [index % 2 for index in range(256)]
        )
        self.assertEqual(len(ciphertext), len(message_bits))
        self.assertNotEqual(ciphertext, message_bits)
        self.assertEqual(recovered, message)

    def test_no_verification_sample_is_not_accepted(self):
        result = run_bb84_experiment(1, seed=7)
        self.assertEqual(result.verification.checked_bits, 0)
        self.assertIsNone(result.verification.qber_percent)
        self.assertFalse(result.verification.accepted)


if __name__ == "__main__":
    unittest.main()

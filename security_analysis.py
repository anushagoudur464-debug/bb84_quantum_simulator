"""QBER calculation and security-threshold decisions."""

from __future__ import annotations

from dataclasses import dataclass


SECURITY_THRESHOLD_PERCENT = 11.0


@dataclass(frozen=True)
class SecurityAnalysis:
    checked_bits: int
    errors: int
    qber_percent: float | None
    accepted: bool


def analyze_sample(alice_bits: list[int], bob_bits: list[int]) -> SecurityAnalysis:
    """Calculate sample QBER and apply the handbook's 11% threshold."""
    if len(alice_bits) != len(bob_bits):
        raise ValueError("Verification keys must have equal lengths.")
    if not alice_bits:
        return SecurityAnalysis(checked_bits=0, errors=0, qber_percent=None, accepted=False)

    errors = sum(alice != bob for alice, bob in zip(alice_bits, bob_bits))
    qber = 100.0 * errors / len(alice_bits)
    return SecurityAnalysis(
        checked_bits=len(alice_bits),
        errors=errors,
        qber_percent=qber,
        accepted=qber <= SECURITY_THRESHOLD_PERCENT,
    )

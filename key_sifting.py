"""Basis comparison and public-verification sample selection."""

from __future__ import annotations

import numpy as np

def sift_key(
    alice_bits: list[int],
    alice_bases: list[str],
    bob_bases: list[str],
    bob_results: list[int],
) -> tuple[list[int], list[int], list[int]]:
    """Return matching positions and the corresponding Alice/Bob sifted keys."""
    lengths = {len(alice_bits), len(alice_bases), len(bob_bases), len(bob_results)}
    if len(lengths) != 1:
        raise ValueError("Bits, bases, and measurement results must have equal lengths.")

    matching = [
        index
        for index, (alice_basis, bob_basis) in enumerate(zip(alice_bases, bob_bases))
        if alice_basis == bob_basis
    ]
    return (
        matching,
        [alice_bits[index] for index in matching],
        [bob_results[index] for index in matching],
    )


def choose_verification_positions(
    matching_positions: list[int],
    sample_fraction: float,
    rng: np.random.Generator,
) -> list[int]:
    """Select a random, proper subset of sifted positions for public checking."""
    if not 0.0 < sample_fraction < 1.0:
        raise ValueError("The verification sample fraction must be between 0 and 1.")
    if len(matching_positions) < 2:
        return []

    sample_size = min(
        len(matching_positions) - 1,
        max(1, int(round(len(matching_positions) * sample_fraction))),
    )
    return sorted(
        rng.choice(matching_positions, size=sample_size, replace=False).tolist()
    )

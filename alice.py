"""Alice's random bit and basis generation for BB84."""

from __future__ import annotations

import numpy as np


def generate_alice_data(
    n_qubits: int, rng: np.random.Generator
) -> tuple[list[int], list[str]]:
    """Generate Alice's uniformly random bits and Z/X preparation bases."""
    if n_qubits < 1:
        raise ValueError("The number of qubits must be a positive integer.")

    bits = rng.integers(0, 2, size=n_qubits).tolist()
    bases = rng.choice(["Z", "X"], size=n_qubits).tolist()
    return bits, bases

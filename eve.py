"""Intercept-resend attack choices for Eve."""

from __future__ import annotations

import numpy as np


def select_interceptions(
    n_qubits: int, probability: float, rng: np.random.Generator
) -> tuple[list[bool], list[str]]:
    """Choose intercepted positions and Eve's independent random bases."""
    if n_qubits < 1:
        raise ValueError("The number of qubits must be a positive integer.")
    if not 0.0 <= probability <= 1.0:
        raise ValueError("Interception probability must be between 0 and 1.")

    intercepted = (rng.random(n_qubits) < probability).tolist()
    bases = rng.choice(["Z", "X"], size=n_qubits).tolist()
    return intercepted, bases

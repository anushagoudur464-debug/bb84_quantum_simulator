"""Bob's independently randomized measurement basis selection."""

from __future__ import annotations

import numpy as np
from qiskit import QuantumCircuit


def generate_bob_bases(n_qubits: int, rng: np.random.Generator) -> list[str]:
    """Choose one random Z/X measurement basis for each received qubit."""
    if n_qubits < 1:
        raise ValueError("The number of qubits must be a positive integer.")
    return rng.choice(["Z", "X"], size=n_qubits).tolist()


def apply_measurement_basis(
    circuit: QuantumCircuit, qubit: int, basis: str
) -> None:
    """Rotate X-basis states into Z before computational-basis measurement."""
    if basis == "X":
        circuit.h(qubit)
    elif basis != "Z":
        raise ValueError("A BB84 basis must be 'Z' or 'X'.")

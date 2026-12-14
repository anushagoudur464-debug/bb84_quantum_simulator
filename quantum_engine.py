"""BB84 circuit preparation, Aer execution, sifting, and QBER analysis."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

from alice import generate_alice_data
from bob import apply_measurement_basis, generate_bob_bases
from eve import select_interceptions
from key_sifting import choose_verification_positions, sift_key
from noise_model import NoiseSettings, build_noise_model
from security_analysis import (
    SECURITY_THRESHOLD_PERCENT,
    SecurityAnalysis,
    analyze_sample,
)


@dataclass(frozen=True)
class ExperimentResult:
    n_qubits: int
    eve_probability: float
    alice_bits: list[int]
    alice_bases: list[str]
    bob_bases: list[str]
    bob_results: list[int]
    intercepted: list[bool]
    eve_bases: list[str]
    eve_results: list[int | None]
    matching_positions: list[int]
    sifted_alice_key: list[int]
    sifted_bob_key: list[int]
    verification_positions: list[int]
    verification: SecurityAnalysis
    remaining_alice_key: list[int]
    remaining_bob_key: list[int]
    seed: int | None

    @property
    def sifted_length(self) -> int:
        return len(self.matching_positions)

    @property
    def full_qber_percent(self) -> float | None:
        if not self.sifted_alice_key:
            return None
        errors = sum(
            alice != bob
            for alice, bob in zip(self.sifted_alice_key, self.sifted_bob_key)
        )
        return 100.0 * errors / self.sifted_length

    @property
    def eve_intercepted_count(self) -> int:
        return sum(self.intercepted)

    def comparison_table(self) -> pd.DataFrame:
        """Create the requested per-qubit basis and status table."""
        matching = set(self.matching_positions)
        checked = set(self.verification_positions)
        rows = []
        for index in range(self.n_qubits):
            if index not in matching:
                status = "DISCARDED — BASES DIFFER"
            elif index in checked:
                status = (
                    "CHECKED — ERROR"
                    if self.alice_bits[index] != self.bob_results[index]
                    else "CHECKED — MATCH"
                )
            else:
                status = (
                    "SIFTED — ERROR"
                    if self.alice_bits[index] != self.bob_results[index]
                    else "SIFTED — MATCH"
                )
            rows.append(
                {
                    "Index": index,
                    "Alice's Bit": self.alice_bits[index],
                    "Alice's Basis": self.alice_bases[index],
                    "Bob's Basis": self.bob_bases[index],
                    "Bob's Result": self.bob_results[index],
                    "Status": status,
                }
            )
        return pd.DataFrame(rows)

    def eavesdropping_table(self) -> pd.DataFrame:
        """Create a per-qubit view of Eve's intercept and measurement choices."""
        return pd.DataFrame(
            [
                {
                    "Index": index,
                    "Intercepted": self.intercepted[index],
                    "Eve's Basis": self.eve_bases[index] if self.intercepted[index] else "—",
                    "Eve's Result": self.eve_results[index],
                    "Bob's Result": self.bob_results[index],
                }
                for index in range(self.n_qubits)
            ]
        )


def _prepare_state(circuit: QuantumCircuit, qubit: int, bit: int, basis: str) -> None:
    """Prepare |0>, |1>, |+>, or |-> using X and H gates."""
    if bit:
        circuit.x(qubit)
    if basis == "X":
        circuit.h(qubit)


def _run(circuit: QuantumCircuit, simulator: AerSimulator, rng: np.random.Generator):
    seed = int(rng.integers(0, np.iinfo(np.uint32).max, dtype=np.uint32))
    return simulator.run(
        circuit, shots=1, memory=True, seed_simulator=seed
    ).result().get_memory(circuit)[0]


def _eve_measurements(
    alice_bits: list[int],
    alice_bases: list[str],
    intercepted_positions: list[int],
    eve_bases: list[str],
    simulator: AerSimulator,
    rng: np.random.Generator,
) -> dict[int, int]:
    """Execute Eve's actual measurements and return their classical outcomes."""
    if not intercepted_positions:
        return {}

    count = len(intercepted_positions)
    circuit = QuantumCircuit(count, count)
    for classical_index, position in enumerate(intercepted_positions):
        qubit = classical_index
        _prepare_state(circuit, qubit, alice_bits[position], alice_bases[position])
        apply_measurement_basis(circuit, qubit, eve_bases[position])
        circuit.measure(qubit, classical_index)

    memory = _run(circuit, simulator, rng)
    return {
        position: int(memory[count - classical_index - 1])
        for classical_index, position in enumerate(intercepted_positions)
    }


def _bob_measurements(
    alice_bits: list[int],
    alice_bases: list[str],
    bob_bases: list[str],
    intercepted: list[bool],
    eve_bases: list[str],
    eve_results: dict[int, int],
    simulator: AerSimulator,
    rng: np.random.Generator,
) -> list[int]:
    """Prepare channel states, resend Eve's outcomes, and measure at Bob."""
    count = len(alice_bits)
    circuit = QuantumCircuit(count, count)
    for position in range(count):
        if intercepted[position]:
            _prepare_state(
                circuit,
                position,
                eve_results[position],
                eve_bases[position],
            )
        else:
            _prepare_state(circuit, position, alice_bits[position], alice_bases[position])
        apply_measurement_basis(circuit, position, bob_bases[position])
        circuit.measure(position, position)

    memory = _run(circuit, simulator, rng)
    return [int(memory[count - position - 1]) for position in range(count)]


def run_bb84_experiment(
    n_qubits: int,
    eve_probability: float = 0.0,
    noise: NoiseSettings | None = None,
    sample_fraction: float = 0.2,
    seed: int | None = None,
) -> ExperimentResult:
    """Run BB84 end-to-end on Qiskit Aer and return measured experiment data."""
    if n_qubits < 1:
        raise ValueError("The number of qubits must be a positive integer.")
    if not 0.0 <= eve_probability <= 1.0:
        raise ValueError("Interception probability must be between 0 and 1.")
    if not 0.0 < sample_fraction < 1.0:
        raise ValueError("The verification sample fraction must be between 0 and 1.")

    rng = np.random.default_rng(seed)
    alice_bits, alice_bases = generate_alice_data(n_qubits, rng)
    bob_bases = generate_bob_bases(n_qubits, rng)
    intercepted, eve_bases = select_interceptions(n_qubits, eve_probability, rng)

    noise_settings = noise or NoiseSettings()
    simulator = AerSimulator(
        method="matrix_product_state",
        noise_model=build_noise_model(noise_settings),
    )
    intercepted_positions = [
        index for index, is_intercepted in enumerate(intercepted) if is_intercepted
    ]
    eve_results = _eve_measurements(
        alice_bits,
        alice_bases,
        intercepted_positions,
        eve_bases,
        simulator,
        rng,
    )
    bob_results = _bob_measurements(
        alice_bits,
        alice_bases,
        bob_bases,
        intercepted,
        eve_bases,
        eve_results,
        simulator,
        rng,
    )

    matching, sifted_alice, sifted_bob = sift_key(
        alice_bits, alice_bases, bob_bases, bob_results
    )
    verification_positions = choose_verification_positions(
        matching, sample_fraction, rng
    )
    verification_set = set(verification_positions)
    verification = analyze_sample(
        [alice_bits[index] for index in verification_positions],
        [bob_results[index] for index in verification_positions],
    )
    remaining_positions = [index for index in matching if index not in verification_set]

    return ExperimentResult(
        n_qubits=n_qubits,
        eve_probability=eve_probability,
        alice_bits=alice_bits,
        alice_bases=alice_bases,
        bob_bases=bob_bases,
        bob_results=bob_results,
        intercepted=intercepted,
        eve_bases=eve_bases,
        eve_results=[eve_results.get(index) for index in range(n_qubits)],
        matching_positions=matching,
        sifted_alice_key=sifted_alice,
        sifted_bob_key=sifted_bob,
        verification_positions=verification_positions,
        verification=verification,
        remaining_alice_key=[alice_bits[index] for index in remaining_positions],
        remaining_bob_key=[bob_results[index] for index in remaining_positions],
        seed=seed,
    )


def security_threshold_percent() -> float:
    """Return the project's documented QBER security threshold."""
    return SECURITY_THRESHOLD_PERCENT

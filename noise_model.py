"""Qiskit Aer noise-model construction."""

from __future__ import annotations

from dataclasses import dataclass

from qiskit_aer.noise import NoiseModel, ReadoutError, depolarizing_error


@dataclass(frozen=True)
class NoiseSettings:
    """Single-qubit gate and readout error probabilities."""

    depolarizing_probability: float = 0.0
    readout_probability: float = 0.0

    def __post_init__(self) -> None:
        for name, probability in (
            ("Depolarizing", self.depolarizing_probability),
            ("Readout", self.readout_probability),
        ):
            if not 0.0 <= probability <= 1.0:
                raise ValueError(f"{name} probability must be between 0 and 1.")


def build_noise_model(settings: NoiseSettings) -> NoiseModel | None:
    """Build an Aer noise model, returning None when both errors are disabled."""
    if settings.depolarizing_probability == 0 and settings.readout_probability == 0:
        return None

    model = NoiseModel()
    if settings.depolarizing_probability:
        error = depolarizing_error(settings.depolarizing_probability, 1)
        model.add_all_qubit_quantum_error(error, ["h", "x"])
    if settings.readout_probability:
        probability = settings.readout_probability
        model.add_all_qubit_readout_error(
            ReadoutError([[1 - probability, probability], [probability, 1 - probability]])
        )
    return model

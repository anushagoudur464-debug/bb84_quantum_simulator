# BB84 Quantum Security Simulator

An interactive, intermediate-level educational application that simulates BB84
quantum key distribution, intercept-resend eavesdropping, basis sifting, QBER
security checks, and channel noise. The Streamlit dashboard runs real quantum
circuits through Qiskit Aer; measurement output is not hardcoded.

> **Educational use only.** This project is not a production QKD implementation
> or a production-ready encryption system. It does not provide authenticated
> classical communications, error correction, privacy amplification, or
> operational key management.

## Problem statement

BB84 lets two parties establish correlated key material by encoding random
bits in randomly selected quantum bases. A third party's measurement can
disturb those states. This project makes the protocol visible and lets students
observe how basis mismatches, intercept-resend attacks, and channel noise affect
the sifted key and its measured Quantum Bit Error Rate (QBER).

## Objectives

- Prepare Alice's random `Z`- and `X`-basis states using Qiskit `X` and `H`
  gates.
- Measure states in Bob's independently selected bases with Qiskit Aer.
- Simulate Eve's probabilistic intercept-resend attack using actual
  measurement outcomes and replacement states.
- Sift matching bases, publicly check only a random subset, and remove those
  revealed bits from the remaining key.
- Compare sample QBER with the handbook's 11% security threshold.
- Model depolarizing gate noise and readout noise with an Aer `NoiseModel`.
- Run repeated experiments, chart measured statistics, and export results.
- Demonstrate a one-time-pad XOR operation on a passing, matching remaining key.

## Quantum concepts

- **Computational (`Z`) basis:** `|0>` and `|1>`, representing bits 0 and 1.
- **Hadamard (`H`) basis:** `|+>` and `|->`; applying `H` before a
  computational-basis measurement implements an `X`-basis measurement.
- **Basis sifting:** Alice and Bob retain only positions where they used the
  same basis. For independent uniform choices, about half the transmissions
  remain.
- **Intercept-resend:** Eve measures a selected state in a random basis and
  sends a replacement state prepared from her measured bit and chosen basis.
  When Eve's and Alice's bases differ, the state can be disturbed.
- **QBER:** mismatches in a randomly disclosed sample divided by the number of
  checked bits. Disclosed bits are excluded from the remaining key.
- **Expected attack rates:** for an ideal channel the sifted-key error rate is
  approximately zero without Eve, approximately 12.5% at 50% interception,
  and approximately 25% at full interception. Finite trials fluctuate.

## System architecture

```text
Streamlit dashboard (app.py)
       |
       +-- Alice random bits/bases ------+
       +-- Eve interception choices -----+--> quantum_engine.py
       +-- Bob random bases -------------+        |
                                                Qiskit QuantumCircuit
                                                AerSimulator (MPS)
                                                     |
                         key_sifting.py <--- measurements
                              |
                      security_analysis.py
                              |
             visualizations.py / downloads / OTP demo
```

Each run builds and executes a batched quantum circuit. For intercepted states,
the simulator first executes Eve's measurement circuit; its classical outcomes
are then used to prepare the resend circuit that Bob measures. A matrix-product
state simulator is used so independent qubits at the supported 1024-qubit
scale do not require a dense `2^n` state vector.

## Project files

- `app.py` — Streamlit dashboard, controls, navigation, downloads, and OTP UI.
- `quantum_engine.py` — Qiskit circuits, Aer execution, experiment results,
  basis sifting, and integration of sample QBER analysis.
- `alice.py` — Generates Alice's random bits and encoding bases.
- `bob.py` — Generates Bob's independent bases and applies the `X`-basis
  measurement rotation.
- `eve.py` — Selects which states Eve intercepts and her random bases.
- `key_sifting.py` — Finds matching bases and chooses a proper verification
  subset.
- `security_analysis.py` — Computes checked-bit QBER and applies the 11%
  threshold.
- `noise_model.py` — Builds Aer depolarizing and readout error models.
- `encryption.py` — Validates and demonstrates UTF-8 one-time-pad XOR.
- `visualizations.py` — Creates the required Matplotlib charts.
- `tests/test_bb84.py` — Protocol, attack-rate, noise, validation, and key
  sampling tests.
- `requirements.txt` — Compatible Python package version ranges.

## Requirements

- Python 3.10 or newer
- Qiskit 2.x and Qiskit Aer
- NumPy, Pandas, Matplotlib, and Streamlit

Install the requirements in a virtual environment:

```powershell
cd bb84_quantum_simulator
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Python 3.14 was used to verify this project with Qiskit 2.6.3, Qiskit Aer
0.18.4, NumPy 2.5.5, Matplotlib 3.11.2, Streamlit 1.68.0, and Pandas 3.1.2.
The requirement ranges allow other compatible versions.

## Run the application

From the project directory:

```powershell
streamlit run app.py
```

Open the local URL printed by Streamlit (normally
`http://localhost:8501`). Select the qubit count, Eve probability, channel
mode, noise levels, and trial count in the sidebar, then press **Start
experiment**. The repeated sweep plus channel comparison runs actual
experiments and can take longer at 1024 qubits.

To run tests:

```powershell
python -m unittest discover -s tests -v
```

## Modules and dashboard workflow

1. **Alice:** generates random binary values and `Z`/`X` basis choices.
2. **Eve:** independently decides whether to intercept each qubit based on
   the configured probability. Eve's basis and measurement outcome determine
   the replacement state.
3. **Bob:** independently chooses a measurement basis. For `X`, the circuit
   applies `H` before measuring.
4. **Basis sifting:** positions with different bases are discarded.
5. **Security check:** a random 20% sample of sifted positions (at least one
   when possible, and never the entire sifted key) is publicly checked.
   The sample bits are removed from the remaining keys. A sample QBER above
   11% aborts the exchange.
6. **Channel experiments:** compare an ideal channel without Eve, a noisy
   channel without Eve, and a noisy channel with the configured Eve attack.
   A repeated sweep measures full sifted-key QBER at five Eve probabilities.
7. **OTP demonstration:** available only after a passing sample check and
   matching remaining Alice/Bob keys. A successful encryption consumes the
   key for the current run. Used-key fingerprints are tracked for the active
   Streamlit session, so rerunning the same reproducible seed cannot reuse
   identical key material; choose a fresh seed for a new one-use key.

The sidebar navigation opens Overview, Alice/Eve/Bob details, Security
analysis, Noise & analytics, and One-time pad. Experiment tables and
comparative trial summaries can be downloaded as CSV or JSON. The CSV/JSON
exports intentionally contain per-qubit experimental values; handle those
files as key-sensitive educational data.

## Testing and expected results

The automated tests execute Aer circuits and check:

- No Eve on an ideal channel produces zero measured sifted-key QBER for the
  fixed test seed.
- Sifting retains approximately half of transmitted positions.
- 50% and 100% interception approach 12.5% and 25% full sifted-key QBER;
  results are stochastic, so tests use a statistical tolerance.
- Configured noise produces a measurable error rate without Eve.
- Verification samples are proper subsets, and malformed inputs or
  insufficient OTP keys produce explicit errors.

Dashboard QBER is calculated from the public verification sample, so it can
differ from the full sifted-key QBER used for statistical plots. Small samples
can fluctuate around the threshold. Run more trials or increase the
transmission size to observe stable trends; the app does not force results to
match expected values.

## Limitations

- This is a simulator, not a connection to quantum hardware.
- The model has ideal classical communication and does not implement
  authentication, reconciliation/error correction, or privacy amplification.
- Sample QBER is statistical and does not establish a formal security proof.
- The educational OTP uses raw simulator-generated key bits; it is not a
  replacement for vetted cryptographic libraries or operational key
  distribution.
- Noise probabilities are configurable teaching parameters and are not tied
  to a specific physical device.

## Future enhancements

- Add authenticated classical-channel and error-correction demonstrations.
- Add privacy amplification and a full finite-key security analysis.
- Integrate hardware backends and device-calibrated noise profiles.
- Add saved experiment history, batch exports, and custom basis/noise models.

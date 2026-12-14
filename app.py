"""Streamlit dashboard for the BB84 quantum security simulator."""

from __future__ import annotations

import hashlib
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from encryption import encrypt_and_decrypt
from noise_model import NoiseSettings
from quantum_engine import ExperimentResult, run_bb84_experiment
from security_analysis import SECURITY_THRESHOLD_PERCENT
from visualizations import (
    plot_basis_comparison,
    plot_channel_comparison,
    plot_eve_sweep,
    plot_key_lengths,
    plot_security_threshold,
)


st.set_page_config(
    page_title="BB84 Quantum Security Simulator",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #0B1220; color: #E8EEF7; }
    [data-testid="stSidebar"] { background: #101A2B; border-right: 1px solid #263750; }
    [data-testid="stMetric"] {
        background: #111C2E; border: 1px solid #263750; padding: 16px;
        border-radius: 12px;
    }
    .hero {
        padding: 24px 28px; border: 1px solid #263750; border-radius: 16px;
        background: linear-gradient(115deg, #13223A, #102F4A);
        margin-bottom: 20px;
    }
    .hero h1 { color: #F4F7FB; margin: 0; font-size: 2rem; }
    .hero p { color: #AFC1D8; margin: 8px 0 0; }
    .workflow {
        display: flex; align-items: center; justify-content: space-around;
        flex-wrap: wrap; gap: 12px; padding: 18px; border-radius: 12px;
        background: #111C2E; border: 1px solid #263750;
    }
    .workflow span { color: #DCE7F5; font-weight: 600; }
    .workflow .arrow { color: #4DA3FF; font-size: 1.4rem; }
    .workflow .eve { color: #FFB454; font-size: .9rem; }
    .muted { color: #AFC1D8; }
    </style>
    """,
    unsafe_allow_html=True,
)


def _initialise_state() -> None:
    defaults = {
        "experiment_bundle": None,
        "otp_consumed": False,
        "otp_output": None,
        "used_otp_key_fingerprints": set(),
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _summary_frame(bundle: dict) -> pd.DataFrame:
    result: ExperimentResult = bundle["result"]
    return pd.DataFrame(
        [
            {
                "Transmitted qubits": result.n_qubits,
                "Sifted bits": result.sifted_length,
                "Verification bits": result.verification.checked_bits,
                "Verification errors": result.verification.errors,
                "Sample QBER (%)": result.verification.qber_percent,
                "Full sifted QBER (%)": result.full_qber_percent,
                "Eve probability (%)": result.eve_probability * 100,
                "Intercepted qubits": result.eve_intercepted_count,
                "Security accepted": result.verification.accepted,
                "Channel mode": bundle["channel_mode"],
                "Seed": result.seed,
            }
        ]
    )


def _key_fingerprint(key_bits: list[int]) -> str:
    """Create a non-reversible session marker to prevent deterministic key reuse."""
    key_material = "".join(str(bit) for bit in key_bits).encode("ascii")
    return hashlib.sha256(key_material).hexdigest()


def _make_downloads(bundle: dict) -> tuple[str, str]:
    result: ExperimentResult = bundle["result"]
    csv_data = result.comparison_table().to_csv(index=False)
    payload = {
        "summary": _summary_frame(bundle).replace({np.nan: None}).to_dict(orient="records")[0],
        "channel_comparison": bundle["channel_comparison"].to_dict(orient="records"),
        "eve_sweep": bundle["sweep"].to_dict(orient="records"),
        "transmission_table": result.comparison_table().to_dict(orient="records"),
        "note": "Educational simulation results. Do not treat generated key material as production cryptographic keys.",
    }
    return csv_data, json.dumps(payload, indent=2, allow_nan=False)


def _run_simulations(
    n_qubits: int,
    eve_probability: float,
    channel_mode: str,
    noise_settings: NoiseSettings,
    trials: int,
    seed: int | None,
) -> dict:
    active_noise = noise_settings if channel_mode == "Noisy" else NoiseSettings()
    result = run_bb84_experiment(
        n_qubits,
        eve_probability=eve_probability,
        noise=active_noise,
        seed=seed,
    )

    channel_cases = [
        ("Ideal · No Eve", 0.0, NoiseSettings()),
        ("Noisy · No Eve", 0.0, noise_settings),
        ("Noisy · Eve", eve_probability, noise_settings),
    ]
    comparison_rows = []
    for case_index, (label, probability, case_noise) in enumerate(channel_cases):
        case_seed = None if seed is None else seed + 100 + case_index
        case = run_bb84_experiment(
            n_qubits,
            eve_probability=probability,
            noise=case_noise,
            seed=case_seed,
        )
        comparison_rows.append(
            {
                "Scenario": label,
                "QBER (%)": case.full_qber_percent or 0.0,
            }
        )

    sweep_rows = []
    sweep_noise = active_noise
    for probability_index, probability in enumerate(np.linspace(0.0, 1.0, 5)):
        for trial in range(trials):
            trial_seed = (
                None
                if seed is None
                else seed + 1000 + probability_index * trials + trial
            )
            sample = run_bb84_experiment(
                n_qubits,
                eve_probability=float(probability),
                noise=sweep_noise,
                seed=trial_seed,
            )
            sweep_rows.append(
                {
                    "Eve interception (%)": probability * 100,
                    "Trial": trial + 1,
                    "QBER (%)": sample.full_qber_percent or 0.0,
                    "Sifted bits": sample.sifted_length,
                }
            )

    return {
        "result": result,
        "channel_mode": channel_mode,
        "noise_settings": noise_settings,
        "channel_comparison": pd.DataFrame(comparison_rows),
        "sweep": pd.DataFrame(sweep_rows),
        "trials": trials,
    }


_initialise_state()

with st.sidebar:
    st.markdown("## Experiment controls")
    page = st.selectbox(
        "Dashboard section",
        [
            "Overview",
            "Alice, Eve & Bob",
            "Security analysis",
            "Noise & analytics",
            "One-time pad",
        ],
    )
    n_qubits = st.selectbox("Transmitted qubits", [128, 256, 512, 1024], index=1)
    eve_percent = st.slider("Eve interception probability", 0, 100, 0, 1)
    channel_mode = st.radio("Active channel", ["Ideal", "Noisy"], horizontal=True)
    st.caption("Noise parameters used for the noisy-channel comparison.")
    depolarizing_percent = st.slider("Depolarizing error (%)", 0.0, 5.0, 0.5, 0.1)
    readout_percent = st.slider("Readout error (%)", 0.0, 5.0, 0.5, 0.1)
    trials = st.slider("Trials per Eve probability", 3, 8, 3)
    reproducible = st.checkbox("Use a reproducible random seed", value=True)
    seed_value = st.number_input("Random seed", min_value=0, max_value=2**31 - 1, value=42)
    start = st.button("▶  Start experiment", type="primary", width="stretch")
    reset = st.button("Reset experiment", width="stretch")

if reset:
    st.session_state["experiment_bundle"] = None
    st.session_state["otp_consumed"] = False
    st.session_state["otp_output"] = None
    st.rerun()

if start:
    selected_seed = int(seed_value) if reproducible else None
    settings = NoiseSettings(
        depolarizing_probability=depolarizing_percent / 100,
        readout_probability=readout_percent / 100,
    )
    with st.spinner(
        "Executing Qiskit Aer circuits and repeated statistical trials. "
        "Larger runs may take a little longer..."
    ):
        st.session_state["experiment_bundle"] = _run_simulations(
            n_qubits=n_qubits,
            eve_probability=eve_percent / 100,
            channel_mode=channel_mode,
            noise_settings=settings,
            trials=trials,
            seed=selected_seed,
        )
    result: ExperimentResult = st.session_state["experiment_bundle"]["result"]
    fingerprint = _key_fingerprint(result.remaining_alice_key)
    st.session_state["otp_consumed"] = (
        fingerprint in st.session_state["used_otp_key_fingerprints"]
    )
    st.session_state["otp_output"] = None
    st.rerun()

st.markdown(
    """
    <div class="hero">
      <h1>BB84 QUANTUM SECURITY SIMULATOR</h1>
      <p>Quantum Key Distribution and Eavesdropper Detection System.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

bundle = st.session_state["experiment_bundle"]
if bundle is None:
    st.info("Set your experiment controls and select **Start experiment** to execute BB84 circuits.")
    st.markdown(
        """
        <div class="workflow">
          <span>ALICE · prepare bits & bases</span><span class="arrow">→</span>
          <span>QUANTUM CHANNEL <span class="eve">↳ optional Eve intercept/resend</span></span>
          <span class="arrow">→</span><span>BOB · measure & sift</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        "Each run executes state preparation and measurement circuits on **Qiskit Aer**. "
        "Measurement results are not pre-generated."
    )
    st.stop()

result: ExperimentResult = bundle["result"]
status_label = (
    "SECURITY CHECK PASSED"
    if result.verification.accepted
    else "SECURITY ALERT — ABORT KEY EXCHANGE"
)

if page == "Overview":
    st.markdown("### Live experiment overview")
    columns = st.columns(5)
    columns[0].metric("Transmitted qubits", f"{result.n_qubits:,}")
    columns[1].metric("Sifted key length", f"{result.sifted_length:,}")
    qber_value = result.verification.qber_percent
    columns[2].metric("Sample QBER", "N/A" if qber_value is None else f"{qber_value:.2f}%")
    columns[3].metric("Eve probability", f"{result.eve_probability * 100:.0f}%")
    columns[4].metric("Security status", "PASS" if result.verification.accepted else "ABORT")

    st.markdown(
        """
        <div class="workflow">
          <span>ALICE · prepare bits & bases</span><span class="arrow">→</span>
          <span>QUANTUM CHANNEL <span class="eve">↳ optional Eve intercept/resend</span></span>
          <span class="arrow">→</span><span>BOB · measure & sift</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("")
    if result.verification.qber_percent is None:
        st.warning("Too few matching-basis bits to perform a non-empty public verification sample.")
    elif result.verification.accepted:
        st.success(f"{status_label}. The verification sample is at or below {SECURITY_THRESHOLD_PERCENT:g}%.")
    else:
        st.error(
            f"{status_label}. Sample QBER is {result.verification.qber_percent:.2f}%, "
            f"above the {SECURITY_THRESHOLD_PERCENT:g}% threshold."
        )

    if result.remaining_alice_key != result.remaining_bob_key:
        st.warning(
            "The unchecked remaining keys differ. Error correction is outside this simulator; "
            "the OTP demonstration is disabled for this run."
        )
    if result.verification.accepted:
        first, second = st.columns(2)
        with first:
            st.pyplot(plot_basis_comparison(result), clear_figure=True)
        with second:
            st.pyplot(plot_key_lengths(result), clear_figure=True)

elif page == "Alice, Eve & Bob":
    st.markdown("### Protocol participants")
    first, second, third = st.columns(3)
    first.metric("Alice bits prepared", result.n_qubits)
    second.metric("Eve intercepted", f"{result.eve_intercepted_count} qubits")
    third.metric("Bob measurements", len(result.bob_results))
    st.caption(
        "Eve measures selected qubits in independently chosen bases, then the simulator "
        "prepares replacement states from those actual measurement outcomes."
    )
    st.dataframe(result.comparison_table(), width="stretch", height=440)
    st.markdown("#### Eve's intercept-resend measurements")
    st.dataframe(result.eavesdropping_table(), width="stretch", height=320)
    st.download_button(
        "Download transmission table (CSV)",
        result.comparison_table().to_csv(index=False),
        file_name="bb84_transmission.csv",
        mime="text/csv",
    )

elif page == "Security analysis":
    st.markdown("### Basis sifting & intrusion detection")
    first, second, third, fourth = st.columns(4)
    first.metric("Matching bases", f"{result.sifted_length} / {result.n_qubits}")
    second.metric("Publicly checked", result.verification.checked_bits)
    third.metric("Sample errors", result.verification.errors)
    fourth.metric(
        "QBER",
        "N/A"
        if result.verification.qber_percent is None
        else f"{result.verification.qber_percent:.2f}%",
    )
    st.caption(
        "QBER = mismatched checked bits / checked bits × 100. Only a random subset is "
        "revealed, and those public-check bits are removed from the remaining key."
    )
    if result.verification.accepted:
        st.success(f"{status_label} · threshold {SECURITY_THRESHOLD_PERCENT:g}%")
    elif result.verification.qber_percent is None:
        st.warning("Security cannot be accepted without at least one verification bit.")
    else:
        st.error(f"{status_label} · threshold {SECURITY_THRESHOLD_PERCENT:g}%")
    st.pyplot(plot_security_threshold(result), clear_figure=True)
    st.dataframe(result.comparison_table(), width="stretch", height=440)

elif page == "Noise & analytics":
    st.markdown("### Channel noise and statistical analysis")
    st.caption(
        "Gate depolarization and readout errors are hardware/channel noise. Eve's "
        "intercept-resend attack adds basis-dependent disturbance; both effects can "
        "raise QBER, but only the attack is adversarial."
    )
    first, second = st.columns(2)
    with first:
        st.pyplot(plot_channel_comparison(bundle["channel_comparison"]), clear_figure=True)
    with second:
        st.pyplot(plot_eve_sweep(bundle["sweep"]), clear_figure=True)
    st.pyplot(plot_basis_comparison(result), clear_figure=True)
    st.dataframe(bundle["channel_comparison"], width="stretch")
    st.dataframe(bundle["sweep"], width="stretch")
    csv_data, json_data = _make_downloads(bundle)
    left, right = st.columns(2)
    left.download_button(
        "Download per-qubit results (CSV)",
        csv_data,
        file_name="bb84_results.csv",
        mime="text/csv",
    )
    right.download_button(
        "Download experiment and trials (JSON)",
        json_data,
        file_name="bb84_experiment.json",
        mime="application/json",
    )
    st.caption(
        "Exports include the generated per-qubit bit/basis table. Treat them as "
        "educational experiment data, not as protected key material."
    )

elif page == "One-time pad":
    st.markdown("### One-time pad encryption demonstration")
    st.warning(
        "Educational demonstration only — this is not production-ready encryption. "
        "It does not implement error correction or privacy amplification."
    )
    if not result.verification.accepted:
        st.error("Encryption is locked because the security check did not pass.")
    elif result.remaining_alice_key != result.remaining_bob_key:
        st.error("Encryption is locked because Alice and Bob's remaining keys differ.")
    elif not result.remaining_alice_key:
        st.error("No verified remaining key bits are available.")
    elif st.session_state["otp_consumed"]:
        st.info(
            "This key material was already used, including in an earlier run with "
            "the same reproducible seed. Change the seed for fresh key material."
        )
        if st.session_state["otp_output"]:
            output = st.session_state["otp_output"]
            st.code(output["ciphertext"], language="text")
            st.success(f"Recovered message: {output['recovered']}")
    else:
        key_size = len(result.remaining_alice_key)
        st.metric("Remaining key bits available", key_size)
        message = st.text_area(
            "Short message",
            max_chars=120,
            placeholder="Type a short UTF-8 message...",
        )
        required_bits = len(message.encode("utf-8")) * 8 if message else 0
        st.caption(f"Message length: {required_bits} key bits required.")
        if st.button("Encrypt and decrypt once", type="primary"):
            if required_bits > key_size:
                st.error(
                    f"Insufficient key: {key_size} bits available, {required_bits} required."
                )
            elif not message:
                st.error("Enter a non-empty message first.")
            else:
                _, ciphertext, recovered = encrypt_and_decrypt(
                    message, result.remaining_alice_key
                )
                st.session_state["otp_output"] = {
                    "ciphertext": ciphertext,
                    "recovered": recovered,
                }
                st.session_state["otp_consumed"] = True
                used_fingerprints = set(st.session_state["used_otp_key_fingerprints"])
                used_fingerprints.add(_key_fingerprint(result.remaining_alice_key))
                st.session_state["used_otp_key_fingerprints"] = used_fingerprints
                st.code(ciphertext, language="text")
                st.success(f"Recovered message: {recovered}")
                st.info("The key prefix used for this message is marked consumed for this run.")

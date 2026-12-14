"""Matplotlib charts for BB84 results and repeated trials."""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

from quantum_engine import ExperimentResult
from security_analysis import SECURITY_THRESHOLD_PERCENT


NAVY = "#0B1220"
BLUE = "#4DA3FF"
TEAL = "#36CFC9"
ORANGE = "#FFB454"


def _style(ax) -> None:
    ax.set_facecolor("#111C2E")
    ax.tick_params(colors="#D5DFEC")
    ax.xaxis.label.set_color("#D5DFEC")
    ax.yaxis.label.set_color("#D5DFEC")
    ax.title.set_color("#F4F7FB")
    for spine in ax.spines.values():
        spine.set_color("#33445E")
    ax.grid(axis="y", color="#33445E", alpha=0.45)


def plot_basis_comparison(result: ExperimentResult):
    labels = ["Same basis", "Different basis"]
    values = [
        result.sifted_length,
        result.n_qubits - result.sifted_length,
    ]
    figure, axis = plt.subplots(figsize=(6, 3.4), facecolor=NAVY)
    _style(axis)
    axis.bar(labels, values, color=[TEAL, BLUE])
    axis.set_ylabel("Qubits")
    axis.set_title("Alice and Bob basis comparison")
    figure.tight_layout()
    return figure


def plot_key_lengths(result: ExperimentResult):
    labels = ["Transmitted", "Sifted", "After verification"]
    values = [
        result.n_qubits,
        result.sifted_length,
        len(result.remaining_alice_key),
    ]
    figure, axis = plt.subplots(figsize=(6, 3.4), facecolor=NAVY)
    _style(axis)
    axis.bar(labels, values, color=[BLUE, TEAL, ORANGE])
    axis.set_ylabel("Bits")
    axis.set_title("Key length through the protocol")
    figure.tight_layout()
    return figure


def plot_eve_sweep(sweep: pd.DataFrame):
    figure, axis = plt.subplots(figsize=(7, 4), facecolor=NAVY)
    _style(axis)
    if not sweep.empty:
        summary = sweep.groupby("Eve interception (%)")["QBER (%)"].agg(["mean", "std"])
        x = summary.index.to_numpy(dtype=float)
        y = summary["mean"].to_numpy(dtype=float)
        error = summary["std"].fillna(0).to_numpy(dtype=float)
        axis.errorbar(x, y, yerr=error, marker="o", color=TEAL, capsize=4)
    axis.axhline(
        SECURITY_THRESHOLD_PERCENT,
        color=ORANGE,
        linestyle="--",
        label=f"Security threshold ({SECURITY_THRESHOLD_PERCENT:g}%)",
    )
    axis.set_xlabel("Eve interception probability (%)")
    axis.set_ylabel("Measured sifted-key QBER (%)")
    axis.set_title("QBER across repeated intercept-resend trials")
    axis.set_ylim(bottom=0)
    axis.legend(facecolor="#111C2E", labelcolor="#D5DFEC")
    figure.tight_layout()
    return figure


def plot_channel_comparison(comparison: pd.DataFrame):
    figure, axis = plt.subplots(figsize=(7, 4), facecolor=NAVY)
    _style(axis)
    if not comparison.empty:
        axis.bar(
            comparison["Scenario"],
            comparison["QBER (%)"],
            color=[BLUE, TEAL, ORANGE][: len(comparison)],
        )
    axis.set_ylabel("Measured sifted-key QBER (%)")
    axis.set_title("Ideal and noisy channel comparison")
    axis.tick_params(axis="x", labelrotation=15)
    axis.set_ylim(bottom=0)
    figure.tight_layout()
    return figure


def plot_security_threshold(result: ExperimentResult):
    qber = result.verification.qber_percent
    figure, axis = plt.subplots(figsize=(6, 2.8), facecolor=NAVY)
    _style(axis)
    axis.axvline(SECURITY_THRESHOLD_PERCENT, color=ORANGE, linestyle="--")
    if qber is not None:
        axis.barh(
            ["Verification sample"],
            [qber],
            color=TEAL if result.verification.accepted else "#FF5C70",
        )
    axis.set_xlabel("QBER (%)")
    axis.set_title("Sample QBER and abort threshold")
    axis.set_xlim(0, max(30, (qber or 0) + 2))
    figure.tight_layout()
    return figure

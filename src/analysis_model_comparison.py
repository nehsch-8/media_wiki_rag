#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.lines as mlines

# own, local imports
from src.config.config_paths import DATA_DIR

# -----------------------
# Configuration
# -----------------------
markers = {
    "gemma3:4b": "o",
    "gemma2:2b": "s",
    "phi4-mini": "^",
    "qwen3-instruct:4b": "D",
    "qwen3:4b": "X"
}

colors = {
    "gemma3:4b": "blue",
    "gemma2:2b": "green",
    "phi4-mini": "red",
    "qwen3-instruct:4b": "orange",
    "qwen3:4b": "purple"
}

# -----------------------
# General Helper Functions
# -----------------------
def load_data(filepath):
    data_frame = pd.read_csv(
        filepath,
        engine="python",
        on_bad_lines="warn",
        skipinitialspace=True
    )
    print("Columns:", data_frame.columns.tolist())
    return data_frame

def convert_to_bool(data_frame, cols):
    for col in cols:
        if col in data_frame.columns:
            data_frame[col] = data_frame[col].astype(str).str.lower().map({
                "true": True,
                "false": False
            })
    return data_frame

def zscore(s):
    return (s - s.mean()) / (s.std() + 1e-9)


# -----------------------
# Plot Helper Functions
# -----------------------
def plot_model_quality(data_frame, sys_prompt_type):
    subset = data_frame[data_frame["sys_prompt"] == sys_prompt_type]

    agg = subset.groupby("model").agg(
        score=("score", "mean"),
        url_rate=("source_url_provided", "mean"),
        info_rate=("info_available", "mean"),
    )

    ax = agg.plot(
        kind="bar",
        figsize=(12, 5),
        width=0.8
    )

    plt.title(f"Quality Signals - {sys_prompt_type}")
    plt.ylabel("Value (score / rate)")
    plt.xticks(rotation=45)
    plt.grid(axis="y", alpha=0.3)

    plt.legend(
        bbox_to_anchor=(1.02, 1),
        loc="upper left"
    )

    plt.tight_layout()
    plt.show()
    
    
def plot_model_performance(data_frame, sys_prompt_type):
    subset = data_frame[data_frame["sys_prompt"] == sys_prompt_type]

    agg = subset.groupby("model").agg(
     duration_min=("duration_s", lambda x: x.mean()/60.0),
     tokens_per_second=("tokens_per_second", "mean"),
     truncation_rate=("out_limit_reached", "mean")
    )

    ax = agg.plot(
     kind="bar",
     figsize=(12, 5),
     width=0.8
    )

    plt.title(f"Performance Signals - {sys_prompt_type}")
    plt.ylabel("Value (seconds / rate)")
    plt.xticks(rotation=45)
    plt.grid(axis="y", alpha=0.3)

    plt.legend(
     bbox_to_anchor=(1.02, 1),
     loc="upper left"
    )

    plt.tight_layout()
    plt.show()


def plot_heatmap(data_frame, sys_prompt_type):
    subset = data_frame[data_frame["sys_prompt"] == sys_prompt_type].copy()

    agg = subset.groupby("model").agg(
        score=("score", "mean"),
        url_rate=("source_url_provided", "mean"),
        info_rate=("info_available", "mean"),
        speed=("duration_s", lambda x: 1.0 / x.mean()),
        message_cpompletion_rate=("out_limit_reached", lambda x: 1.0 - x.mean()),
    )

    # -----------------------
    # z-score normalization
    # -----------------------
    agg_z = agg.apply(zscore)

    plt.figure(figsize=(10, 6))

    plt.imshow(agg_z.values, aspect="auto", cmap="coolwarm", vmin=-2, vmax=2)

    plt.colorbar(label="Z-score")

    plt.xticks(
        range(len(agg.columns)),
        agg.columns,
        rotation=45,
        ha="right"
    )

    plt.yticks(
        range(len(agg.index)),
        agg.index
    )

    plt.title(f"Model Fingerprint Heatmap ({sys_prompt_type})")

    plt.tight_layout()
    plt.show()

def plot_model_scatter(data_frame, sys_prompt_type):
    plt.figure(figsize=(10, 6))

    subset = data_frame[data_frame["sys_prompt"] == sys_prompt_type].copy()

    for model in subset["model"].unique():
        model_df = subset[subset["model"] == model]

        plt.scatter(
            model_df["duration_s"],
            model_df["score"],
            marker=markers.get(model, "o"),
            color=colors.get(model, "black"),
            alpha=0.7,
            s=90
        )

    # legend: models (markers & colour)
    model_handles = [
        mlines.Line2D(
            [],
            [],
            marker=markers[m],
            color=colors[m],
            linestyle='None',
            markersize=8,
            label=m
        )
        for m in markers.keys()
    ]

    plt.legend(handles=model_handles, bbox_to_anchor=(1.05, 1), loc="upper left")

    plt.xlabel("Duration (s)")
    plt.ylabel("Score")
    plt.title("Quality vs Speed (Models + Prompt Type)")
    plt.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.show()

# -----------------------
# Run Analysis
# -----------------------
def run_analysis():
    # -----------------------
    # Load data (robust)
    # -----------------------
    df_path = DATA_DIR / "timing_tests/comparison_data.csv"
    df = load_data(df_path)

    # -----------------------
    # Convert bool columns
    # -----------------------
    bool_cols = [
        "source_url_provided",
        "out_limit_reached",
        "info_available",
        "availability_detected"
    ]
    df = convert_to_bool(df, bool_cols)


    # -----------------------
    # Derived metrics
    # -----------------------
    df["tokens_per_second"] = df["output_tokens"] / df["duration_s"]

    # -----------------------
    # Score definition
    # -----------------------
    max_score = 4. + 1. + 1.
    df["score"] = (
            2.0 * df["answer_relevance"]
            + 1.0 * df["source_url_provided"].astype(int)
            + 1.0 * df["availability_detected"].astype(int)
            - 0.5 * df["out_limit_reached"].astype(int)
    ) / max_score

    # =========================================================
    # 1. QUALITY SIGNALS (BAR CHART)
    # =========================================================
    for prompt_type in ["original", "concise"]:
        plot_model_quality(df, prompt_type)

    # =========================================================
    # 2. PERFORMANCE SIGNALS (BAR CHART)
    # =========================================================

    for prompt_type in ["original", "concise"]:
        plot_model_performance(df, prompt_type)

    # =========================================================
    # 3. MODEL FINGERPRINT HEATMAP (Z-SCORE NORMALIZED)
    # =========================================================

    for prompt_type in ["original", "concise"]:
        plot_heatmap(df, prompt_type)

    # =========================================================
    # 4. MODEL FEATURES SCATTER PLOTS
    # =========================================================
    for prompt_type in ["original", "concise"]:
        plot_model_scatter(df, prompt_type)


if __name__=='__main__':
    run_analysis()
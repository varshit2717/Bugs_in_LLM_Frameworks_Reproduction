
"""
Parameter Sensitivity Evaluation Figures

Project:
Bugs in LLM Agent Workflow Orchestration Frameworks

Generates 13 research figures in PNG and SVG formats.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from matplotlib.patches import FancyBboxPatch


# ==========================================
# 1. Directory configuration
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

PV_ROOT = BASE_DIR.parent

RESULTS = BASE_DIR / "results"

FIGURES = BASE_DIR / "figures"

FIGURES.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. Figure styling
# ==========================================

BUGGY = "#C44E52"
FIXED = "#55A868"
RESTRICTED = "#4C72B0"
HYBRID = "#8172B3"
MISSED = "#DD8452"
UNEVALUABLE = "#999999"

plt.rcParams.update({

    "font.family": "DejaVu Sans",

    "font.size": 11,

    "axes.titlesize": 14,

    "axes.labelsize": 12,

    "legend.fontsize": 10,

    "xtick.labelsize": 10,

    "ytick.labelsize": 10,

    "figure.facecolor": "white",

    "axes.facecolor": "white",

    "axes.spines.top": False,

    "axes.spines.right": False,

    "savefig.dpi": 300,

    "svg.fonttype": "none",

})


# ==========================================
# 3. Read datasets
# ==========================================

def read_csv(filename):

    return pd.read_csv(
        RESULTS / filename
    )


def read_experiment(experiment, filename):

    folders = list(

        PV_ROOT.glob(
            f"PV_{experiment[-2:]}_*"
        )

    )

    assert len(folders) == 1, (
        f"Cannot locate {experiment}"
    )

    return pd.read_csv(

        folders[0] / "results" / filename

    )


experiments = read_csv(
    "experiment_sensitivity_summary.csv"
)

frameworks = read_csv(
    "framework_sensitivity_summary.csv"
)

oracles = read_csv(
    "combined_oracle_comparison.csv"
)

pooled = read_csv(
    "pooled_oracle_summary.csv"
).iloc[0]

observations = read_csv(
    "combined_individual_observations.csv"
)

comparisons = read_csv(
    "combined_parameter_comparison.csv"
)

assert len(experiments) == 5
assert len(observations) == 130
assert len(comparisons) == 65


# ==========================================
# 4. Common figure utilities
# ==========================================

generated = []


def save_figure(fig, name):

    fig.tight_layout()

    for extension in ["png", "svg"]:

        path = FIGURES / (
            f"{name}.{extension}"
        )

        fig.savefig(

            path,

            bbox_inches="tight",

            facecolor="white",

        )

        generated.append(path)

    plt.close(fig)

    print(f"Generated: {name}")


def configure_axis(ax, ylabel):

    ax.set_ylabel(ylabel)

    ax.grid(

        axis="y",

        linestyle="--",

        alpha=0.25,

    )

    ax.set_axisbelow(True)


def annotate_bars(ax, bars, decimals=0):

    for bar in bars:

        height = bar.get_height()

        if np.isfinite(height):

            ax.annotate(

                f"{height:.{decimals}f}",

                xy=(

                    bar.get_x()
                    + bar.get_width() / 2,

                    height,

                ),

                xytext=(0, 4),

                textcoords="offset points",

                ha="center",

                va="bottom",

                fontsize=10,

            )


def boolean(value):

    return str(value).strip().lower() in (

        "true", "1", "1.0"

    )


# ==========================================
# S01: Parameter configurations
# ==========================================

fig, ax = plt.subplots(
    figsize=(9, 5)
)

x = np.arange(len(experiments))

passed = ax.bar(

    x,

    experiments["Buggy_Passed"],

    color=FIXED,

    label="Buggy passed",

)

failed = ax.bar(

    x,

    experiments["Buggy_Failed"],

    bottom=experiments["Buggy_Passed"],

    color=BUGGY,

    label="Buggy failed",

)

for i, row in experiments.iterrows():

    ax.text(

        i,

        row["Total_Cases"] + 0.3,

        str(row["Total_Cases"]),

        ha="center",

        fontweight="bold",

    )

ax.set_xticks(
    x,
    experiments["Experiment"],
)

ax.set_ylim(
    0,
    experiments["Total_Cases"].max() + 4,
)

ax.set_title(
    "Parameter Configurations Across Experiments"
)

configure_axis(
    ax,
    "Number of configurations",
)

ax.legend()

save_figure(
    fig,
    "S01_parameter_configurations",
)


# ==========================================
# S02: Buggy versus fixed pass rates
# ==========================================

fig, ax = plt.subplots(
    figsize=(9, 5)
)

width = 0.36

buggy = ax.bar(

    x - width / 2,

    experiments["Buggy_Pass_Rate_pct"],

    width,

    color=BUGGY,

    label="Buggy revision",

)

fixed = ax.bar(

    x + width / 2,

    experiments["Fixed_Pass_Rate_pct"],

    width,

    color=FIXED,

    label="Fixed revision",

)

annotate_bars(ax, buggy, 1)
annotate_bars(ax, fixed, 1)

ax.set_xticks(
    x,
    experiments["Experiment"],
)

ax.set_ylim(0, 115)

ax.set_title(
    "Pass Rates Under Parameter Variation"
)

configure_axis(
    ax,
    "Pass rate (%)",
)

ax.legend(
    loc="lower right"
)

save_figure(
    fig,
    "S02_buggy_fixed_pass_rates",
)


# ==========================================
# S03: Framework-level results
# ==========================================

fig, ax = plt.subplots(
    figsize=(10, 5.5)
)

xf = np.arange(len(frameworks))

width = 0.25

for offset, column, color, label in [

    (
        -width,
        "Buggy_Passed",
        FIXED,
        "Buggy passed",
    ),

    (
        0,
        "Buggy_Failed",
        BUGGY,
        "Buggy failed",
    ),

    (
        width,
        "Fixed_Passed",
        RESTRICTED,
        "Fixed passed",
    ),

]:

    bars = ax.bar(

        xf + offset,

        frameworks[column],

        width,

        color=color,

        label=label,

    )

    annotate_bars(ax, bars)

ax.set_xticks(
    xf,
    frameworks["Framework"],
    rotation=12,
)

ax.set_title(
    "Framework-Level Parameter Evaluation"
)

configure_axis(
    ax,
    "Number of configurations",
)

ax.legend()

ax.set_ylim(
    0,
    frameworks["Total_Cases"].max() + 5,
)

save_figure(
    fig,
    "S03_framework_sensitivity",
)


# ==========================================
# S04: Restricted versus hybrid oracle
# ==========================================

fig, ax = plt.subplots(
    figsize=(10, 5.5)
)

xo = np.arange(len(oracles))

width = 0.36

restricted = ax.bar(

    xo - width / 2,

    oracles["Restricted_Detection_pct"],

    width,

    color=RESTRICTED,

    label="Selected restricted condition",

)

hybrid = ax.bar(

    xo + width / 2,

    oracles["Hybrid_Detection_pct"],

    width,

    color=HYBRID,

    label="Hybrid oracle",

)

for i, row in oracles.iterrows():

    for offset, column, numerator in [

        (
            -width / 2,
            "Restricted_Detection_pct",
            "Restricted_Detected",
        ),

        (
            width / 2,
            "Hybrid_Detection_pct",
            "Hybrid_Detected",
        ),

    ]:

        ax.text(

            i + offset,

            row[column] + 2,

            (
                f"{int(row[numerator])}/"
                f"{int(row['Defect_Manifestations'])}"
            ),

            ha="center",

            fontsize=10,

        )

ax.set_xticks(
    xo,
    oracles["Experiment"],
)

ax.set_ylim(0, 120)

ax.set_title(
    "Retrospective Oracle Effectiveness"
)

configure_axis(
    ax,
    "Detected manifestations (%)",
)

ax.legend(
    loc="lower left"
)

save_figure(
    fig,
    "S04_oracle_effectiveness",
)


# ==========================================
# S05: Failure observability
# ==========================================

fig, ax = plt.subplots(
    figsize=(9, 5.5)
)

ax.bar(

    xo,

    oracles["Restricted_Detected"],

    color=FIXED,

    label="Detected",

)

ax.bar(

    xo,

    oracles["Restricted_Evaluable_Missed"],

    bottom=oracles["Restricted_Detected"],

    color=MISSED,

    label="Evaluable but missed",

)

ax.bar(

    xo,

    oracles["Restricted_Unevaluable"],

    bottom=(

        oracles["Restricted_Detected"]

        + oracles["Restricted_Evaluable_Missed"]

    ),

    color=UNEVALUABLE,

    label="Unevaluable",

)

ax.set_xticks(
    xo,
    oracles["Experiment"],
)

ax.set_title(
    "Failure Observability Under Restricted Oracles"
)

configure_axis(
    ax,
    "Defect-manifesting configurations",
)

ax.legend()

save_figure(
    fig,
    "S05_failure_observability",
)


# ==========================================
# S06: PV01 shard identifier sensitivity
# ==========================================

pv01 = comparisons[

    comparisons["Experiment"] == "PV01"

].copy()

fig, ax = plt.subplots(
    figsize=(11, 6)
)

case_labels = pv01["Case_ID"].tolist()

buggy_values = (

    pv01["Buggy_Outcome"]
    .str.lower()
    .isin(["passed", "pass"])
    .astype(int)

)

fixed_values = (

    pv01["Fixed_Outcome"]
    .str.lower()
    .isin(["passed", "pass"])
    .astype(int)

)

matrix = np.array([

    buggy_values,

    fixed_values,

])

from matplotlib.colors import ListedColormap

ax.imshow(

    matrix,

    cmap=ListedColormap([
        BUGGY, FIXED
    ]),

    vmin=0,

    vmax=1,

    aspect="auto",

)

ax.set_xticks(

    np.arange(len(case_labels)),

    case_labels,

    rotation=45,

    ha="right",

)

ax.set_yticks(

    [0, 1],

    ["Buggy", "Fixed"],

)

for row in range(matrix.shape[0]):

    for col in range(matrix.shape[1]):

        ax.text(

            col,

            row,

            "Pass" if matrix[row, col]
            else "Fail",

            ha="center",

            va="center",

            color="white",

            fontweight="bold",

        )

ax.set_title(
    "PV01: Shard Identifier Sensitivity"
)

save_figure(
    fig,
    "S06_pv01_shard_sensitivity",
)


# ==========================================
# S07: PV02 tool-count sensitivity
# ==========================================

pv02 = read_experiment(

    "PV02",

    "pv02_tool_count_sensitivity.csv",

)

# Resolve column names from the saved dataset.

def find_column(df, candidates):

    for name in candidates:

        if name in df.columns:

            return name

    raise KeyError(

        f"Expected one of {candidates}. "
        f"Available columns: "
        f"{list(df.columns)}"

    )


count_column = "Tool_Call_Count"

buggy_column = "Observed_Buggy_Mismatch_pct"

fixed_column = "Observed_Fixed_Mismatch_pct"

pv02 = pv02.sort_values(count_column)

fig, ax = plt.subplots(
    figsize=(8.5, 5)
)

ax.plot(

    pv02[count_column],

    pv02[buggy_column],

    marker="o",

    linewidth=2,

    color=BUGGY,

    label="Buggy revision",

)

ax.plot(

    pv02[count_column],

    pv02[fixed_column],

    marker="s",

    linewidth=2,

    color=FIXED,

    label="Fixed revision",

)

ax.set_xlabel(
    "Number of tool calls"
)

ax.set_title(
    "PV02: Tool-Call Count Sensitivity"
)

configure_axis(
    ax,
    "Summary mismatch rate (%)",
)

ax.set_ylim(-5, 105)

ax.legend()

save_figure(
    fig,
    "S07_pv02_tool_count_sensitivity",
)


# ==========================================
# S08: PV03 buffer preservation
# ==========================================

pv03 = read_experiment(

    "PV03",

    "pv03_buffer_sensitivity.csv",

)

fig, ax = plt.subplots(
    figsize=(9, 5)
)

xp = np.arange(len(pv03))

width = 0.36

ax.bar(

    xp - width / 2,

    pv03["Buggy_Buffer_Preservation_pct"],

    width,

    color=BUGGY,

    label="Buggy",

)

ax.bar(

    xp + width / 2,

    pv03["Fixed_Buffer_Preservation_pct"],

    width,

    color=FIXED,

    label="Fixed",

)

ax.set_xticks(

    xp,

    pv03["Requested_Buffer_Size"],

)

ax.set_xlabel(
    "Requested buffer size"
)

configure_axis(
    ax,
    "Buffer preservation outcome (%)",
)

ax.set_ylim(0, 115)

ax.set_title(
    "PV03: Context Buffer Preservation"
)

ax.legend()

save_figure(
    fig,
    "S08_pv03_buffer_preservation",
)


# ==========================================
# S09: PV04 history-limit sensitivity
# ==========================================

pv04 = read_experiment(

    "PV04",

    "pv04_limit_sensitivity.csv",

)

fig, ax = plt.subplots(
    figsize=(8.5, 5)
)

for column, color, marker, label in [

    (
        "Expected_History_Count",
        "#555555",
        "x",
        "Expected",
    ),

    (
        "Buggy_Observed_History_Count",
        BUGGY,
        "o",
        "Buggy",
    ),

    (
        "Fixed_Observed_History_Count",
        FIXED,
        "s",
        "Fixed",
    ),

]:

    ax.plot(

        pv04["Effective_Limit"],

        pv04[column],

        marker=marker,

        color=color,

        linewidth=2,

        label=label,

        linestyle=(
            "--"
            if label == "Expected"
            else "-"
        ),

    )

ax.set_xlabel(
    "Requested history limit"
)

configure_axis(
    ax,
    "Returned history size",
)

ax.set_title(
    "PV04: History Limit Sensitivity"
)

ax.legend()

save_figure(
    fig,
    "S09_pv04_history_limit",
)


# ==========================================
# S10: PV04 dependency interactions
# ==========================================

pv04_sizes = read_experiment(

    "PV04",

    "pv04_history_size_sensitivity.csv",

)

fig, ax = plt.subplots(
    figsize=(9, 5)
)

xh = np.arange(len(pv04_sizes))

width = 0.36

ax.bar(

    xh - width / 2,

    pv04_sizes["Buggy_Observed_List_Count"],

    width,

    color=BUGGY,

    label="Buggy revision",

)

ax.bar(

    xh + width / 2,

    pv04_sizes["Fixed_Observed_List_Count"],

    width,

    color=FIXED,

    label="Fixed revision",

)

ax.set_xticks(

    xh,

    pv04_sizes["History_Size"],

)

ax.set_xlabel(
    "Available history size at limit zero"
)

configure_axis(
    ax,
    "Mocked listing invocations",
)

ax.set_ylim(0, 1.35)

ax.set_yticks([0, 1])

ax.set_title(
    "PV04: Dependency Interaction Sensitivity"
)

ax.legend()

save_figure(
    fig,
    "S10_pv04_dependency_interactions",
)


# ==========================================
# S11: PV05 recursive payload validation
# ==========================================

pv05 = read_experiment(

    "PV05",

    "pv05_payload_depth_sensitivity.csv",

)

fig, ax = plt.subplots(
    figsize=(9, 5.5)
)

ax.plot(

    pv05["Payload_Depth"],

    pv05["Expected_Depth"],

    color="#555555",

    linestyle="--",

    linewidth=2.5,

    label="Expected depth",

)

ax.scatter(

    pv05["Payload_Depth"],

    pv05["Fixed_Observed_Depth"],

    color=FIXED,

    marker="s",

    s=75,

    label="Fixed observed depth",

    zorder=3,

)

ax.set_xlabel(
    "Requested payload depth"
)

configure_axis(
    ax,
    "Validated payload depth",
)

ax.set_title(
    "PV05: Recursive Payload Depth Validation"
)

ax.text(

    0.04,

    0.82,

    "Buggy revision: model construction failed.\n"
    "Observed recursive payload depth unavailable.",

    transform=ax.transAxes,

    fontsize=10,

    va="top",

    color=BUGGY,

)

ax.legend(
    loc="lower right"
)

save_figure(
    fig,
    "S11_pv05_payload_depth",
)


# ==========================================
# S12: PV05 structural failure comparison
# ==========================================

pv05_groups = read_experiment(

    "PV05",

    "pv05_group_summary.csv",

)

fig, ax = plt.subplots(
    figsize=(10, 5.5)
)

xg = np.arange(len(pv05_groups))

width = 0.25

labels = [

    "Reference\nresolution",

    "Model\nvalidation",

    "Strict\nsanitization",

    "Nonrecursive\ncontrol",

]

for offset, column, color, label in [

    (
        -width,
        "Buggy_Passed",
        FIXED,
        "Buggy passed",
    ),

    (
        0,
        "Buggy_Failed",
        BUGGY,
        "Buggy failed",
    ),

    (
        width,
        "Fixed_Passed",
        RESTRICTED,
        "Fixed passed",
    ),

]:

    bars = ax.bar(

        xg + offset,

        pv05_groups[column],

        width,

        color=color,

        label=label,

    )

    annotate_bars(ax, bars)

ax.set_xticks(
    xg,
    labels,
)

ax.set_ylim(0, 6.5)

configure_axis(
    ax,
    "Number of configurations",
)

ax.set_title(
    "PV05: Utility-Level Failure Comparison"
)

ax.legend()

save_figure(
    fig,
    "S12_pv05_structural_failures",
)


# ==========================================
# S13: Improved methodology architecture
# ==========================================

fig, ax = plt.subplots(
    figsize=(9, 13)
)

ax.set_xlim(0, 12)
ax.set_ylim(0, 17)
ax.axis("off")


def add_box(
    x,
    y,
    width,
    height,
    text,
    color,
    fontsize=11,
):

    patch = FancyBboxPatch(

        (x, y),

        width,

        height,

        boxstyle="round,pad=0.08",

        linewidth=1.5,

        edgecolor=color,

        facecolor=color,

        alpha=0.10,

    )

    ax.add_patch(patch)

    ax.text(

        x + width / 2,

        y + height / 2,

        text,

        ha="center",

        va="center",

        fontsize=fontsize,

        wrap=True,

    )


def arrow(x1, y1, x2, y2):

    ax.annotate(

        "",

        xy=(x2, y2),

        xytext=(x1, y1),

        arrowprops={

            "arrowstyle": "->",

            "linewidth": 1.5,

            "color": "#555555",

        },

    )


stages = [

    (

        15.4,

        "Historical Defect Selection\n"
        "Buggy and fixed revisions",

    ),

    (

        13.8,

        "Parameterized Input Generation\n"
        "Boundary, type, size and depth",

    ),

    (

        12.2,

        "Source Execution and Validation",

    ),

    (

        10.6,

        "Metamorphic Input Transformation",

    ),

    (

        9.0,

        "Follow-up Execution\n"
        "Reuse identical operations where valid",

    ),

]

for index, (y, text) in enumerate(stages):

    add_box(

        2,

        y,

        8,

        1.1,

        text,

        RESTRICTED,

    )

    if index < len(stages) - 1:

        arrow(

            6,

            y - 0.05,

            6,

            stages[index + 1][0] + 1.2,

        )

arrow(6, 8.95, 6, 8.0)

add_box(

    0.5,

    4.4,

    11,

    3.6,

    "",

    HYBRID,

)

ax.text(

    6,

    7.65,

    "Hybrid Testing Oracle",

    ha="center",

    fontweight="bold",

    fontsize=13,

)

oracle_components = [

    "Explicit output\ncorrectness",

    "Metamorphic\nrelations",

    "Structural\nvalidation",

    "Dependency\ninteractions",

    "Exception\nclassification",

    "Source validity\nchecks",

]

for i, name in enumerate(
    oracle_components
):

    col = i % 3

    row = i // 3

    add_box(

        0.8 + col * 3.55,

        6.1 - row * 1.35,

        3.3,

        1.05,

        name,

        HYBRID,

        fontsize=10,

    )

arrow(6, 4.35, 6, 3.7)

add_box(

    2,

    2.5,

    8,

    1.15,

    "Outcome Classification\n"
    "Passed, failed, unevaluable, invalid",

    RESTRICTED,

)

arrow(6, 2.45, 6, 1.8)

add_box(

    2,

    0.5,

    8,

    1.25,

    "Comparative Evaluation\n"
    "Detection, coverage, execution budget,\n"
    "runtime and parameter sensitivity",

    FIXED,

)

ax.set_title(

    "Proposed Improved Testing Methodology",

    fontsize=17,

    fontweight="bold",

    pad=15,

)

save_figure(
    fig,
    "S13_improved_methodology_architecture",
)


# ==========================================
# 5. Verify output files
# ==========================================

assert len(generated) == 26

assert all(

    path.is_file()

    and path.stat().st_size > 0

    for path in generated

)

print("\n===== FIGURE GENERATION SUMMARY =====")

print("Figures generated:", len(generated) // 2)

print("PNG files:", sum(
    p.suffix == ".png"
    for p in generated
))

print("SVG files:", sum(
    p.suffix == ".svg"
    for p in generated
))

print("Output directory:", FIGURES)

print("\nSensitivity figure generation completed.")

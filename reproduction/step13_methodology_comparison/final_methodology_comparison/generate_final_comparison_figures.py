
"""
Final Three-Way Methodology Comparison Figures

M1: Conventional testing
M2: Initial metamorphic testing
M3: Improved hybrid metamorphic testing

Outputs:
- 8 PNG figures
- 8 SVG figures
- Qualitative feature summary CSV
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np


# ==========================================
# 1. Directory configuration
# ==========================================

BASE = Path(__file__).resolve().parent

RESULTS = BASE / "results"

FIGURES = BASE / "figures"

FIGURES.mkdir(
    parents=True,
    exist_ok=True
)

COMPARISON = BASE.parent

SENSITIVITY = (
    COMPARISON
    / "threshold_sensitivity"
    / "input_parameter_experiments"
    / "combined_analysis"
    / "results"
)

PARAMETERS = (
    COMPARISON
    / "parameter_evaluation"
    / "results"
)


# ==========================================
# 2. Visual configuration
# ==========================================

M1 = "#4C72B0"
M2 = "#DD8452"
M3 = "#55A868"

FAILED = "#C44E52"
PASSED = "#55A868"

COLORS = [M1, M2, M3]

LABELS = [
    "Conventional",
    "Initial MR",
    "Improved MR"
]

plt.rcParams.update({

    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "legend.fontsize": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.dpi": 300,
    "svg.fonttype": "none",

})


# ==========================================
# 3. Load consolidated datasets
# ==========================================

matched = pd.read_csv(
    RESULTS / "matched_three_way_summary.csv"
)

per_defect = pd.read_csv(
    RESULTS / "per_defect_methodology_comparison.csv"
)

broad = pd.read_csv(
    RESULTS / "broad_ten_defect_comparison.csv"
)

taxonomy = pd.read_csv(
    RESULTS / "matched_taxonomy_coverage.csv"
)

qualitative = pd.read_csv(
    PARAMETERS / "qualitative_parameter_summary.csv"
)

oracles = pd.read_csv(
    SENSITIVITY / "combined_oracle_comparison.csv"
)

order = [

    "M1_Conventional",
    "M2_Initial_MR",
    "M3_Improved_MR",

]

matched = (

    matched
    .set_index("Methodology")
    .loc[order]
    .reset_index()

)

assert len(matched) == 3
assert len(per_defect) == 5
assert len(broad) == 2
assert len(taxonomy) == 9
assert len(qualitative) == 5
assert len(oracles) == 5

assert matched[
    "Behavioral_Tests"
].tolist() == [18, 18, 14]

assert matched[
    "Historical_Defects_Detected"
].tolist() == [5, 5, 5]


# ==========================================
# 4. Common functions
# ==========================================

generated = []


def save(fig, name):

    fig.tight_layout()

    for extension in ["png", "svg"]:

        output = FIGURES / (
            f"{name}.{extension}"
        )

        fig.savefig(

            output,
            bbox_inches="tight",
            facecolor="white",

        )

        generated.append(output)

    plt.close(fig)

    print(f"Generated: {name}")


def axis_grid(ax, ylabel):

    ax.set_ylabel(ylabel)

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.25
    )

    ax.set_axisbelow(True)


def annotate(ax, bars, decimals=0):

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


# ==========================================
# F01: Three-way behavioral test comparison
# ==========================================

fig, ax = plt.subplots(
    figsize=(8, 5)
)

bars = ax.bar(

    LABELS,

    matched["Behavioral_Tests"],

    color=COLORS,

    width=0.55,

)

annotate(ax, bars)

ax.set_ylim(0, 23)

ax.set_title(
    "Matched Behavioral Test-Case Comparison"
)

axis_grid(
    ax,
    "Number of behavioral tests"
)

save(
    fig,
    "F01_three_way_test_count"
)


# ==========================================
# F02: Historical defect detection
# ==========================================

fig, ax = plt.subplots(
    figsize=(8, 5)
)

bars = ax.bar(

    LABELS,

    matched["Detection_Rate_pct"],

    color=COLORS,

    width=0.55,

)

for i, row in matched.iterrows():

    ax.text(

        i,

        row["Detection_Rate_pct"] + 2,

        f"{row['Historical_Defects_Detected']}"
        f"/{row['Historical_Defects']}",

        ha="center",

        fontweight="bold",

    )

ax.set_ylim(0, 120)

ax.set_title(
    "Historical Defect Detection: Matched Scope"
)

axis_grid(
    ax,
    "Historical defect detection (%)"
)

save(
    fig,
    "F02_historical_defect_detection"
)


# ==========================================
# F03: Behavioral outcome distribution
# ==========================================

fig, ax = plt.subplots(
    figsize=(9, 5.5)
)

x = np.arange(len(matched))

ax.bar(

    x,

    matched["Buggy_Passes"],

    color=PASSED,

    label="Buggy passes",

)

ax.bar(

    x,

    matched["Buggy_Failures"],

    bottom=matched["Buggy_Passes"],

    color=FAILED,

    label="Buggy failures",

)

for i, row in matched.iterrows():

    ax.text(

        i,

        row["Buggy_Passes"] / 2,

        str(row["Buggy_Passes"]),

        ha="center",
        va="center",

        color="white",
        fontweight="bold",

    )

    ax.text(

        i,

        row["Buggy_Passes"]
        + row["Buggy_Failures"] / 2,

        str(row["Buggy_Failures"]),

        ha="center",
        va="center",

        color="white",
        fontweight="bold",

    )

ax.set_xticks(x, LABELS)

ax.set_ylim(0, 23)

axis_grid(
    ax,
    "Number of behavioral tests"
)

ax.set_title(
    "Behavioral Outcomes on Buggy Revisions"
)

ax.legend()

save(
    fig,
    "F03_behavioral_outcomes"
)


# ==========================================
# F04: Per-defect test comparison
# ==========================================

fig, ax = plt.subplots(
    figsize=(10, 5.5)
)

x = np.arange(len(per_defect))

width = 0.25

columns = [

    "M1_Conventional_Behavioral_Tests",

    "M2_Initial_MR_Behavioral_Tests",

    "M3_Improved_MR_Behavioral_Tests",

]

for i, column in enumerate(columns):

    bars = ax.bar(

        x + (i - 1) * width,

        per_defect[column],

        width,

        color=COLORS[i],

        label=LABELS[i],

    )

    annotate(ax, bars)

ax.set_xticks(

    x,

    per_defect["Defect_ID"],

)

ax.set_ylim(0, 6)

ax.set_title(
    "Per-Defect Behavioral Test Comparison"
)

axis_grid(
    ax,
    "Number of behavioral tests"
)

ax.legend()

save(
    fig,
    "F04_per_defect_test_comparison"
)


# ==========================================
# F05: Planned target invocation comparison
# ==========================================

fig, ax = plt.subplots(
    figsize=(9, 5.5)
)

x = np.arange(len(per_defect))

width = 0.35

baseline = ax.bar(

    x - width / 2,

    per_defect[
        "M1_Conventional_Planned_Target_Invocations"
    ],

    width,

    color=M1,

    label="Conventional",

)

improved = ax.bar(

    x + width / 2,

    per_defect[
        "M3_Improved_MR_Planned_Target_Invocations"
    ],

    width,

    color=M3,

    label="Improved MR",

)

annotate(ax, baseline)

annotate(ax, improved)

ax.set_xticks(

    x,

    per_defect["Defect_ID"],

)

ax.set_ylim(0, 9)

ax.set_title(
    "Planned Target Invocation Budget"
)

axis_grid(
    ax,
    "Design-derived target invocations"
)

ax.text(

    0.02,
    0.97,

    "Initial MR: not independently consolidated",

    transform=ax.transAxes,

    va="top",

    fontsize=10,

)

ax.legend(
    loc="upper right"
)

save(
    fig,
    "F05_planned_invocations"
)


# ==========================================
# F06: Broader ten-defect comparison
# ==========================================

fig, ax = plt.subplots(
    figsize=(9, 5.5)
)

x = np.arange(len(broad))

width = 0.35

tests = ax.bar(

    x - width / 2,

    broad["Behavioral_Tests"],

    width,

    color=M1,

    label="Behavioral tests",

)

defects = ax.bar(

    x + width / 2,

    broad["Historical_Defects_Detected"],

    width,

    color=M3,

    label="Historical defects detected",

)

annotate(ax, tests)

annotate(ax, defects)

ax.set_xticks(

    x,

    [

        "Conventional",

        "Initial MR + EV",

    ],

)

ax.set_ylim(0, 62)

ax.set_title(
    "Broader Ten-Defect Evaluation"
)

axis_grid(
    ax,
    "Count"
)

ax.legend()

save(
    fig,
    "F06_broad_ten_defect_comparison"
)


# ==========================================
# F07: Matched taxonomy coverage
# ==========================================

coverage = taxonomy[

    taxonomy["Methodology"]
    == "M1_Conventional"

].copy()

coverage = (

    coverage
    .set_index("Dimension")
    .loc[
        [
            "Root_Cause",
            "Symptom",
            "Component"
        ]
    ]
    .reset_index()

)

fig, ax = plt.subplots(
    figsize=(9, 5)
)

labels = [

    "Root causes",

    "Symptoms",

    "Structural components",

]

bars = ax.bar(

    labels,

    coverage["Coverage_pct"],

    color=M1,

    width=0.55,

)

for i, row in coverage.iterrows():

    ax.text(

        i,

        row["Coverage_pct"] + 2,

        f"{row['Covered_Categories']}"
        f"/{row['Taxonomy_Categories']}",

        ha="center",

        fontweight="bold",

    )

ax.set_ylim(0, 120)

ax.set_title(
    "Shared Taxonomy Coverage of All Three Methods"
)

axis_grid(
    ax,
    "Selected taxonomy categories covered (%)"
)

ax.text(

    0.02,
    0.96,

    "Symptom S3 classification is provisional.",

    transform=ax.transAxes,

    va="top",

    fontsize=10,

)

save(
    fig,
    "F07_matched_taxonomy_coverage"
)


# ==========================================
# F08: Improved qualitative design properties
# ==========================================

feature_labels = {

    "Hybrid_Oracle_Experiments":
        "Hybrid oracle",

    "Explicit_Oracle_Experiments":
        "Explicit correctness oracle",

    "Cross_Execution_Relation_Experiments":
        "Cross-execution relations",

    "Source_Reuse_Experiments":
        "Source execution reuse",

    "Source_Validity_Check_Experiments":
        "Source validity checks",

}

qualitative["Feature"] = (

    qualitative["Metric"]
    .map(feature_labels)

)

assert qualitative["Feature"].notna().all()

qualitative.to_csv(

    RESULTS / "final_qualitative_feature_summary.csv",

    index=False,

    encoding="utf-8-sig",

)

fig, ax = plt.subplots(
    figsize=(10, 5.5)
)

y = np.arange(len(qualitative))

bars = ax.barh(

    y,

    qualitative["Percentage"],

    color=M3,

    height=0.55,

)

ax.set_yticks(

    y,

    qualitative["Feature"],

)

ax.invert_yaxis()

for i, row in qualitative.iterrows():

    ax.text(

        row["Percentage"] + 2,

        i,

        f"{row['Count']}"
        f"/{row['Total_Experiments']}",

        va="center",

        fontsize=11,

    )

ax.set_xlim(0, 120)

ax.set_xlabel(
    "Improved experiments implementing feature (%)"
)

ax.set_title(
    "Qualitative Design Properties of Improved Method"
)

ax.grid(
    axis="x",
    linestyle="--",
    alpha=0.25
)

ax.set_axisbelow(True)

save(

    fig,

    "F08_improved_qualitative_features"

)


# ==========================================
# 5. Verify generated figures
# ==========================================

assert len(generated) == 16

assert all(

    path.is_file()

    and path.stat().st_size > 0

    for path in generated

)

print("\n===== FINAL FIGURE SUMMARY =====")

print(
    "Figures generated:",
    len(generated) // 2
)

print(

    "PNG files:",

    sum(
        p.suffix == ".png"
        for p in generated
    )

)

print(

    "SVG files:",

    sum(
        p.suffix == ".svg"
        for p in generated
    )

)

print(
    "Qualitative feature summary generated."
)

print(
    "Output directory:", FIGURES
)

print(
    "\nFinal methodology figure generation completed."
)


"""
Task 13.2.5: Parameter Evaluation Figures

Generates figures from archived numerical,
qualitative and repeated runtime results.

Required dependency:
    matplotlib
"""

import csv
import json

from pathlib import Path
from collections import Counter, defaultdict

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt


# ==========================================
# 1. Directory configuration
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

RESULTS_DIR = BASE_DIR / "results"

FIGURES_DIR = BASE_DIR / "figures"

RUNTIME_DIR = (
    BASE_DIR / "runtime_evaluation" / "results"
)

FIGURES_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

BASELINE_COLOR = "#4472C4"
IMPROVED_COLOR = "#ED7D31"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "legend.fontsize": 10,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


# ==========================================
# 2. Helper functions
# ==========================================

def read_csv(path):

    with path.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        return list(csv.DictReader(file))


def save_figure(fig, filename):

    fig.tight_layout()

    fig.savefig(
        FIGURES_DIR / f"{filename}.png",
        dpi=300,
        bbox_inches="tight",
    )

    fig.savefig(
        FIGURES_DIR / f"{filename}.svg",
        bbox_inches="tight",
    )

    plt.close(fig)

    print(f"Generated: {filename}.png / .svg")


def find_full_benchmark():

    candidates = []

    for directory in RUNTIME_DIR.iterdir():

        manifest = (
            directory / "benchmark_metadata.json"
        )

        if not manifest.is_file():
            continue

        metadata = json.loads(
            manifest.read_text(encoding="utf-8-sig")
        )

        if (
            metadata["Completion_Status"]
            == "Completed"
            and metadata["Measured_Repetitions"] == 10
            and metadata["Expected_Measured_Executions"]
            == 200
        ):

            candidates.append(directory)

    if not candidates:

        raise RuntimeError(
            "Completed full benchmark not found."
        )

    return sorted(candidates)[-1]


def grouped_bar(
    labels,
    baseline,
    improved,
    title,
    ylabel,
    filename,
    decimals=0,
):

    fig, ax = plt.subplots(figsize=(9, 5))

    positions = list(range(len(labels)))

    width = 0.35

    b1 = ax.bar(
        [x - width / 2 for x in positions],
        baseline,
        width,
        label="Conventional",
        color=BASELINE_COLOR,
    )

    b2 = ax.bar(
        [x + width / 2 for x in positions],
        improved,
        width,
        label="Improved MR",
        color=IMPROVED_COLOR,
    )

    ax.set_xticks(positions)
    ax.set_xticklabels(labels)

    ax.set_title(title)
    ax.set_ylabel(ylabel)

    ax.bar_label(
        b1,
        fmt=f"%.{decimals}f",
        padding=3,
    )

    ax.bar_label(
        b2,
        fmt=f"%.{decimals}f",
        padding=3,
    )

    maximum = max(baseline + improved)

    ax.set_ylim(0, maximum * 1.25)

    ax.legend()

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3,
    )

    ax.set_axisbelow(True)

    save_figure(fig, filename)


# ==========================================
# 3. Load experimental results
# ==========================================

matched = read_csv(
    RESULTS_DIR /
    "matched_experiment_comparison.csv"
)

qualitative = read_csv(
    RESULTS_DIR /
    "qualitative_parameter_summary.csv"
)

taxonomy = read_csv(
    RESULTS_DIR / "taxonomy_coverage.csv"
)

benchmark = find_full_benchmark()

runtime_summary = read_csv(
    benchmark / "runtime_summary.csv"
)

runtime_comparison = read_csv(
    benchmark / "runtime_comparison.csv"
)

measurements = read_csv(
    benchmark / "runtime_measurements.csv"
)

measured = [
    row for row in measurements
    if row["Phase"] == "Measured"
]

assert len(measurements) == 220

assert len(measured) == 200

assert all(
    row["Outcome_Consistent"].lower() == "true"
    for row in measurements
)

assert len(runtime_summary) == 20

assert len(runtime_comparison) == 10

assert all(
    int(row["Repetitions"]) == 10
    for row in runtime_summary
)

print("Using full benchmark:", benchmark.name)

labels = [
    row["Defect_ID"]
    for row in matched
]


# ==========================================
# Figure P1: Behavioral test counts
# ==========================================

grouped_bar(
    labels,
    [
        int(row["Baseline_Behavioral_Tests"])
        for row in matched
    ],
    [
        int(row["Improved_Behavioral_Tests"])
        for row in matched
    ],
    "Behavioral Test Count Comparison",
    "Number of behavioral tests",
    "P01_behavioral_test_count",
)


# ==========================================
# Figure P2: Planned invocation counts
# ==========================================

grouped_bar(
    labels,
    [
        int(row["Baseline_Planned_Invocations"])
        for row in matched
    ],
    [
        int(row["Improved_Planned_Invocations"])
        for row in matched
    ],
    "Planned Target Invocation Comparison",
    "Planned target invocations",
    "P02_planned_invocation_count",
)


# ==========================================
# Figure P3: Candidate defect detection
# ==========================================

baseline_detected = sum(
    int(row["Baseline_Candidate_Detected"])
    for row in matched
)

improved_detected = sum(
    int(row["Improved_Candidate_Detected"])
    for row in matched
)

grouped_bar(
    ["Matched historical defects"],
    [baseline_detected],
    [improved_detected],
    "Candidate Historical Defect Detection",
    "Detected defects (out of 5)",
    "P03_defect_detection",
)


# ==========================================
# Figures P4 and P5: Median runtime
# ==========================================

for revision, filename in [
    ("buggy", "P04_buggy_median_runtime"),
    ("fixed", "P05_fixed_median_runtime"),
]:

    rows = [
        row for row in runtime_comparison
        if row["Revision"] == revision
    ]

    grouped_bar(
        [row["Defect_ID"] for row in rows],
        [
            float(row["Baseline_Median_s"])
            for row in rows
        ],
        [
            float(row["Improved_Median_s"])
            for row in rows
        ],
        f"Median Runtime: {revision.capitalize()} Revisions",
        "Wall-clock execution time (seconds)",
        filename,
        decimals=3,
    )


# ==========================================
# Figure P6: Runtime distribution
# ==========================================

runtime_groups = defaultdict(list)

for row in measured:

    key = (
        row["Defect_ID"],
        row["Revision"],
        row["Methodology"],
    )

    runtime_groups[key].append(
        float(row["Wall_Time_s"])
    )

assert len(runtime_groups) == 20

assert all(
    len(values) == 10
    for values in runtime_groups.values()
)

for revision in ("buggy", "fixed"):

    fig, ax = plt.subplots(figsize=(11, 5.5))

    for index, defect in enumerate(labels):

        baseline = runtime_groups[
            (defect, revision, "Conventional")
        ]

        improved = runtime_groups[
            (defect, revision, "Improved")
        ]

        bp1 = ax.boxplot(
            baseline,
            positions=[index - 0.18],
            widths=0.30,
            patch_artist=True,
            manage_ticks=False,
        )

        bp2 = ax.boxplot(
            improved,
            positions=[index + 0.18],
            widths=0.30,
            patch_artist=True,
            manage_ticks=False,
        )

        for box in bp1["boxes"]:
            box.set_facecolor(BASELINE_COLOR)

        for box in bp2["boxes"]:
            box.set_facecolor(IMPROVED_COLOR)

        for median in (
            bp1["medians"] + bp2["medians"]
        ):
            median.set_color("black")

    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels)

    ax.set_title(
        f"Runtime Distribution: "
        f"{revision.capitalize()} Revisions"
    )

    ax.set_ylabel(
        "Wall-clock execution time (seconds)"
    )

    ax.legend(
        [bp1["boxes"][0], bp2["boxes"][0]],
        ["Conventional", "Improved MR"],
    )

    ax.grid(axis="y", alpha=0.3)

    save_figure(
        fig,
        f"P06_{revision}_runtime_boxplot",
    )


# ==========================================
# Figure P7: Runtime reduction and overhead
# ==========================================

fig, ax = plt.subplots(figsize=(10, 6))

comparison_labels = [
    f"{row['Defect_ID']} {row['Revision']}"
    for row in runtime_comparison
]

values = [
    float(row["Runtime_Reduction_pct"])
    for row in runtime_comparison
]

colors = [
    "#2E8B57" if value >= 0 else "#C0504D"
    for value in values
]

bars = ax.barh(
    comparison_labels,
    values,
    color=colors,
)

ax.axvline(0, color="black", linewidth=1)

ax.bar_label(
    bars,
    fmt="%+.2f%%",
    padding=5,
)

limit = max(abs(value) for value in values)

ax.set_xlim(-limit * 1.4, limit * 1.4)

ax.invert_yaxis()

ax.set_xlabel(
    "Runtime reduction relative to conventional (%)"
)

ax.set_title(
    "Median Runtime Reduction and Overhead"
)

ax.grid(axis="x", alpha=0.3)

save_figure(
    fig,
    "P07_runtime_reduction_overhead",
)


# ==========================================
# Figure P8: Qualitative parameters
# ==========================================

fig, ax = plt.subplots(figsize=(10, 5))

metric_labels = [
    row["Metric"]
    .replace("_Experiments", "")
    .replace("_", " ")
    for row in qualitative
]

metric_values = [
    float(row["Percentage"])
    for row in qualitative
]

bars = ax.barh(
    metric_labels,
    metric_values,
    color="#548235",
)

ax.bar_label(
    bars,
    fmt="%.0f%%",
    padding=5,
)

ax.set_xlim(0, 115)

ax.invert_yaxis()

ax.set_xlabel(
    "Percentage of improved experiments"
)

ax.set_title(
    "Qualitative Methodology Characteristics"
)

save_figure(
    fig,
    "P08_qualitative_parameters",
)


# ==========================================
# Figures P9 and P10: Taxonomy coverage
# ==========================================

# Count each historical defect only once.
# Conventional group contains all ten defects.

selected_defects = [
    row for row in taxonomy
    if row["Methodology"] == "Conventional"
]

assert len({
    row["Defect_ID"]
    for row in selected_defects
}) == 10

categories = [
    (
        "Root_Cause",
        "Root Cause Distribution",
        "P09a_root_cause_coverage",
    ),
    (
        "Symptom",
        "Symptom Distribution",
        "P09b_symptom_coverage",
    ),
    (
        "Framework",
        "Framework Distribution",
        "P10a_framework_coverage",
    ),
    (
        "Component",
        "Structural Component Distribution",
        "P10b_component_coverage",
    ),
]

for field, title, filename in categories:

    counts = Counter(
        row[field]
        for row in selected_defects
    )

    names = sorted(counts)

    values = [
        counts[name]
        for name in names
    ]

    if field == "Symptom":

        names = [
            "S3 (provisional)"
            if name == "S3"
            else name
            for name in names
        ]

    fig, ax = plt.subplots(figsize=(9, 5))

    bars = ax.bar(
        names,
        values,
        color=BASELINE_COLOR,
    )

    ax.bar_label(bars, padding=4)

    ax.set_title(
        f"{title} — 10 Selected Defects"
    )

    ax.set_ylabel(
        "Number of historical defects"
    )

    ax.set_ylim(
        0,
        max(values) * 1.25,
    )

    if field == "Framework":

        ax.tick_params(
            axis="x",
            labelrotation=20,
        )

    ax.grid(
        axis="y",
        linestyle="--",
        alpha=0.3,
    )

    save_figure(fig, filename)


print("\n===== GENERATION COMPLETE =====")

print("Benchmark:", benchmark.name)

print("Measured executions:", len(measured))

print("Output directory:", FIGURES_DIR)

print("Generated 13 figures in PNG and SVG.")



from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# --------------------------------------------------
# 1. Dataset paths
# --------------------------------------------------

BASE = Path(__file__).resolve().parent

INPUT = (
    BASE.parent
    / "step5_cross_repo_validation"
    / "data"
    / "final_validated_dataset.csv"
)

OUTPUT = BASE / "results"
OUTPUT.mkdir(parents=True, exist_ok=True)

ROOT_CAUSES = [f"R{i}" for i in range(1, 10)]
SYMPTOMS = [f"S{i}" for i in range(1, 7)]
COMPONENTS = ["DP", "CS", "AC", "FM"]

# --------------------------------------------------
# 2. Load and validate data
# --------------------------------------------------

df = pd.read_csv(INPUT)

required = [
    "Framework",
    "Final_Bug_Status",
    "Final_Root_Cause",
    "Final_Symptom",
    "Final_Component",
]

missing = [c for c in required if c not in df.columns]

if missing:
    raise ValueError(f"Missing columns: {missing}")

# Only confirmed bug instances enter statistical analysis
bugs = df[
    df["Final_Bug_Status"]
    .astype(str)
    .str.strip()
    .str.casefold()
    .eq("include")
].copy()

# Normalize category codes, even if descriptions follow them
for col in ["Final_Root_Cause", "Final_Symptom",
            "Final_Component"]:
    bugs[col] = (
        bugs[col]
        .astype("string")
        .str.strip()
        .str.extract(r"^([A-Za-z]+\d*|\w+)", expand=False)
        .str.upper()
    )

# Check labels before producing figures
valid_codes = {
    "Final_Root_Cause": ROOT_CAUSES,
    "Final_Symptom": SYMPTOMS,
    "Final_Component": COMPONENTS,
}

for col, allowed in valid_codes.items():
    invalid = bugs[col].isna() | ~bugs[col].isin(allowed)

    if invalid.any():
        print(f"\nInvalid/missing values in {col}:")
        print(bugs.loc[invalid, ["Framework", col]])
        raise ValueError(
            "Resolve invalid classifications before analysis."
        )

print("Total reviewed:", len(df))
print("Included bugs:", len(bugs))
print("\nIncluded bugs by framework:")
print(bugs["Framework"].value_counts())

# --------------------------------------------------
# 3. Plot functions
# --------------------------------------------------

def distribution(data, col, categories, title, filename):
    counts = data[col].value_counts().reindex(
        categories, fill_value=0
    )
    percentages = counts / len(data) * 100

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(categories, percentages)

    ax.set_title(title)
    ax.set_ylabel("Percentage of included bugs (%)")
    ax.set_xlabel("Category")
    ax.set_ylim(0, max(10, percentages.max() * 1.20))

    for bar, count in zip(bars, counts):
        ax.annotate(
            str(count),
            (bar.get_x() + bar.get_width() / 2,
             bar.get_height()),
            ha="center",
            va="bottom"
        )

    plt.tight_layout()
    plt.savefig(filename, dpi=300)
    plt.close(fig)

    return pd.DataFrame({
        "Category": categories,
        "Count": counts.values,
        "Percentage": percentages.round(2).values
    })


def component_heatmap(data, category_col, categories,
                      title, filename):

    table = pd.crosstab(
        data[category_col],
        data["Final_Component"]
    ).reindex(
        index=categories,
        columns=COMPONENTS,
        fill_value=0
    )

    # Percentages within each component
    totals = table.sum(axis=0).replace(0, np.nan)
    percent = table.div(totals, axis=1) * 100

    fig, ax = plt.subplots(figsize=(9, 6))

    image = ax.imshow(
        percent.fillna(0).to_numpy(),
        cmap="Blues",
        vmin=0,
        vmax=100
    )

    ax.set_xticks(range(len(COMPONENTS)))
    ax.set_xticklabels(COMPONENTS)
    ax.set_yticks(range(len(categories)))
    ax.set_yticklabels(categories)
    ax.set_title(title)

    for i in range(len(categories)):
        for j in range(len(COMPONENTS)):
            count = table.iloc[i, j]
            value = percent.iloc[i, j]
            label = (
                f"{value:.1f}%\n({count})"
                if pd.notna(value)
                else "N/A"
            )

            ax.text(
                j, i, label,
                ha="center",
                va="center",
                fontsize=9
            )

    fig.colorbar(image, ax=ax, label="Percentage (%)")
    plt.tight_layout()
    plt.savefig(filename, dpi=300)
    plt.close(fig)

    return table


# --------------------------------------------------
# 4. Analyze each framework independently
# --------------------------------------------------

framework_summaries = []

for framework, data in bugs.groupby("Framework"):

    folder = OUTPUT / framework.lower()
    folder.mkdir(parents=True, exist_ok=True)

    data.to_csv(
        folder / "included_bugs.csv",
        index=False
    )

    n = len(data)
    print(f"\nAnalyzing {framework}: {n} bugs")

    root = distribution(
        data,
        "Final_Root_Cause",
        ROOT_CAUSES,
        f"{framework}: Root Cause Distribution",
        folder / "root_cause_distribution.png"
    )

    root.to_csv(
        folder / "root_cause_table.csv",
        index=False
    )

    symptom = distribution(
        data,
        "Final_Symptom",
        SYMPTOMS,
        f"{framework}: Symptom Distribution",
        folder / "symptom_distribution.png"
    )

    symptom.to_csv(
        folder / "symptom_table.csv",
        index=False
    )

    root_component = component_heatmap(
        data,
        "Final_Root_Cause",
        ROOT_CAUSES,
        f"{framework}: Root Causes by Component",
        folder / "root_cause_by_component.png"
    )

    root_component.to_csv(
        folder / "root_cause_by_component.csv"
    )

    symptom_component = component_heatmap(
        data,
        "Final_Symptom",
        SYMPTOMS,
        f"{framework}: Symptoms by Component",
        folder / "symptom_by_component.png"
    )

    symptom_component.to_csv(
        folder / "symptom_by_component.csv"
    )

    cause_symptom = pd.crosstab(
        data["Final_Root_Cause"],
        data["Final_Symptom"]
    ).reindex(
        index=ROOT_CAUSES,
        columns=SYMPTOMS,
        fill_value=0
    )

    cause_symptom.to_csv(
        folder / "cause_symptom_matrix.csv"
    )

    # Sankey visualization (optional dependency)
    try:
        import plotly.graph_objects as go

        links = []
        for i, root_code in enumerate(ROOT_CAUSES):
            for j, symptom_code in enumerate(SYMPTOMS):
                count = int(
                    cause_symptom.loc[root_code, symptom_code]
                )
                if count > 0:
                    links.append((i, 9 + j, count))

        fig = go.Figure(
            go.Sankey(
                node=dict(
                    label=ROOT_CAUSES + SYMPTOMS,
                    pad=16,
                    thickness=18
                ),
                link=dict(
                    source=[x[0] for x in links],
                    target=[x[1] for x in links],
                    value=[x[2] for x in links]
                )
            )
        )

        fig.update_layout(
            title=f"{framework}: Root Cause–Symptom",
            font_size=12
        )

        fig.write_html(
            str(folder / "cause_symptom_sankey.html")
        )

    except ImportError:
        print("Plotly missing; Sankey skipped.")

    framework_summaries.append({
        "Framework": framework,
        "Included_Bugs": n,
        "R5_Count": int(
            (data["Final_Root_Cause"] == "R5").sum()
        ),
        "R5_Percent": round(
            (data["Final_Root_Cause"] == "R5").mean()
            * 100, 2
        ),
        "S2_Count": int(
            (data["Final_Symptom"] == "S2").sum()
        ),
        "S2_Percent": round(
            (data["Final_Symptom"] == "S2").mean()
            * 100, 2
        )
    })

# --------------------------------------------------
# 5. Initial cross-framework comparison
# --------------------------------------------------

summary = pd.DataFrame(framework_summaries)

summary.to_csv(
    OUTPUT / "framework_comparison_summary.csv",
    index=False
)

print("\n=== FRAMEWORK COMPARISON ===")
print(summary.to_string(index=False))
print("\nAnalysis completed.")
print("Output folder:", OUTPUT)

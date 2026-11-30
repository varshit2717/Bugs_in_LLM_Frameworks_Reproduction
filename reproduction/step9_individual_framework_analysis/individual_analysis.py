"""Generate Step 9 figures and CSV tables from the final Step 8 workbook."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go


HERE = Path(__file__).resolve().parent
SHEET = "All 100 Patch Audits"
FRAMEWORKS = {
    "GoogleADK": ("Google ADK", "google_adk"),
    "OpenAIAgents": ("OpenAI Agents SDK", "openai_agents_sdk"),
}
ROOT = "Final_Root_Cause"
SYMPTOM = "Final_Symptom"
COMPONENT = "Final_Component"
STATUS = "Final_Bug_Status"


def save_chart(fig, path):
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def distribution(data, column, label, filename, title, folder):
    counts = data[column].value_counts().sort_index()
    table = counts.rename("Count").to_frame()
    table["Percent"] = 100 * counts / len(data)
    table.to_csv(folder / f"{filename}.csv", index_label=label, float_format="%.2f")

    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    bars = ax.bar(counts.index, table["Percent"], color="#3478a8")
    ax.bar_label(bars, labels=[
        f"{count} ({percent:.1f}%)"
        for count, percent in zip(counts, table["Percent"])
    ], padding=3)
    ax.set(title=title, xlabel=label, ylabel="% of included bugs", ylim=(0, 110))
    save_chart(fig, folder / f"{filename}.png")


def component_heatmap(data, column, label, filename, title, folder):
    counts = pd.crosstab(data[column], data[COMPONENT])
    percentages = 100 * counts.div(counts.sum(axis=0), axis=1)
    counts.to_csv(folder / f"{filename}_counts.csv")
    percentages.to_csv(folder / f"{filename}_percentages.csv", float_format="%.2f")

    fig, ax = plt.subplots(figsize=(8, 5), layout="constrained")
    heatmap = ax.imshow(percentages, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    ax.set_xticks(range(len(counts.columns)), counts.columns)
    ax.set_yticks(range(len(counts.index)), counts.index)
    ax.set(title=title, xlabel="Component", ylabel=label)
    for row in range(len(counts.index)):
        for col in range(len(counts.columns)):
            pct = percentages.iat[row, col]
            ax.text(col, row, f"{pct:.1f}%\n({counts.iat[row, col]})",
                    ha="center", va="center", color="white" if pct >= 60 else "black")
    fig.colorbar(heatmap, ax=ax, label="% within component")
    save_chart(fig, folder / f"{filename}.png")


def sankey(data, title, folder):
    matrix = pd.crosstab(data[ROOT], data[SYMPTOM])
    matrix.to_csv(folder / "cause_symptom_matrix.csv")
    flows = data.groupby([ROOT, SYMPTOM]).size().rename("Count").reset_index()
    flows.to_csv(folder / "cause_symptom_flows.csv", index=False)
    labels = list(matrix.index) + list(matrix.columns)
    positions = {label: index for index, label in enumerate(labels)}
    fig = go.Figure(go.Sankey(
        node=dict(label=labels, pad=18, thickness=20),
        link=dict(
            source=flows[ROOT].map(positions).tolist(),
            target=flows[SYMPTOM].map(positions).tolist(),
            value=flows["Count"].tolist(),
        ),
    ))
    fig.update_layout(title_text=title, font_size=13)
    fig.write_html(str(folder / "cause_symptom_sankey.html"), include_plotlyjs=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "workbook", nargs="?", type=Path,
        default=HERE / "data" / "step8_final_adjudication_100_PRs.xlsx",
    )
    args = parser.parse_args()
    if not args.workbook.is_file():
        parser.error(f"Workbook not found: {args.workbook}")

    reviewed = pd.read_excel(args.workbook, sheet_name=SHEET)
    required = ["Framework", STATUS, ROOT, SYMPTOM, COMPONENT]
    missing = set(required) - set(reviewed.columns)
    if missing:
        parser.error(f"Missing columns: {', '.join(sorted(missing))}")
    for column in required:
        reviewed[column] = reviewed[column].astype("string").str.strip().replace("", pd.NA)
    if not reviewed["Framework"].isin(FRAMEWORKS).all():
        parser.error("Unexpected or blank framework label in the audit sheet.")
    if not reviewed[STATUS].isin(["Include", "Exclude", "Unsure"]).all():
        parser.error("Unexpected or blank final bug status in the audit sheet.")

    included = reviewed.loc[reviewed[STATUS].eq("Include")]
    if included[[ROOT, SYMPTOM, COMPONENT]].isna().any().any():
        parser.error("At least one included record has an incomplete final taxonomy.")
    if set(included["Framework"]) != set(FRAMEWORKS):
        parser.error("Expected included records for both frameworks.")

    results = HERE / "results"
    summary = []
    component_tables = []
    for framework, (name, slug) in FRAMEWORKS.items():
        folder = results / slug
        folder.mkdir(parents=True, exist_ok=True)
        data = included.loc[included["Framework"].eq(framework)]
        statuses = reviewed.loc[reviewed["Framework"].eq(framework), STATUS].value_counts()
        title = f"{name} (n={len(data)})"

        distribution(data, ROOT, "Root cause", "root_cause_distribution",
                     f"{title} | Root causes", folder)
        distribution(data, SYMPTOM, "Symptom", "symptom_distribution",
                     f"{title} | Symptoms", folder)
        component_counts = data[COMPONENT].value_counts().sort_index()
        component_table = pd.DataFrame({
            "Count": component_counts,
            "Percent": 100 * component_counts / len(data),
        })
        component_table.to_csv(folder / "component_distribution.csv",
                               index_label="Component", float_format="%.2f")
        component_tables.append(component_table)
        component_heatmap(data, ROOT, "Root cause", "root_cause_by_component",
                          f"{title} | Root causes by component", folder)
        component_heatmap(data, SYMPTOM, "Symptom", "symptom_by_component",
                          f"{title} | Symptoms by component", folder)
        sankey(data, f"{title} | Root cause to symptom", folder)

        root_counts = data[ROOT].value_counts()
        symptom_counts = data[SYMPTOM].value_counts()
        summary.append({
            "Framework": name,
            "Reviewed": int(statuses.sum()),
            "Included": len(data),
            "Excluded": int(statuses.get("Exclude", 0)),
            "Unresolved": int(statuses.get("Unsure", 0)),
            "Top_Root_Cause": root_counts.idxmax(),
            "Top_Root_Cause_Percent": 100 * root_counts.max() / len(data),
            "Top_Symptom": symptom_counts.idxmax(),
            "Top_Symptom_Percent": 100 * symptom_counts.max() / len(data),
        })
    summary = pd.DataFrame(summary)
    summary.to_csv(results / "framework_comparison_summary.csv", index=False,
                   float_format="%.2f")
    comparison = pd.concat(component_tables, axis=1, keys=summary["Framework"]).fillna(0)
    comparison.columns = [f"{name} {metric}" for name, metric in comparison.columns]
    comparison.to_csv(results / "component_comparison.csv",
                      index_label="Component", float_format="%.2f")
    print(summary.iloc[:, :5].to_string(index=False))
    print(f"Results saved to {results}")


if __name__ == "__main__":
    main()

"""Compare root causes and symptoms across the four extension frameworks."""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


HERE = Path(__file__).resolve().parent
FRAMEWORKS = (
    ("AutoGen", "autogen", 34),
    ("CrewAI", "crewai", 30),
    ("Google ADK", "google_adk", 25),
    ("OpenAI Agents SDK", "openai_agents_sdk", 30),
)
DISTRIBUTIONS = (
    ("root_cause", "R", "Root cause"),
    ("symptom", "S", "Symptom"),
)


def read_counts(path, prefix):
    table = pd.read_csv(path)
    count_columns = [
        column for column in table
        if column.strip().casefold() in {"count", "bug_count", "frequency"}
    ]
    if table.empty or len(count_columns) != 1:
        raise ValueError(f"{path} must contain category rows and one Count column.")
    count_column = count_columns[0]
    category_column = table.columns[0]
    if category_column == count_column:
        raise ValueError(f"Expected the taxonomy category in the first column of {path}.")
    codes = table[category_column].astype("string").str.strip().str.upper()
    codes = codes.str.extract(rf"^({prefix}[1-9][0-9]*)\b", expand=False)
    counts = pd.to_numeric(table[count_column], errors="coerce")
    if (codes.isna().any() or codes.duplicated().any() or counts.isna().any()
            or (counts < 0).any() or (counts % 1 != 0).any()):
        raise ValueError(f"Invalid or duplicate taxonomy codes or counts in {path}.")
    return pd.Series(counts.astype(int).to_numpy(), index=codes)


def write_comparison(counts, sample_sizes, kind, label, output):
    counts = pd.DataFrame(counts).fillna(0).astype(int)
    counts = counts.reindex(sorted(counts.index, key=lambda code: int(code[1:])))
    counts.index.name = label
    percentages = 100 * counts.div(sample_sizes, axis="columns")

    counts.to_csv(output / f"{kind}_comparison_counts.csv")
    percentages.to_csv(output / f"{kind}_comparison_percentages.csv", float_format="%.2f")
    ax = percentages.rename(
        columns={name: f"{name} (n={size})" for name, size in sample_sizes.items()}
    ).plot.bar(figsize=(11, 5), rot=0, color=["#3269a8", "#b05820", "#267d68", "#865793"])
    ax.set(title=f"{label} distribution across frameworks",
           xlabel=label, ylabel="% of included bugs", ylim=(0, 100))
    ax.legend(frameon=False, ncol=2)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    fig = ax.get_figure()
    fig.savefig(output / f"{kind}_comparison.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step6-results", type=Path,
                        default=HERE.parent / "step6_individual_framework_analysis" / "results")
    parser.add_argument("--step9-results", type=Path,
                        default=HERE.parent / "step9_individual_framework_analysis" / "results")
    args = parser.parse_args()

    distributions = {kind: {} for kind, _, _ in DISTRIBUTIONS}
    sample_sizes = {}
    for index, (name, folder, expected) in enumerate(FRAMEWORKS):
        results = args.step6_results if index < 2 else args.step9_results
        suffix = "table" if index < 2 else "distribution"
        for kind, prefix, _ in DISTRIBUTIONS:
            path = results / folder / f"{kind}_{suffix}.csv"
            try:
                counts = read_counts(path, prefix)
            except (OSError, ValueError) as error:
                parser.error(str(error))
            if counts.sum() != expected:
                parser.error(f"{path} totals {counts.sum()}, expected {expected} for {name}.")
            distributions[kind][name] = counts
        sample_sizes[name] = expected

    output = HERE / "results"
    output.mkdir(exist_ok=True)
    for kind, _, label in DISTRIBUTIONS:
        write_comparison(distributions[kind], sample_sizes, kind, label, output)
    summary = pd.Series(sample_sizes, name="Included")
    summary.to_csv(output / "framework_sample_sizes.csv", index_label="Framework")
    print(summary.to_string())
    print(f"Results saved to {output}")


if __name__ == "__main__":
    main()

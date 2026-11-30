
"""
Task 13.3.1 and 13.3.2

Threshold Sensitivity Analysis

Evaluates:
    1. Runtime tolerance
    2. Behavioral test reduction thresholds
    3. Planned invocation overhead thresholds
    4. Candidate detection rate thresholds
    5. Minimum failing-test thresholds
    6. Behavioral failure proportion thresholds

All experimental measurements are loaded
from previously generated CSV files.

Threshold values are exploratory criteria.
"""

import csv
import json

from pathlib import Path


# ==========================================
# 1. Directory configuration
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

COMPARISON_DIR = BASE_DIR.parent

PARAMETER_DIR = (
    COMPARISON_DIR / "parameter_evaluation"
)

PARAMETER_RESULTS = PARAMETER_DIR / "results"

RUNTIME_RESULTS = (
    PARAMETER_DIR
    / "runtime_evaluation"
    / "results"
)

RESULTS_DIR = BASE_DIR / "results"

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


# ==========================================
# 2. Exploratory threshold configuration
# ==========================================

RUNTIME_THRESHOLDS = [1, 2, 5, 10]

TEST_REDUCTION_THRESHOLDS = [
    0, 10, 20, 30
]

INVOCATION_OVERHEAD_THRESHOLDS = [
    0, 10, 20, 30
]

DETECTION_RATE_THRESHOLDS = [
    60, 80, 90, 100
]

MINIMUM_FAILURE_THRESHOLDS = [
    1, 2, 3
]

FAILURE_PROPORTION_THRESHOLDS = [
    25, 50, 75, 100
]


# ==========================================
# 3. CSV helper functions
# ==========================================

def read_csv(path):

    with path.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        return list(
            csv.DictReader(file)
        )


def write_csv(filename, rows):

    if not rows:
        return

    path = RESULTS_DIR / filename

    with path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(
                rows[0].keys()
            ),
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated: {filename}")


def percentage(numerator, denominator):

    if denominator == 0:

        raise ValueError(
            "Percentage denominator is zero."
        )

    return round(
        numerator / denominator * 100,
        2,
    )


# ==========================================
# 4. Locate completed full benchmark
# ==========================================

def find_full_benchmark():

    candidates = []

    for directory in RUNTIME_RESULTS.iterdir():

        manifest = (
            directory / "benchmark_metadata.json"
        )

        if not manifest.is_file():
            continue

        metadata = json.loads(
            manifest.read_text(
                encoding="utf-8-sig"
            )
        )

        if (
            metadata["Completion_Status"]
            == "Completed"

            and metadata["Measured_Repetitions"]
            == 10

            and metadata[
                "Expected_Measured_Executions"
            ] == 200
        ):

            candidates.append(directory)

    if not candidates:

        raise RuntimeError(
            "Completed full benchmark not found."
        )

    return sorted(candidates)[-1]


# ==========================================
# 5. Runtime tolerance sensitivity
# ==========================================

def evaluate_runtime(runtime):

    summary = []
    details = []

    for threshold in RUNTIME_THRESHOLDS:

        accepted = 0

        for row in runtime:

            baseline = float(
                row["Baseline_Median_s"]
            )

            improved = float(
                row["Improved_Median_s"]
            )

            change = (
                (baseline - improved)
                / baseline * 100
            )

            within = (
                abs(change) <= threshold
            )

            accepted += int(within)

            details.append({
                "Defect_ID": row["Defect_ID"],
                "Revision": row["Revision"],
                "Tolerance_pct": threshold,
                "Runtime_Reduction_pct": (
                    round(change, 4)
                ),
                "Absolute_Difference_pct": (
                    round(abs(change), 4)
                ),
                "Within_Tolerance": within,
            })

        summary.append({
            "Tolerance_pct": threshold,
            "Accepted_Configurations": accepted,
            "Total_Configurations": len(runtime),
            "Accepted_pct": percentage(
                accepted,
                len(runtime),
            ),
        })

    return summary, details


# ==========================================
# 6. Overall acceptance thresholds
# ==========================================

def evaluate_acceptance(matched):

    baseline_tests = sum(
        int(row["Baseline_Behavioral_Tests"])
        for row in matched
    )

    improved_tests = sum(
        int(row["Improved_Behavioral_Tests"])
        for row in matched
    )

    baseline_invocations = sum(
        int(row["Baseline_Planned_Invocations"])
        for row in matched
    )

    improved_invocations = sum(
        int(row["Improved_Planned_Invocations"])
        for row in matched
    )

    test_reduction = (
        (baseline_tests - improved_tests)
        / baseline_tests * 100
    )

    invocation_overhead = (
        (
            improved_invocations
            - baseline_invocations
        )
        / baseline_invocations * 100
    )

    detection_rate = (
        sum(
            int(row["Improved_Candidate_Detected"])
            for row in matched
        )
        / len(matched) * 100
    )

    results = []

    metric_configs = [
        (
            "Behavioral_Test_Reduction",
            test_reduction,
            TEST_REDUCTION_THRESHOLDS,
            "Minimum",
        ),
        (
            "Planned_Invocation_Overhead",
            invocation_overhead,
            INVOCATION_OVERHEAD_THRESHOLDS,
            "Maximum",
        ),
        (
            "Candidate_Detection_Rate",
            detection_rate,
            DETECTION_RATE_THRESHOLDS,
            "Minimum",
        ),
    ]

    for metric, observed, thresholds, rule in (
        metric_configs
    ):

        for threshold in thresholds:

            if rule == "Minimum":

                accepted = observed >= threshold

            else:

                accepted = observed <= threshold

            results.append({
                "Metric": metric,
                "Threshold_Type": rule,
                "Threshold_pct": threshold,
                "Observed_pct": round(
                    observed, 4
                ),
                "Threshold_Satisfied": accepted,
            })

    return results


# ==========================================
# 7. Minimum failure-count sensitivity
# ==========================================

def evaluate_failure_counts(matched):

    summary = []
    details = []

    for threshold in MINIMUM_FAILURE_THRESHOLDS:

        for methodology, prefix in [
            ("Conventional", "Baseline"),
            ("Improved", "Improved"),
        ]:

            detected = 0

            for row in matched:

                failures = int(
                    row[f"{prefix}_Buggy_Failures"]
                )

                candidate = int(
                    row[f"{prefix}_Candidate_Detected"]
                )

                accepted = (
                    candidate == 1
                    and failures >= threshold
                )

                detected += int(accepted)

                details.append({
                    "Defect_ID": row["Defect_ID"],
                    "Methodology": methodology,
                    "Minimum_Failures": threshold,
                    "Observed_Failures": failures,
                    "Meets_Detection_Threshold": (
                        accepted
                    ),
                })

            summary.append({
                "Minimum_Failures": threshold,
                "Methodology": methodology,
                "Candidate_Defects_Detected": (
                    detected
                ),
                "Total_Defects": len(matched),
                "Detection_Rate_pct": percentage(
                    detected,
                    len(matched),
                ),
            })

    return summary, details


# ==========================================
# 8. Failure proportion sensitivity
# ==========================================

def evaluate_failure_proportion(matched):

    summary = []
    details = []

    for threshold in FAILURE_PROPORTION_THRESHOLDS:

        for methodology, prefix in [
            ("Conventional", "Baseline"),
            ("Improved", "Improved"),
        ]:

            detected = 0

            for row in matched:

                failures = int(
                    row[f"{prefix}_Buggy_Failures"]
                )

                tests = int(
                    row[
                        f"{prefix}_Behavioral_Tests"
                    ]
                )

                candidate = int(
                    row[
                        f"{prefix}_Candidate_Detected"
                    ]
                )

                rate = failures / tests * 100

                accepted = (
                    candidate == 1
                    and rate >= threshold
                )

                detected += int(accepted)

                details.append({
                    "Defect_ID": row["Defect_ID"],
                    "Methodology": methodology,
                    "Minimum_Failure_Rate_pct": (
                        threshold
                    ),
                    "Behavioral_Tests": tests,
                    "Buggy_Failures": failures,
                    "Observed_Failure_Rate_pct": (
                        round(rate, 4)
                    ),
                    "Meets_Detection_Threshold": (
                        accepted
                    ),
                })

            summary.append({
                "Minimum_Failure_Rate_pct": (
                    threshold
                ),
                "Methodology": methodology,
                "Candidate_Defects_Detected": (
                    detected
                ),
                "Total_Defects": len(matched),
                "Detection_Rate_pct": percentage(
                    detected,
                    len(matched),
                ),
            })

    return summary, details


# ==========================================
# 9. Main evaluation
# ==========================================

def main():

    matched = read_csv(
        PARAMETER_RESULTS
        / "matched_experiment_comparison.csv"
    )

    benchmark = find_full_benchmark()

    runtime = read_csv(
        benchmark
        / "runtime_comparison.csv"
    )

    raw = read_csv(
        benchmark
        / "runtime_measurements.csv"
    )

    measured = [
        row for row in raw
        if row["Phase"] == "Measured"
    ]

    assert len(matched) == 5

    assert len(runtime) == 10

    assert len(raw) == 220

    assert len(measured) == 200

    assert all(
        row["Outcome_Consistent"].lower()
        == "true"
        for row in raw
    )

    runtime_summary, runtime_details = (
        evaluate_runtime(runtime)
    )

    acceptance = evaluate_acceptance(
        matched
    )

    count_summary, count_details = (
        evaluate_failure_counts(matched)
    )

    proportion_summary, proportion_details = (
        evaluate_failure_proportion(matched)
    )

    write_csv(
        "runtime_tolerance_summary.csv",
        runtime_summary,
    )

    write_csv(
        "runtime_tolerance_details.csv",
        runtime_details,
    )

    write_csv(
        "acceptance_threshold_results.csv",
        acceptance,
    )

    write_csv(
        "failure_count_threshold_summary.csv",
        count_summary,
    )

    write_csv(
        "failure_count_threshold_details.csv",
        count_details,
    )

    write_csv(
        "failure_proportion_threshold_summary.csv",
        proportion_summary,
    )

    write_csv(
        "failure_proportion_threshold_details.csv",
        proportion_details,
    )

    metadata = {
        "Benchmark": benchmark.name,
        "Measured_Executions": len(measured),
        "Matched_Defects": len(matched),
        "Runtime_Thresholds": (
            RUNTIME_THRESHOLDS
        ),
        "Test_Reduction_Thresholds": (
            TEST_REDUCTION_THRESHOLDS
        ),
        "Invocation_Overhead_Thresholds": (
            INVOCATION_OVERHEAD_THRESHOLDS
        ),
        "Detection_Rate_Thresholds": (
            DETECTION_RATE_THRESHOLDS
        ),
        "Minimum_Failure_Thresholds": (
            MINIMUM_FAILURE_THRESHOLDS
        ),
        "Failure_Proportion_Thresholds": (
            FAILURE_PROPORTION_THRESHOLDS
        ),
        "Interpretation": (
            "Exploratory retrospective sensitivity "
            "analysis; not industry standards."
        ),
    }

    (
        RESULTS_DIR
        / "threshold_configuration.json"
    ).write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    print("\n===== RUNTIME TOLERANCE =====")

    for row in runtime_summary:

        print(
            f"{row['Tolerance_pct']}%: "
            f"{row['Accepted_Configurations']}/"
            f"{row['Total_Configurations']} "
            f"({row['Accepted_pct']}%)"
        )

    print("\n===== ACCEPTANCE THRESHOLDS =====")

    for row in acceptance:

        print(
            f"{row['Metric']} | "
            f"Threshold={row['Threshold_pct']}% | "
            f"Observed={row['Observed_pct']}% | "
            f"Accepted={row['Threshold_Satisfied']}"
        )

    print("\n===== FAILURE COUNT THRESHOLDS =====")

    for row in count_summary:

        print(
            f"k={row['Minimum_Failures']} | "
            f"{row['Methodology']} | "
            f"{row['Candidate_Defects_Detected']}/"
            f"{row['Total_Defects']} "
            f"({row['Detection_Rate_pct']}%)"
        )

    print(
        "\n===== FAILURE PROPORTION THRESHOLDS ====="
    )

    for row in proportion_summary:

        print(
            f"Threshold="
            f"{row['Minimum_Failure_Rate_pct']}% | "
            f"{row['Methodology']} | "
            f"{row['Candidate_Defects_Detected']}/"
            f"{row['Total_Defects']} "
            f"({row['Detection_Rate_pct']}%)"
        )

    print("\n===== ANALYSIS COMPLETE =====")

    print("Benchmark:", benchmark.name)

    print("Historical defects:", len(matched))

    print(
        "Thresholds are exploratory and "
        "do not constitute formal equivalence tests."
    )

    print("Results:", RESULTS_DIR)


if __name__ == "__main__":
    main()


"""
Task 13.2: Extended Parameter Evaluation

Evaluates:
    P04 - Behavioral test count reduction
    P05 - Planned invocation overhead
    P07 - Oracle dependency
    P08 - Source validity
    P09 - Transformation coverage
    P10 - Framework coverage
    P11 - Root cause coverage
    P12 - Symptom coverage

Numerical results are extracted from generated CSVs.

Qualitative classifications are manually reviewed
experimental metadata, not automatically inferred.
"""

import csv

from pathlib import Path
from collections import Counter


BASE_DIR = Path(__file__).resolve().parent

RESULTS_DIR = BASE_DIR / "results"


# ==========================================
# 1. CSV helper functions
# ==========================================

def read_csv(filename):

    with (RESULTS_DIR / filename).open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        return list(csv.DictReader(file))


def write_csv(filename, rows):

    if not rows:
        return

    with (RESULTS_DIR / filename).open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated: {filename}")


def percentage(numerator, denominator):

    if denominator == 0:
        return ""

    return round(
        numerator / denominator * 100,
        2,
    )


# ==========================================
# 2. Reviewed taxonomy metadata
# ==========================================

TAXONOMY = {
    "MR01": {
        "Root_Cause": "R5",
        "Symptom": "S2",
        "Component": "DP",
        "Classification_Status": "Reviewed",
    },
    "MR02": {
        "Root_Cause": "R5",
        "Symptom": "S2",
        "Component": "AC",
        "Classification_Status": "Reviewed",
    },
    "MR03": {
        "Root_Cause": "R3",
        "Symptom": "S2",
        "Component": "AC",
        "Classification_Status": "Reviewed",
    },
    "MR04": {
        "Root_Cause": "R4",
        "Symptom": "S2",
        "Component": "FM",
        "Classification_Status": "Reviewed",
    },
    "MR05": {
        "Root_Cause": "R5",
        "Symptom": "S3",
        "Component": "CS",
        "Classification_Status": (
            "Provisional; S1 also observed"
        ),
    },
    "EV01": {
        "Root_Cause": "R4",
        "Symptom": "S1",
        "Component": "CS",
        "Classification_Status": "Reviewed",
    },
    "EV02": {
        "Root_Cause": "R3",
        "Symptom": "S2",
        "Component": "AC",
        "Classification_Status": "Reviewed",
    },
    "EV03": {
        "Root_Cause": "R5",
        "Symptom": "S1",
        "Component": "FM",
        "Classification_Status": "Reviewed",
    },
    "EV04": {
        "Root_Cause": "R5",
        "Symptom": "S2",
        "Component": "CS",
        "Classification_Status": "Reviewed",
    },
    "EV05": {
        "Root_Cause": "R4",
        "Symptom": "S2",
        "Component": "AC",
        "Classification_Status": "Reviewed",
    },
}


# ==========================================
# 3. Qualitative methodology assessment
# ==========================================

QUALITATIVE_METADATA = [
    {
        "Defect_ID": "MR01",
        "Improved_Experiment": "MR_01_V2",
        "Transformation": "Shard substitution",
        "Oracle_Type": "Hybrid",
        "Explicit_Oracle": "Yes",
        "Cross_Execution_Relation": "Yes",
        "Source_Reuse": "Yes",
        "Source_Validity_Check": "Yes",
        "Buggy_Source_Status": "Valid",
        "Primary_Detection": (
            "Selector invocation consistency"
        ),
        "Followup_Count": 2,
        "Limitation": (
            "Mocked selector; explicit source checks"
        ),
    },
    {
        "Defect_ID": "MR02",
        "Improved_Experiment": "MR_02_V2",
        "Transformation": "Permutation equivariance",
        "Oracle_Type": "Hybrid",
        "Explicit_Oracle": "Yes",
        "Cross_Execution_Relation": "Yes",
        "Source_Reuse": "Yes",
        "Source_Validity_Check": "Yes",
        "Buggy_Source_Status": (
            "Underlying tool execution valid; "
            "summary defective"
        ),
        "Primary_Detection": (
            "Summary permutation violation"
        ),
        "Followup_Count": 2,
        "Limitation": (
            "Deterministic replay client; "
            "no live model execution"
        ),
    },
    {
        "Defect_ID": "MR03",
        "Improved_Experiment": "MR_03_V2",
        "Transformation": (
            "Configuration transformation"
        ),
        "Oracle_Type": "Hybrid",
        "Explicit_Oracle": "Yes",
        "Cross_Execution_Relation": "Yes",
        "Source_Reuse": "Yes",
        "Source_Validity_Check": "Yes",
        "Buggy_Source_Status": "Invalid",
        "Primary_Detection": (
            "Source context type assertion"
        ),
        "Followup_Count": 2,
        "Limitation": (
            "Numerical relation not reached "
            "on buggy revision"
        ),
    },
    {
        "Defect_ID": "MR04",
        "Improved_Experiment": "MR_04_V2",
        "Transformation": (
            "Positive-to-zero boundary"
        ),
        "Oracle_Type": "Hybrid",
        "Explicit_Oracle": "Yes",
        "Cross_Execution_Relation": "Yes",
        "Source_Reuse": "Yes",
        "Source_Validity_Check": "Yes",
        "Buggy_Source_Status": "Valid",
        "Primary_Detection": (
            "Zero-history output assertion"
        ),
        "Followup_Count": 3,
        "Limitation": (
            "Empty-slice assertion equivalent "
            "to expected empty output; mocked API"
        ),
    },
    {
        "Defect_ID": "MR05",
        "Improved_Experiment": "MR_05_V3",
        "Transformation": (
            "Inline-to-recursive schema transformation"
        ),
        "Oracle_Type": "Hybrid",
        "Explicit_Oracle": "Yes",
        "Cross_Execution_Relation": "Yes",
        "Source_Reuse": "No",
        "Source_Validity_Check": "Yes",
        "Buggy_Source_Status": "Valid",
        "Primary_Detection": (
            "Follow-up schema assertion "
            "or execution exception"
        ),
        "Followup_Count": 3,
        "Limitation": (
            "Additional utility invocations; "
            "recursion not isolated from "
            "reference introduction"
        ),
    },
]


# ==========================================
# 4. Numerical evaluation
# ==========================================

def numerical_evaluation(comparisons):

    baseline_tests = sum(
        int(row["Baseline_Behavioral_Tests"])
        for row in comparisons
    )

    improved_tests = sum(
        int(row["Improved_Behavioral_Tests"])
        for row in comparisons
    )

    baseline_invocations = sum(
        int(row["Baseline_Planned_Invocations"])
        for row in comparisons
    )

    improved_invocations = sum(
        int(row["Improved_Planned_Invocations"])
        for row in comparisons
    )

    baseline_detected = sum(
        int(row["Baseline_Candidate_Detected"])
        for row in comparisons
    )

    improved_detected = sum(
        int(row["Improved_Candidate_Detected"])
        for row in comparisons
    )

    total_defects = len(comparisons)

    return [
        {
            "Parameter": "Behavioral_Test_Count",
            "Baseline": baseline_tests,
            "Improved": improved_tests,
            "Change_pct": percentage(
                improved_tests - baseline_tests,
                baseline_tests,
            ),
            "Measurement_Type": "Observed",
        },
        {
            "Parameter": "Planned_Target_Invocations",
            "Baseline": baseline_invocations,
            "Improved": improved_invocations,
            "Change_pct": percentage(
                improved_invocations
                - baseline_invocations,
                baseline_invocations,
            ),
            "Measurement_Type": "Design-derived",
        },
        {
            "Parameter": "Candidate_Defects_Detected",
            "Baseline": baseline_detected,
            "Improved": improved_detected,
            "Change_pct": percentage(
                improved_detected - baseline_detected,
                baseline_detected,
            ),
            "Measurement_Type": "XML-derived candidate",
        },
        {
            "Parameter": "Candidate_Detection_Rate_pct",
            "Baseline": percentage(
                baseline_detected,
                total_defects,
            ),
            "Improved": percentage(
                improved_detected,
                total_defects,
            ),
            "Change_pct": percentage(
                improved_detected - baseline_detected,
                baseline_detected,
            ),
            "Measurement_Type": "XML-derived candidate",
        },
    ]


# ==========================================
# 5. Taxonomy coverage evaluation
# ==========================================

def taxonomy_coverage(experiments):

    rows = []

    unique = set()

    for experiment in experiments:

        if experiment["Include_Final"].lower() != "true":
            continue

        defect_id = experiment["Defect_ID"]

        methodology = experiment["Methodology"]

        key = (methodology, defect_id)

        if key in unique:

            raise RuntimeError(
                f"Duplicate defect: {key}"
            )

        unique.add(key)

        rows.append({
            "Experiment": experiment["Experiment"],
            "Methodology": methodology,
            "Defect_ID": defect_id,
            "Framework": experiment["Framework"],
            "PR": experiment["PR"],
            **TAXONOMY[defect_id],
            "Candidate_Detected": experiment[
                "Candidate_Defect_Detected"
            ],
        })

    return rows


def category_summary(taxonomy_rows):

    groups = {
        "All_Conventional_10": [
            row for row in taxonomy_rows
            if row["Methodology"] == "Conventional"
        ],
        "Matched_Conventional_5": [
            row for row in taxonomy_rows
            if row["Methodology"] == "Conventional"
            and row["Defect_ID"].startswith("MR")
        ],
        "Matched_Improved_5": [
            row for row in taxonomy_rows
            if row["Methodology"] == "Improved"
        ],
    }

    summary = []

    for group, rows in groups.items():

        for category_type in [
            "Framework",
            "Root_Cause",
            "Symptom",
            "Component",
        ]:

            counts = Counter(
                row[category_type]
                for row in rows
            )

            detected_counts = Counter(
                row[category_type]
                for row in rows
                if row["Candidate_Detected"] == "1"
            )

            for category, count in sorted(
                counts.items()
            ):

                summary.append({
                    "Comparison_Group": group,
                    "Category_Type": category_type,
                    "Category": category,
                    "Evaluated_Defects": count,
                    "Candidate_Detected": (
                        detected_counts[category]
                    ),
                    "Candidate_Detection_Rate_pct": (
                        percentage(
                            detected_counts[category],
                            count,
                        )
                    ),
                })

    return summary


# ==========================================
# 6. Qualitative summary
# ==========================================

def qualitative_summary():

    rows = QUALITATIVE_METADATA

    total = len(rows)

    metrics = {
        "Hybrid_Oracle_Experiments": sum(
            row["Oracle_Type"] == "Hybrid"
            for row in rows
        ),
        "Explicit_Oracle_Experiments": sum(
            row["Explicit_Oracle"] == "Yes"
            for row in rows
        ),
        "Cross_Execution_Relation_Experiments": sum(
            row["Cross_Execution_Relation"] == "Yes"
            for row in rows
        ),
        "Source_Reuse_Experiments": sum(
            row["Source_Reuse"] == "Yes"
            for row in rows
        ),
        "Source_Validity_Check_Experiments": sum(
            row["Source_Validity_Check"] == "Yes"
            for row in rows
        ),
    }

    summary = []

    for metric, count in metrics.items():

        summary.append({
            "Metric": metric,
            "Count": count,
            "Total_Experiments": total,
            "Percentage": percentage(
                count,
                total,
            ),
        })

    return summary


# ==========================================
# 7. Main function
# ==========================================

def main():

    comparisons = read_csv(
        "matched_experiment_comparison.csv"
    )

    experiments = read_csv(
        "experiment_results.csv"
    )

    numerical = numerical_evaluation(
        comparisons
    )

    taxonomy_rows = taxonomy_coverage(
        experiments
    )

    category_rows = category_summary(
        taxonomy_rows
    )

    qualitative = qualitative_summary()

    write_csv(
        "extended_numerical_parameters.csv",
        numerical,
    )

    write_csv(
        "qualitative_parameter_evaluation.csv",
        QUALITATIVE_METADATA,
    )

    write_csv(
        "qualitative_parameter_summary.csv",
        qualitative,
    )

    write_csv(
        "taxonomy_coverage.csv",
        taxonomy_rows,
    )

    write_csv(
        "category_detection_summary.csv",
        category_rows,
    )

    print("\n===== NUMERICAL PARAMETERS =====")

    for row in numerical:

        print(
            f"{row['Parameter']}: "
            f"{row['Baseline']} -> "
            f"{row['Improved']} "
            f"(change: {row['Change_pct']}%)"
        )

    print("\n===== QUALITATIVE PARAMETERS =====")

    for row in qualitative:

        print(
            f"{row['Metric']}: "
            f"{row['Count']}/"
            f"{row['Total_Experiments']} "
            f"({row['Percentage']}%)"
        )

    print("\n===== CATEGORY COVERAGE =====")

    all_baseline = [
        row for row in taxonomy_rows
        if row["Methodology"] == "Conventional"
    ]

    for category_type in [
        "Framework",
        "Root_Cause",
        "Symptom",
        "Component",
    ]:

        counts = Counter(
            row[category_type]
            for row in all_baseline
        )

        print(
            f"{category_type}: "
            f"{dict(sorted(counts.items()))}"
        )

    print("\n===== RESEARCH LIMITATIONS =====")

    print(
        "Qualitative metadata is manually classified."
    )

    print(
        "MR05 symptom classification is provisional."
    )

    print(
        "Candidate detections require failure attribution."
    )

    print(
        "Invocation counts are not instrumented."
    )

    print(
        "\nExtended parameter evaluation completed."
    )


if __name__ == "__main__":
    main()

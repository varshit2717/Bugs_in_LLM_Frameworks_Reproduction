
"""
Final Methodology Comparison

M1: Conventional baseline testing
M2: Initial metamorphic testing
M3: Improved hybrid metamorphic testing

Primary scope: 5 matched historical defects
Secondary scope: 10 historical defects
"""

import csv
import json
import hashlib
import shutil

from pathlib import Path
from collections import Counter


# ==========================================
# 1. Directory configuration
# ==========================================

BASE = Path(__file__).resolve().parent
COMPARISON = BASE.parent

RESULTS = BASE / "results"
EVIDENCE = BASE / "evidence"

RESULTS.mkdir(parents=True, exist_ok=True)
EVIDENCE.mkdir(parents=True, exist_ok=True)

PARAMETERS = (
    COMPARISON
    / "parameter_evaluation"
    / "results"
)

MASTER = (
    COMPARISON
    / "master_results"
    / "master_experiments.csv"
)

RUNTIME = (
    COMPARISON
    / "parameter_evaluation"
    / "runtime_evaluation"
    / "results"
    / "20261115_181553_692137"
)

THRESHOLDS = (
    COMPARISON
    / "threshold_sensitivity"
    / "results"
)

SENSITIVITY = (
    COMPARISON
    / "threshold_sensitivity"
    / "input_parameter_experiments"
    / "combined_analysis"
    / "results"
)


# ==========================================
# 2. Utility functions
# ==========================================

def read_csv(path):

    assert path.is_file(), f"Missing: {path}"

    with path.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        return list(csv.DictReader(file))


def write_csv(filename, rows):

    assert rows, f"Empty dataset: {filename}"

    fields = list(dict.fromkeys(

        key
        for row in rows
        for key in row

    ))

    with (RESULTS / filename).open(

        "w",
        encoding="utf-8-sig",
        newline="",

    ) as file:

        writer = csv.DictWriter(

            file,
            fieldnames=fields,

        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated: {filename}")


def number(value):

    return int(float(value))


def pct(numerator, denominator):

    return round(
        numerator / denominator * 100, 2
    ) if denominator else "N/A"


def boolean(value):

    return str(value).strip().lower() in (
        "true", "yes", "1", "1.0"
    )


def normalize_id(value):

    return (
        str(value)
        .strip()
        .upper()
        .replace("-", "")
        .replace("_", "")
    )


# ==========================================
# 3. Load previously validated datasets
# ==========================================

experiment_rows = read_csv(
    PARAMETERS / "experiment_results.csv"
)

master_rows = read_csv(MASTER)

matched_rows = read_csv(
    PARAMETERS / "matched_experiment_comparison.csv"
)

taxonomy_rows = read_csv(
    PARAMETERS / "taxonomy_coverage.csv"
)

qualitative_rows = read_csv(
    PARAMETERS / "qualitative_parameter_evaluation.csv"
)

numerical_rows = read_csv(
    PARAMETERS / "extended_numerical_parameters.csv"
)

sensitivity_summary = read_csv(
    SENSITIVITY / "overall_sensitivity_summary.csv"
)[0]

pooled_oracles = read_csv(
    SENSITIVITY / "pooled_oracle_summary.csv"
)[0]


# ==========================================
# 4. Historical defect configuration
# ==========================================

DEFECTS = [

    "MR01",
    "MR02",
    "MR03",
    "MR04",
    "MR05",

]

# Verified diagnostic-test exclusions
# for the original MR test suites.
#
# These counts come from the previously
# recorded original MR experiment design.

INITIAL_DIAGNOSTICS = {

    "MR01": 0,
    "MR02": 1,
    "MR03": 1,
    "MR04": 1,
    "MR05": 0,

}

M1 = "M1_Conventional"

M2 = "M2_Initial_MR"

M3 = "M3_Improved_MR"


# ==========================================
# 5. Locate corresponding evidence
# ==========================================

def find_experiment(experiment_id):

    matches = [

        row
        for row in experiment_rows

        if normalize_id(row["Experiment"])
        == normalize_id(experiment_id)

        and boolean(row["Include_Final"])

    ]

    assert len(matches) == 1, (
        f"Cannot uniquely locate {experiment_id}"
    )

    return matches[0]


def find_initial(defect_id):

    matches = [

        row
        for row in master_rows

        if normalize_id(row["Experiment"])
        == defect_id

        and row["Phase"].strip().upper() == "MR"

    ]

    assert len(matches) == 1, (
        f"Missing initial experiment: {defect_id}"
    )

    return matches[0]


matched_lookup = {

    normalize_id(row["Defect_ID"]): row

    for row in matched_rows

}

assert set(matched_lookup) == set(DEFECTS)


# ==========================================
# 6. Normalize conventional and improved
# ==========================================

def normalize_validated(

    row,
    defect_id,
    methodology,
    planned_invocations,

):

    assert boolean(
        row["Matching_Test_Cases"]
    )

    for revision in ["Buggy", "Fixed"]:

        assert number(
            row[f"{revision}_Errors"]
        ) == 0

        assert number(
            row[f"{revision}_Skipped"]
        ) == 0

    behavioral = number(
        row["Buggy_Behavioral_Tests"]
    )

    failed = number(
        row["Buggy_Behavioral_Failed"]
    )

    passed = number(
        row["Buggy_Behavioral_Passed"]
    )

    fixed = number(
        row["Fixed_Behavioral_Passed"]
    )

    diagnostics = number(
        row["Environment_Tests"]
    )

    assert behavioral == failed + passed
    assert behavioral == fixed

    assert number(
        row["Fixed_Behavioral_Tests"]
    ) == behavioral

    assert number(
        row["Buggy_Total"]
    ) == behavioral + diagnostics

    assert number(
        row["Fixed_Total"]
    ) == behavioral + diagnostics

    assert number(
        row["Fixed_Failed"]
    ) == 0

    return {

        "Defect_ID": defect_id,

        "Framework": row["Framework"],

        "PR": number(row["PR"]),

        "Methodology": methodology,

        "Experiment": row["Experiment"],

        "Collected_Tests": number(
            row["Buggy_Total"]
        ),

        "Environment_Tests": diagnostics,

        "Behavioral_Tests": behavioral,

        "Buggy_Failures": failed,

        "Buggy_Passes": passed,

        "Fixed_Passes": fixed,

        "Fixed_Failures": 0,

        "Historical_Defect_Detected": number(
            row["Candidate_Defect_Detected"]
        ),

        "Behavioral_Failure_Rate_pct": pct(
            failed,
            behavioral,
        ),

        "Fixed_Pass_Rate_pct": pct(
            fixed,
            behavioral,
        ),

        "Planned_Target_Invocations": (
            planned_invocations
        ),

        "Evidence_Type": (
            "XML-derived validated summary"
        ),

        "Evidence_Source": (
            "parameter_evaluation/results/"
            "experiment_results.csv"
        ),

    }


# ==========================================
# 7. Normalize initial MR evidence
# ==========================================

def normalize_initial(row, defect_id):

    diagnostics = INITIAL_DIAGNOSTICS[
        defect_id
    ]

    collected = number(row["Tests"])

    behavioral = collected - diagnostics

    failed = number(
        row["Buggy failures"]
    )

    passed = number(
        row["Buggy passes"]
    ) - diagnostics

    fixed = number(
        row["Fixed passes"]
    ) - diagnostics

    fixed_failed = number(
        row["Fixed failures"]
    )

    assert passed >= 0
    assert failed + passed == behavioral
    assert fixed == behavioral
    assert fixed_failed == 0

    return {

        "Defect_ID": defect_id,

        "Framework": row["Framework"],

        "PR": number(row["PR"]),

        "Methodology": M2,

        "Experiment": row["Experiment"],

        "Collected_Tests": collected,

        "Environment_Tests": diagnostics,

        "Behavioral_Tests": behavioral,

        "Buggy_Failures": failed,

        "Buggy_Passes": passed,

        "Fixed_Passes": fixed,

        "Fixed_Failures": fixed_failed,

        "Historical_Defect_Detected": int(
            failed > 0
            and fixed == behavioral
        ),

        "Behavioral_Failure_Rate_pct": pct(
            failed,
            behavioral,
        ),

        "Fixed_Pass_Rate_pct": pct(
            fixed,
            behavioral,
        ),

        "Planned_Target_Invocations": "N/A",

        "Evidence_Type": (
            "Prior recorded summary"
        ),

        "Evidence_Source": row[
            "Evidence source"
        ],

    }


# ==========================================
# 8. Construct matched three-way dataset
# ==========================================

details = []

for defect_id in DEFECTS:

    match = matched_lookup[defect_id]

    baseline = find_experiment(
        match["Baseline_Experiment"]
    )

    improved = find_experiment(
        match["Improved_Experiment"]
    )

    initial = find_initial(defect_id)

    before = normalize_validated(

        baseline,

        defect_id,

        M1,

        number(
            match["Baseline_Planned_Invocations"]
        ),

    )

    original = normalize_initial(

        initial,

        defect_id,

    )

    after = normalize_validated(

        improved,

        defect_id,

        M3,

        number(
            match["Improved_Planned_Invocations"]
        ),

    )

    assert (

        before["Framework"]
        == original["Framework"]
        == after["Framework"]

    )

    assert (

        before["PR"]
        == original["PR"]
        == after["PR"]

    )

    assert before["Behavioral_Tests"] == number(

        match["Baseline_Behavioral_Tests"]

    )

    assert after["Behavioral_Tests"] == number(

        match["Improved_Behavioral_Tests"]

    )

    details.extend([

        before,

        original,

        after,

    ])

assert len(details) == 15


# ==========================================
# 9. Methodology aggregation
# ==========================================

def aggregate(rows, methodology, scope):

    tests = sum(
        row["Behavioral_Tests"]
        for row in rows
    )

    failures = sum(
        row["Buggy_Failures"]
        for row in rows
    )

    fixed = sum(
        row["Fixed_Passes"]
        for row in rows
    )

    defects = len({

        row["Defect_ID"]
        for row in rows

    })

    detected = sum(

        row["Historical_Defect_Detected"]

        for row in rows

    )

    invocations = [

        row["Planned_Target_Invocations"]

        for row in rows

    ]

    invocation_total = (

        sum(invocations)

        if all(
            isinstance(value, int)
            for value in invocations
        )

        else "N/A"

    )

    return {

        "Scope": scope,

        "Methodology": methodology,

        "Historical_Defects": defects,

        "Frameworks": len({

            row["Framework"]
            for row in rows

        }),

        "Collected_Tests": sum(

            row["Collected_Tests"]
            for row in rows

        ),

        "Environment_Tests": sum(

            row["Environment_Tests"]
            for row in rows

        ),

        "Behavioral_Tests": tests,

        "Buggy_Failures": failures,

        "Buggy_Passes": tests - failures,

        "Fixed_Passes": fixed,

        "Fixed_Failures": tests - fixed,

        "Historical_Defects_Detected": detected,

        "Detection_Rate_pct": pct(
            detected,
            defects,
        ),

        "Behavioral_Failure_Rate_pct": pct(
            failures,
            tests,
        ),

        "Fixed_Pass_Rate_pct": pct(
            fixed,
            tests,
        ),

        "Planned_Target_Invocations": (
            invocation_total
        ),

        "Evidence_Type": (

            "; ".join(sorted({

                row["Evidence_Type"]
                for row in rows

            }))

        ),

    }


matched_summary = [

    aggregate(

        [

            row
            for row in details
            if row["Methodology"] == methodology

        ],

        methodology,

        "Matched_5",

    )

    for methodology in [M1, M2, M3]

]

summary_lookup = {

    row["Methodology"]: row

    for row in matched_summary

}

baseline_summary = summary_lookup[M1]
initial_summary = summary_lookup[M2]
improved_summary = summary_lookup[M3]

assert [

    row["Behavioral_Tests"]

    for row in matched_summary

] == [18, 18, 14]

assert [

    row["Buggy_Failures"]

    for row in matched_summary

] == [13, 13, 11]

assert all(

    row["Historical_Defects_Detected"] == 5

    for row in matched_summary

)


# ==========================================
# 10. Per-defect comparison
# ==========================================

per_defect = []

for defect_id in DEFECTS:

    rows = {

        row["Methodology"]: row

        for row in details

        if row["Defect_ID"] == defect_id

    }

    record = {

        "Defect_ID": defect_id,

        "Framework": rows[M1]["Framework"],

        "PR": rows[M1]["PR"],

    }

    for methodology in [M1, M2, M3]:

        for field in [

            "Behavioral_Tests",

            "Buggy_Failures",

            "Fixed_Passes",

            "Historical_Defect_Detected",

            "Planned_Target_Invocations",

        ]:

            record[
                f"{methodology}_{field}"
            ] = rows[methodology][field]

    record["Test_Count_Reduction_pct"] = pct(

        rows[M1]["Behavioral_Tests"]

        - rows[M3]["Behavioral_Tests"],

        rows[M1]["Behavioral_Tests"],

    )

    record["Invocation_Overhead_pct"] = pct(

        rows[M3]["Planned_Target_Invocations"]

        - rows[M1]["Planned_Target_Invocations"],

        rows[M1]["Planned_Target_Invocations"],

    )

    per_defect.append(record)


# ==========================================
# 11. Broader ten-defect comparison
# ==========================================

all_conventional = [

    normalize_validated(

        row,

        normalize_id(row["Defect_ID"]),

        M1,

        "N/A",

    )

    for row in experiment_rows

    if row["Methodology"].strip().lower()
    == "conventional"

    and boolean(row["Include_Final"])

]

assert len(all_conventional) == 10

all_initial = [

    row.copy()

    for row in details

    if row["Methodology"] == M2

]

ev_rows = [

    row

    for row in master_rows

    if row["Phase"].strip().upper() == "EV"

]

assert len(ev_rows) == 5

for row in ev_rows:

    tests = number(row["Tests"])

    failed = number(row["Buggy failures"])

    passed = number(row["Buggy passes"])

    fixed = number(row["Fixed passes"])

    fixed_failed = number(
        row["Fixed failures"]
    )

    assert failed + passed == tests
    assert fixed == tests
    assert fixed_failed == 0

    all_initial.append({

        "Defect_ID": normalize_id(
            row["Experiment"]
        ),

        "Framework": row["Framework"],

        "PR": number(row["PR"]),

        "Methodology": M2,

        "Experiment": row["Experiment"],

        "Collected_Tests": tests,

        "Environment_Tests": 0,

        "Behavioral_Tests": tests,

        "Buggy_Failures": failed,

        "Buggy_Passes": passed,

        "Fixed_Passes": fixed,

        "Fixed_Failures": fixed_failed,

        "Historical_Defect_Detected": int(
            failed > 0
        ),

        "Planned_Target_Invocations": "N/A",

        "Evidence_Type": (
            "Master experimental summary"
        ),

        "Evidence_Source": row[
            "Evidence source"
        ],

    })

assert len(all_initial) == 10

assert {

    (row["Framework"], row["PR"])

    for row in all_conventional

} == {

    (row["Framework"], row["PR"])

    for row in all_initial

}

broad_summary = [

    aggregate(

        all_conventional,

        M1,

        "Broad_10",

    ),

    aggregate(

        all_initial,

        "M2_Initial_MR_and_EV",

        "Broad_10",

    ),

]

assert [

    row["Behavioral_Tests"]

    for row in broad_summary

] == [52, 38]

assert [

    row["Historical_Defects_Detected"]

    for row in broad_summary

] == [10, 10]


# ==========================================
# 12. Numerical comparison
# ==========================================

test_reduction = pct(

    baseline_summary["Behavioral_Tests"]

    - improved_summary["Behavioral_Tests"],

    baseline_summary["Behavioral_Tests"],

)

invocation_overhead = pct(

    improved_summary["Planned_Target_Invocations"]

    - baseline_summary[
        "Planned_Target_Invocations"
    ],

    baseline_summary[
        "Planned_Target_Invocations"
    ],

)

numerical_comparison = [

    {

        "Metric": "Historical defects evaluated",

        "Conventional": 5,

        "Initial_MR": 5,

        "Improved_MR": 5,

        "Measurement_Type": "Matched scope",

    },

    {

        "Metric": "Behavioral test cases",

        "Conventional": 18,

        "Initial_MR": 18,

        "Improved_MR": 14,

        "Measurement_Type": (
            "Observed and recorded summaries"
        ),

    },

    {

        "Metric": "Behavioral test failures",

        "Conventional": 13,

        "Initial_MR": 13,

        "Improved_MR": 11,

        "Measurement_Type": (
            "Observed and recorded summaries"
        ),

    },

    {

        "Metric": "Historical defects detected",

        "Conventional": 5,

        "Initial_MR": 5,

        "Improved_MR": 5,

        "Measurement_Type": (
            "Historical candidate detection"
        ),

    },

    {

        "Metric": "Fixed pass rate (%)",

        "Conventional": 100,

        "Initial_MR": 100,

        "Improved_MR": 100,

        "Measurement_Type": (
            "Selected test configurations"
        ),

    },

    {

        "Metric": "Planned target invocations",

        "Conventional": (
            baseline_summary[
                "Planned_Target_Invocations"
            ]
        ),

        "Initial_MR": "N/A",

        "Improved_MR": (
            improved_summary[
                "Planned_Target_Invocations"
            ]
        ),

        "Measurement_Type": "Design-derived",

    },

]


# ==========================================
# 13. Matched taxonomy coverage
# ==========================================

taxonomy_lookup = {

    (

        row["Framework"],

        number(row["PR"]),

    ): row

    for row in taxonomy_rows

    if row["Methodology"].strip().lower()
    == "conventional"

}

coverage = []

for methodology in [M1, M2, M3]:

    rows = [

        row

        for row in details

        if row["Methodology"] == methodology

    ]

    classifications = [

        taxonomy_lookup[

            (row["Framework"], row["PR"])

        ]

        for row in rows

    ]

    for field, denominator in [

        ("Root_Cause", 9),

        ("Symptom", 6),

        ("Component", 4),

    ]:

        categories = sorted({

            row[field]
            for row in classifications

        })

        coverage.append({

            "Methodology": methodology,

            "Dimension": field,

            "Covered_Categories": (
                len(categories)
            ),

            "Taxonomy_Categories": denominator,

            "Coverage_pct": pct(

                len(categories),

                denominator,

            ),

            "Categories": ", ".join(
                categories
            ),

            "Scope": "Matched_5",

        })


# ==========================================
# 14. Preserve supporting evidence
# ==========================================

sources = [

    MASTER,

    PARAMETERS / "methodology_summary.csv",

    PARAMETERS / "experiment_results.csv",

    PARAMETERS / "individual_test_results.csv",

    PARAMETERS / "matched_experiment_comparison.csv",

    PARAMETERS / "extended_numerical_parameters.csv",

    PARAMETERS / "qualitative_parameter_evaluation.csv",

    PARAMETERS / "qualitative_parameter_summary.csv",

    PARAMETERS / "taxonomy_coverage.csv",

    PARAMETERS / "category_detection_summary.csv",

]

sources += [

    RUNTIME / name

    for name in [

        "benchmark_metadata.json",

        "runtime_comparison.csv",

        "runtime_measurements.csv",

        "runtime_summary.csv",

    ]

]

sources += sorted(

    path

    for path in THRESHOLDS.iterdir()

    if path.is_file()

    and path.suffix in [".csv", ".json"]

)

sources += sorted(

    path

    for path in SENSITIVITY.iterdir()

    if path.is_file()

    and path.suffix in [".csv", ".json"]

)

inventory = []

for source in sources:

    assert source.is_file(), (
        f"Evidence missing: {source}"
    )

    relative = source.relative_to(
        COMPARISON
    )

    destination = EVIDENCE / relative

    destination.parent.mkdir(

        parents=True,

        exist_ok=True,

    )

    shutil.copy2(

        source,

        destination,

    )

    original_hash = hashlib.sha256(

        source.read_bytes()

    ).hexdigest()

    copied_hash = hashlib.sha256(

        destination.read_bytes()

    ).hexdigest()

    assert original_hash == copied_hash

    inventory.append({

        "Original_Path": str(relative),

        "Archived_Path": str(

            destination.relative_to(BASE)

        ),

        "Size_Bytes": source.stat().st_size,

        "SHA256": original_hash,

        "Archive_Verified": True,

    })


# ==========================================
# 15. Research findings
# ==========================================

findings = [

    {

        "Finding_ID": "F01",

        "Dimension": "Historical defect detection",

        "Finding": (
            "All three methods detect the five "
            "matched historical defects."
        ),

        "Limitation": (
            "Selected known defects; not prospective "
            "bug detection effectiveness."
        ),

    },

    {

        "Finding_ID": "F02",

        "Dimension": "Test-case count",

        "Finding": (
            f"The improved method reduces matched "
            f"behavioral tests by {test_reduction}%."
        ),

        "Limitation": (
            "Fewer test cases do not necessarily "
            "mean fewer target executions."
        ),

    },

    {

        "Finding_ID": "F03",

        "Dimension": "Execution budget",

        "Finding": (
            f"Planned target invocations increase "
            f"by {invocation_overhead}%."
        ),

        "Limitation": (
            "Design-derived counts; target operations "
            "have different computational costs."
        ),

    },

    {

        "Finding_ID": "F04",

        "Dimension": "Oracle observability",

        "Finding": (

            f"The hybrid oracle flags "

            f"{pooled_oracles['Hybrid_Detected']} "

            f"of {pooled_oracles['Defect_Manifestations']} "

            "defect-manifesting configurations."

        ),

        "Limitation": (
            "Retrospective heterogeneous oracle "
            "ablation, with dependent configurations."
        ),

    },

    {

        "Finding_ID": "F05",

        "Dimension": "Parameter sensitivity",

        "Finding": (

            f"{sensitivity_summary['Total_Cases']} "

            "paired configurations were evaluated "

            "across five historical defects."

        ),

        "Limitation": (
            "Targeted inputs rather than a "
            "representative random sample."
        ),

    },

    {

        "Finding_ID": "F06",

        "Dimension": "Runtime",

        "Finding": (
            "Repeated runtime measurements are "
            "available for conventional and "
            "improved testing."
        ),

        "Limitation": (
            "No equivalent repeated runtime benchmark "
            "for the initial MR methodology."
        ),

    },

]


# ==========================================
# 16. Export final results
# ==========================================

write_csv(

    "matched_three_way_experiments.csv",

    details,

)

write_csv(

    "matched_three_way_summary.csv",

    matched_summary,

)

write_csv(

    "per_defect_methodology_comparison.csv",

    per_defect,

)

write_csv(

    "broad_ten_defect_comparison.csv",

    broad_summary,

)

write_csv(

    "final_numerical_comparison.csv",

    numerical_comparison,

)

write_csv(

    "matched_taxonomy_coverage.csv",

    coverage,

)

write_csv(

    "improved_qualitative_evaluation.csv",

    qualitative_rows,

)

write_csv(

    "final_research_findings.csv",

    findings,

)

write_csv(

    "final_evidence_inventory.csv",

    inventory,

)


# ==========================================
# 17. Final metadata
# ==========================================

metadata = {

    "Primary_Scope": (
        "Five matched historical defects"
    ),

    "Secondary_Scope": (
        "Ten historical defects"
    ),

    "Methodologies": [M1, M2, M3],

    "Matched_Experiments": 15,

    "Test_Count_Reduction_pct": test_reduction,

    "Planned_Invocation_Overhead_pct": (
        invocation_overhead
    ),

    "Runtime_Benchmark_ID": (
        "20261115_181553_692137"
    ),

    "Initial_MR_Diagnostic_Exclusions": (
        INITIAL_DIAGNOSTICS
    ),

    "Initial_MR_Evidence_Type": (
        "Prior recorded summary; raw XML "
        "not verified during consolidation"
    ),

    "Parameter_Sensitivity": (
        sensitivity_summary
    ),

    "Retrospective_Oracle_Ablation": (
        pooled_oracles
    ),

    "Archived_Evidence_Files": len(inventory),

    "Limitations": [

        "All historical defects were known "
        "before test design.",

        "Initial MR evidence has lower "
        "verification strength.",

        "Diagnostic exclusions for initial MR "
        "are based on prior experiment records.",

        "Initial MR planned invocation counts "
        "are not independently consolidated.",

        "Runtime comparison covers M1 and M3 only.",

        "Test-case grouping influences test counts.",

        "Taxonomy classifications use a single "
        "reviewer and include provisional labels.",

        "Parameter configurations are dependent.",

        "No statistical superiority or prospective "
        "detection effectiveness is claimed.",

    ],

}

(RESULTS / "final_comparison_metadata.json").write_text(

    json.dumps(metadata, indent=2),

    encoding="utf-8",

)


# ==========================================
# 18. Terminal summary
# ==========================================

print("\n===== MATCHED THREE-WAY COMPARISON =====")

for row in matched_summary:

    print(

        row["Methodology"],

        "| Tests:", row["Behavioral_Tests"],

        "| Buggy failures:", row["Buggy_Failures"],

        "| Fixed passes:", row["Fixed_Passes"],

        "| Defects detected:",

        row["Historical_Defects_Detected"],

    )

print("\n===== BROAD TEN-DEFECT COMPARISON =====")

for row in broad_summary:

    print(

        row["Methodology"],

        "| Tests:", row["Behavioral_Tests"],

        "| Defects detected:",

        row["Historical_Defects_Detected"],

    )

print("\n===== IMPROVEMENT SUMMARY =====")

print("Test-count reduction (%):", test_reduction)

print("Invocation overhead (%):", invocation_overhead)

print("Archived evidence files:", len(inventory))

print("Matched experiment records:", len(details))

print("\nFinal methodology consolidation completed.")

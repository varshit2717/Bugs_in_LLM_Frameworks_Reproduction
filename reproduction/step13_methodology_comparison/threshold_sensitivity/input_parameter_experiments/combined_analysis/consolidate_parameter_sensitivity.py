
"""
Combined Parameter Sensitivity Analysis

Project:
Bugs in LLM Agent Workflow Orchestration Frameworks

Experiments:
PV01 - LlamaIndex
PV02 - AutoGen
PV03 - AutoGen
PV04 - OpenAI Agents SDK
PV05 - CrewAI

Objectives:
1. Consolidate individual experimental observations.
2. Validate paired buggy and fixed outcomes.
3. Compare experiment and framework results.
4. Evaluate selected oracle conditions.
5. Record research findings and limitations.
"""

import csv
import json
import hashlib

from pathlib import Path
from collections import defaultdict


# ==========================================
# 1. Directory configuration
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

PV_ROOT = BASE_DIR.parent

RESULTS = BASE_DIR / "results"

RESULTS.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. Experiment configuration
# ==========================================

EXPERIMENTS = {

    "PV01": {
        "Framework": "LlamaIndex",
        "PR": 22169,
        "Root_Cause": "R5",
        "Symptom": "S2",
        "Component": "DP",
        "Expected_Cases": 11,
        "Expected_Buggy_Failures": 1,
        "Parameter": "Shard identifier value and type",
    },

    "PV02": {
        "Framework": "AutoGen",
        "PR": 5509,
        "Root_Cause": "R5",
        "Symptom": "S2",
        "Component": "AC",
        "Expected_Cases": 13,
        "Expected_Buggy_Failures": 9,
        "Parameter": "Tool count, order and identifiers",
    },

    "PV03": {
        "Framework": "AutoGen",
        "PR": 6337,
        "Root_Cause": "R3",
        "Symptom": "S2",
        "Component": "AC",
        "Expected_Cases": 9,
        "Expected_Buggy_Failures": 8,
        "Parameter": "Context buffer size",
    },

    "PV04": {
        "Framework": "OpenAI Agents SDK",
        "PR": 4365,
        "Root_Cause": "R4",
        "Symptom": "S2",
        "Component": "FM",
        "Expected_Cases": 18,
        "Expected_Buggy_Failures": 7,
        "Parameter": "Session history limit and size",
    },

    "PV05": {
        "Framework": "CrewAI",
        "PR": 5500,
        "Root_Cause": "R5",
        "Symptom": "S3",
        "Component": "CS",
        "Expected_Cases": 14,
        "Expected_Buggy_Failures": 13,
        "Parameter": "Schema and payload depth",
    },

}


# ==========================================
# 3. Utility functions
# ==========================================

def read_csv(path):

    assert path.is_file(), (
        f"Missing file: {path}"
    )

    with path.open(
        encoding="utf-8-sig",
        newline="",
    ) as file:

        return list(csv.DictReader(file))


def write_csv(filename, rows):

    assert rows, (
        f"Empty dataset: {filename}"
    )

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


def percentage(numerator, denominator):

    if denominator == 0:
        return "N/A"

    return round(
        numerator / denominator * 100,
        2,
    )


def integer(value):

    return int(float(value))


def normalize_outcome(value):

    value = str(value).strip().lower()

    if value in ("pass", "passed"):
        return "Passed"

    if value in ("fail", "failed"):
        return "Failed"

    raise ValueError(
        f"Unexpected outcome: {value}"
    )


def find_experiment_directory(experiment):

    prefix = (
        f"PV_{experiment[-2:]}_"
    )

    matches = [

        path

        for path in PV_ROOT.iterdir()

        if path.is_dir()

        and path.name.startswith(prefix)

    ]

    assert len(matches) == 1, (
        f"Cannot uniquely locate {experiment}"
    )

    return matches[0]


# ==========================================
# 4. Main data collections
# ==========================================

combined_observations = []

combined_comparisons = []

experiment_summary = []

oracle_summary = []

evidence_inventory = []

summary_rows = {}


# ==========================================
# 5. Read and validate experiments
# ==========================================

for experiment, config in EXPERIMENTS.items():

    folder = find_experiment_directory(
        experiment
    )

    prefix = experiment.lower()

    result_folder = folder / "results"

    print(f"\nValidating {experiment}...")

    summary_path = (
        result_folder /
        f"{prefix}_summary.csv"
    )

    observation_path = (
        result_folder /
        f"{prefix}_individual_observations.csv"
    )

    comparison_path = (
        result_folder /
        f"{prefix}_parameter_comparison.csv"
    )

    summaries = read_csv(summary_path)

    observations = read_csv(observation_path)

    comparisons = read_csv(comparison_path)

    # Record input provenance.

    for path in [

        summary_path,

        observation_path,

        comparison_path,

    ]:

        evidence_inventory.append({

            "Experiment": experiment,

            "Input_File": str(
                path.relative_to(PV_ROOT)
            ),

            "Size_Bytes": path.stat().st_size,

            "SHA256": hashlib.sha256(
                path.read_bytes()
            ).hexdigest(),

        })

    expected_cases = config["Expected_Cases"]

    assert len(summaries) == 2

    assert len(observations) == (
        expected_cases * 2
    )

    assert len(comparisons) == (
        expected_cases
    )

    revision_summary = {

        row["Revision"].lower(): row

        for row in summaries

    }

    assert set(revision_summary) == {
        "buggy", "fixed"
    }

    summary_rows[experiment] = (
        revision_summary
    )

    # Pair observations by case ID.

    pairs = defaultdict(dict)

    for row in observations:

        revision = row["Revision"].lower()

        assert revision in (
            "buggy", "fixed"
        )

        case_id = row["Case_ID"]

        assert case_id

        assert revision not in pairs[case_id]

        outcome = normalize_outcome(
            row["Outcome"]
        )

        pairs[case_id][revision] = outcome

        combined_observations.append({

            **row,

            "Experiment": experiment,

            "Framework": config["Framework"],

            "Historical_PR": config["PR"],

            "Research_Root_Cause": (
                config["Root_Cause"]
            ),

            "Research_Symptom": (
                config["Symptom"]
            ),

            "Research_Component": (
                config["Component"]
            ),

            "Global_Case_ID": (
                f"{experiment}:{case_id}"
            ),

            "Revision": revision,

            "Outcome": outcome,

        })

    assert len(pairs) == expected_cases

    assert all(

        set(pair) == {"buggy", "fixed"}

        for pair in pairs.values()

    )

    comparison_ids = set()

    for row in comparisons:

        case_id = row["Case_ID"]

        assert case_id not in comparison_ids

        comparison_ids.add(case_id)

        assert case_id in pairs

        # Validate matched outcomes.

        assert normalize_outcome(

            row["Buggy_Outcome"]

        ) == pairs[case_id]["buggy"]

        assert normalize_outcome(

            row["Fixed_Outcome"]

        ) == pairs[case_id]["fixed"]

        combined_comparisons.append({

            **row,

            "Experiment": experiment,

            "Framework": config["Framework"],

            "Historical_PR": config["PR"],

            "Global_Case_ID": (
                f"{experiment}:{case_id}"
            ),

        })

    assert comparison_ids == set(pairs)

    buggy_passed = sum(

        pair["buggy"] == "Passed"

        for pair in pairs.values()

    )

    buggy_failed = sum(

        pair["buggy"] == "Failed"

        for pair in pairs.values()

    )

    fixed_passed = sum(

        pair["fixed"] == "Passed"

        for pair in pairs.values()

    )

    fixed_failed = sum(

        pair["fixed"] == "Failed"

        for pair in pairs.values()

    )

    manifestations = sum(

        pair["buggy"] == "Failed"

        and pair["fixed"] == "Passed"

        for pair in pairs.values()

    )

    # Cross-check individual summaries.

    for revision, passed, failed in [

        ("buggy", buggy_passed, buggy_failed),

        ("fixed", fixed_passed, fixed_failed),

    ]:

        row = revision_summary[revision]

        assert integer(
            row["Total_Cases"]
        ) == expected_cases

        assert integer(
            row["Passed"]
        ) == passed

        assert integer(
            row["Failed"]
        ) == failed

        for field in [

            "Execution_Errors",

            "Harness_Errors",

            "Outcome_Inconsistencies",

        ]:

            if field in row and row[field]:

                assert integer(row[field]) == 0

    assert buggy_failed == (
        config["Expected_Buggy_Failures"]
    )

    assert fixed_failed == 0

    assert manifestations == buggy_failed

    experiment_summary.append({

        "Experiment": experiment,

        "Framework": config["Framework"],

        "Historical_PR": config["PR"],

        "Parameter": config["Parameter"],

        "Total_Cases": expected_cases,

        "Total_Observations": len(observations),

        "Buggy_Passed": buggy_passed,

        "Buggy_Failed": buggy_failed,

        "Buggy_Pass_Rate_pct": percentage(
            buggy_passed,
            expected_cases,
        ),

        "Fixed_Passed": fixed_passed,

        "Fixed_Failed": fixed_failed,

        "Fixed_Pass_Rate_pct": percentage(
            fixed_passed,
            expected_cases,
        ),

        "Defect_Manifesting_Configurations": (
            manifestations
        ),

        "Historical_Defects_Reproduced": int(
            manifestations > 0
        ),

        "Validated_Outcome_Inconsistencies": 0,

    })

    print(
        f"{experiment}: "
        f"{expected_cases} configurations; "
        f"buggy {buggy_passed} pass/"
        f"{buggy_failed} fail; "
        f"fixed {fixed_passed} pass/"
        f"{fixed_failed} fail"
    )


# ==========================================
# 6. Experiment-level totals
# ==========================================

TOTAL_FIELDS = [

    "Total_Cases",

    "Total_Observations",

    "Buggy_Passed",

    "Buggy_Failed",

    "Fixed_Passed",

    "Fixed_Failed",

    "Defect_Manifesting_Configurations",

    "Historical_Defects_Reproduced",

]


overall = {

    field: sum(

        row[field]

        for row in experiment_summary

    )

    for field in TOTAL_FIELDS

}

overall["Buggy_Pass_Rate_pct"] = percentage(

    overall["Buggy_Passed"],

    overall["Total_Cases"],

)

overall["Fixed_Pass_Rate_pct"] = percentage(

    overall["Fixed_Passed"],

    overall["Total_Cases"],

)

assert overall["Total_Cases"] == 65

assert overall["Total_Observations"] == 130

assert overall["Buggy_Failed"] == 38

assert overall["Fixed_Passed"] == 65

assert overall["Historical_Defects_Reproduced"] == 5


# ==========================================
# 7. Framework-level results
# ==========================================

framework_summary = []

frameworks = sorted({

    row["Framework"]

    for row in experiment_summary

})

for framework in frameworks:

    rows = [

        row

        for row in experiment_summary

        if row["Framework"] == framework

    ]

    totals = {

        field: sum(

            row[field]

            for row in rows

        )

        for field in TOTAL_FIELDS

    }

    framework_summary.append({

        "Framework": framework,

        "Experiments": len(rows),

        **totals,

        "Buggy_Pass_Rate_pct": percentage(

            totals["Buggy_Passed"],

            totals["Total_Cases"],

        ),

        "Fixed_Pass_Rate_pct": percentage(

            totals["Fixed_Passed"],

            totals["Total_Cases"],

        ),

    })


# ==========================================
# 8. Selected oracle comparisons
# ==========================================

# Restricted conditions are experiment-specific.
# They are NOT one common baseline methodology.

oracle_designs = [

    (
        "PV01",
        "Shard_Selection_Relation",
        "Relations_Violated",
        None,
    ),

    (
        "PV02",
        "Summary_Relation_Only",
        "Summary_Relations_Violated",
        None,
    ),

    (
        "PV03",
        "Numerical_Relation_Violation_Only",
        "Numerical_Relations_Violated",
        "Numerical_Relations_Unevaluable",
    ),

    (
        "PV04",
        "Output_Only",
        None,
        None,
    ),

    (
        "PV05",
        "Relation_Violation_Only",
        "Relations_Violated",
        "Relations_Unevaluable",
    ),

]

for experiment, oracle, field, missing_field in oracle_designs:

    row = summary_rows[experiment]["buggy"]

    total = next(

        result["Defect_Manifesting_Configurations"]

        for result in experiment_summary

        if result["Experiment"] == experiment

    )

    if experiment == "PV04":

        detected = (

            integer(row["Total_Cases"])

            - integer(
                row["Output_Oracles_Satisfied"]
            )

        )

    else:

        detected = integer(row[field])

    unevaluable = (

        integer(row[missing_field])

        if missing_field is not None

        else 0

    )

    evaluable_missed = (

        total - detected - unevaluable

    )

    assert evaluable_missed >= 0

    restricted_rate = percentage(
        detected,
        total,
    )

    oracle_summary.append({

        "Experiment": experiment,

        "Restricted_Oracle": oracle,

        "Defect_Manifestations": total,

        "Restricted_Detected": detected,

        "Restricted_Evaluable_Missed": (
            evaluable_missed
        ),

        "Restricted_Unevaluable": unevaluable,

        "Restricted_Detection_pct": (
            restricted_rate
        ),

        "Hybrid_Detected": total,

        "Hybrid_Detection_pct": 100.0,

        "Additional_Configurations_Detected": (
            total - detected
        ),

        "Detection_Improvement_pp": percentage(

            total - detected,

            total,

        ),

        "Restricted_Historical_Defect_Detected": (
            int(detected > 0)
        ),

        "Hybrid_Historical_Defect_Detected": 1,

    })


# ==========================================
# 9. Descriptive pooled oracle summary
# ==========================================

restricted_detected = sum(

    row["Restricted_Detected"]

    for row in oracle_summary

)

restricted_missed = sum(

    row["Restricted_Evaluable_Missed"]

    for row in oracle_summary

)

restricted_unevaluable = sum(

    row["Restricted_Unevaluable"]

    for row in oracle_summary

)

hybrid_detected = sum(

    row["Hybrid_Detected"]

    for row in oracle_summary

)

assert (

    restricted_detected

    + restricted_missed

    + restricted_unevaluable

) == overall["Buggy_Failed"]

oracle_totals = {

    "Defect_Manifestations": (
        overall["Buggy_Failed"]
    ),

    "Restricted_Detected": restricted_detected,

    "Restricted_Evaluable_Missed": (
        restricted_missed
    ),

    "Restricted_Unevaluable": (
        restricted_unevaluable
    ),

    "Restricted_Detection_pct": percentage(

        restricted_detected,

        overall["Buggy_Failed"],

    ),

    "Hybrid_Detected": hybrid_detected,

    "Hybrid_Detection_pct": percentage(

        hybrid_detected,

        overall["Buggy_Failed"],

    ),

    "Additional_Detected": (

        hybrid_detected

        - restricted_detected

    ),

    "Detection_Improvement_pp": percentage(

        hybrid_detected - restricted_detected,

        overall["Buggy_Failed"],

    ),

    "Comparison_Type": (
        "Retrospective heterogeneous oracle ablation"
    ),

}


# ==========================================
# 10. Research findings
# ==========================================

findings = [

    {

        "Experiment": "PV01",

        "Parameter": "Shard identifier value and type",

        "Observed_Finding": (
            "Integer zero exposes a boundary defect "
            "not observed for tested nonzero and "
            "string identifiers."
        ),

        "Methodology_Improvement": (
            "Boundary and data-type-aware testing"
        ),

        "Limitation": (
            "Local Qdrant and mocked selector; "
            "not production shard routing."
        ),

    },

    {

        "Experiment": "PV02",

        "Parameter": "Tool count and association",

        "Observed_Finding": (
            "Incorrect tool summaries can satisfy "
            "a transformation relation."
        ),

        "Methodology_Improvement": (
            "Independent output correctness checks"
        ),

        "Limitation": (
            "Deterministic replay client and "
            "selected tool-call configurations."
        ),

    },

    {

        "Experiment": "PV03",

        "Parameter": "Context buffer size",

        "Observed_Finding": (
            "Restored context loses its type and "
            "buffer property, making the numerical "
            "relation unevaluable."
        ),

        "Methodology_Improvement": (
            "Structural and relation precondition "
            "validation"
        ),

        "Limitation": (
            "Shared source and selected positive "
            "sizes; no conversation truncation test."
        ),

    },

    {

        "Experiment": "PV04",

        "Parameter": "History limit and size",

        "Observed_Finding": (
            "An empty history can be returned "
            "correctly despite an unnecessary "
            "listing invocation."
        ),

        "Methodology_Improvement": (
            "Dependency interaction verification"
        ),

        "Limitation": (
            "Mocked listing interactions rather "
            "than actual network requests."
        ),

    },

    {

        "Experiment": "PV05",

        "Parameter": "Schema and payload depth",

        "Observed_Finding": (
            "Recursive model construction exceptions "
            "prevent nested payload evaluation."
        ),

        "Methodology_Improvement": (
            "Exception-aware and nested structural "
            "validation"
        ),

        "Limitation": (
            "Cached recursive results; selected "
            "structural properties only. "
            "No buggy payload-depth threshold proven."
        ),

    },

]


# ==========================================
# 11. Export combined results
# ==========================================

write_csv(

    "combined_individual_observations.csv",

    combined_observations,

)

write_csv(

    "combined_parameter_comparison.csv",

    combined_comparisons,

)

write_csv(

    "experiment_sensitivity_summary.csv",

    experiment_summary,

)

write_csv(

    "framework_sensitivity_summary.csv",

    framework_summary,

)

write_csv(

    "overall_sensitivity_summary.csv",

    [overall],

)

write_csv(

    "combined_oracle_comparison.csv",

    oracle_summary,

)

write_csv(

    "pooled_oracle_summary.csv",

    [oracle_totals],

)

write_csv(

    "parameter_sensitivity_findings.csv",

    findings,

)

write_csv(

    "combined_evidence_inventory.csv",

    evidence_inventory,

)


# ==========================================
# 12. Metadata and limitations
# ==========================================

metadata = {

    "Analysis": (
        "Combined input parameter sensitivity"
    ),

    "Experiments": list(EXPERIMENTS),

    "Frameworks": frameworks,

    "Total_Frameworks": len(frameworks),

    "Total_Experiments": len(EXPERIMENTS),

    "Overall_Results": overall,

    "Oracle_Comparison": oracle_totals,

    "Experimental_Unit": (
        "Selected paired parameter configuration"
    ),

    "Historical_Defect_Count": 5,

    "Comparison_Design": (
        "Historical buggy versus fixed revisions"
    ),

    "Outcome_Consistency_Checks": (

        "Unique case identifiers",

        "Matched buggy and fixed observations",

        "Matched comparison file outcomes",

        "Agreement with individual summaries",

    ),

    "Limitations": [

        "Parameters were selected for known "
        "historical defects.",

        "The 130 observations are not independent "
        "defects or random samples.",

        "Cached and shared executions introduce "
        "dependencies between configurations.",

        "Restricted oracle conditions differ "
        "between experiments.",

        "The pooled oracle comparison is descriptive "
        "and retrospective, not a controlled "
        "methodology benchmark.",

        "Alternative metamorphic testing policies "
        "may flag unevaluable relations and "
        "exceptions as failures.",

        "Mocked dependency interactions do not "
        "establish production performance.",

        "PV05 symptom classification is provisional.",

        "No inferential statistical significance "
        "is claimed.",

        "The combined analysis validates derived "
        "CSV files and relies on previous individual "
        "analyses for raw XML consistency.",

    ],

}

(RESULTS / "combined_sensitivity_metadata.json").write_text(

    json.dumps(metadata, indent=2),

    encoding="utf-8",

)


# ==========================================
# 13. Terminal summary
# ==========================================

print("\n===== COMBINED SENSITIVITY SUMMARY =====")

print("Experiments:", len(EXPERIMENTS))

print("Frameworks:", len(frameworks))

for key, value in overall.items():

    print(f"{key}: {value}")


print("\n===== ORACLE COMPARISON =====")

for row in oracle_summary:

    print(

        f"{row['Experiment']}: "

        f"Restricted "
        f"{row['Restricted_Detected']}/"
        f"{row['Defect_Manifestations']}; "

        f"Hybrid "
        f"{row['Hybrid_Detected']}/"
        f"{row['Defect_Manifestations']}"

    )


print("\n===== DESCRIPTIVE POOLED COMPARISON =====")

for key, value in oracle_totals.items():

    print(f"{key}: {value}")

print("\nCombined sensitivity analysis completed.")


"""
PV02: AutoGen Parameter Sensitivity Analysis

Historical PR: 5509

Objectives:
- Extract structured test observations.
- Cross-check TXT and JUnit XML evidence.
- Compare relational and hybrid oracle detection.
- Evaluate tool-call count sensitivity.
- Generate consolidated research results.
"""

import csv
import json
import hashlib
import re
import xml.etree.ElementTree as ET

from pathlib import Path
from collections import Counter


BASE_DIR = Path(__file__).resolve().parent

EVIDENCE = BASE_DIR / "evidence"

RESULTS = BASE_DIR / "results"

RESULTS.mkdir(parents=True, exist_ok=True)


# ==========================================
# 1. Read experimental logs
# ==========================================

def read_text(path):

    data = path.read_bytes()

    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")

    return data.decode("utf-8-sig")


# ==========================================
# 2. CSV export
# ==========================================

def write_csv(filename, rows):

    if not rows:
        raise ValueError("Empty result dataset")

    fields = list(dict.fromkeys(
        key
        for row in rows
        for key in row
    ))

    with (RESULTS / filename).open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()

        for row in rows:

            serialized = {
                key: (
                    json.dumps(value)
                    if isinstance(value, (list, dict))
                    else value
                )
                for key, value in row.items()
            }

            writer.writerow(serialized)

    print(f"Generated: {filename}")


# ==========================================
# 3. Extract actual observations
# ==========================================

def extract_observations(revision):

    path = EVIDENCE / (
        f"pv02_{revision}_results.txt"
    )

    text = read_text(path)

    observations = {}

    decoder = json.JSONDecoder()

    for match in re.finditer(
        r"PV02_OBSERVATION\s+(?=\{)",
        text,
    ):

        row, _ = decoder.raw_decode(
            text[match.end():]
        )

        case_id = row["Case_ID"]

        if case_id in observations:

            raise RuntimeError(
                f"Duplicate observation: {case_id}"
            )

        observations[case_id] = {
            "Experiment": "PV02",
            "Framework": "AutoGen",
            "PR": 5509,
            "Revision": revision,
            **row,
        }

    assert len(observations) == 13, (
        f"{revision}: expected 13 observations, "
        f"found {len(observations)}"
    )

    expected_location = (
        f".venv_{revision}\\lib\\site-packages\\"
        "autogen_agentchat\\"
    )

    target_lines = [
        line
        for line in text.splitlines()
        if "TARGET_MODULE:" in line
    ]

    assert any(
        expected_location in line.lower()
        for line in target_lines
    ), f"Incorrect import location: {revision}"

    cache_match = re.search(
        r"PV02 UNIQUE CACHED SOURCES:\s*(\d+)",
        text,
    )

    assert cache_match is not None

    cached_sources = int(cache_match.group(1))

    assert cached_sources == 9

    return observations, cached_sources


# ==========================================
# 4. JUnit XML validation
# ==========================================

def extract_xml(revision):

    path = EVIDENCE / (
        f"pv02_{revision}_results.xml"
    )

    root = ET.parse(path).getroot()

    outcomes = {}

    for testcase in root.iter("testcase"):

        name = testcase.attrib["name"]

        match = re.search(
            r"\[([^\]]+)\]$",
            name,
        )

        assert match is not None

        case_id = match.group(1)

        assert case_id not in outcomes

        if testcase.find("error") is not None:

            outcome = "Error"

        elif testcase.find("failure") is not None:

            outcome = "Failed"

        elif testcase.find("skipped") is not None:

            outcome = "Skipped"

        else:

            outcome = "Passed"

        outcomes[case_id] = outcome

    return outcomes


def validate(revision):

    observations, cached_sources = (
        extract_observations(revision)
    )

    outcomes = extract_xml(revision)

    assert set(observations) == set(outcomes)

    for case_id, row in observations.items():

        assert row["Outcome"] in (
            "Passed",
            "Failed",
        ), f"Invalid execution: {case_id}"

        assert (
            row["Outcome"] == outcomes[case_id]
        ), f"Outcome mismatch: {case_id}"

        assert row["Source_Execution_Valid"] is True

        assert row["Followup_Execution_Valid"] is True

        assert row["Execution_Relation_Satisfied"] is True

        row["Pytest_Outcome"] = outcomes[case_id]

        row["Outcome_Consistent"] = True

    actual_sources = sum(
        not row["Source_Reused"]
        for row in observations.values()
    )

    assert actual_sources == cached_sources

    return observations, cached_sources


buggy, buggy_sources = validate("buggy")

fixed, fixed_sources = validate("fixed")

assert set(buggy) == set(fixed)


# ==========================================
# 5. Parameter-level comparison
# ==========================================

details = []

comparison = []

for case_id in buggy:

    before = buggy[case_id]

    after = fixed[case_id]

    for field in [
        "Tool_Call_Count",
        "Argument_Pattern",
        "ID_Mode",
        "Transformation",
        "Source_Order",
        "Followup_Order",
        "Source_IDs",
        "Followup_IDs",
        "Permutation",
    ]:

        assert before[field] == after[field]

    details.extend([before, after])

    manifestation = (
        before["Outcome"] == "Failed"
        and after["Outcome"] == "Passed"
        and (
            not before["Source_Summary_Correct"]
            or not before["Followup_Summary_Correct"]
        )
        and after["Source_Summary_Correct"]
        and after["Followup_Summary_Correct"]
    )

    comparison.append({

        "Experiment": "PV02",

        "Case_ID": case_id,

        "Tool_Call_Count": (
            before["Tool_Call_Count"]
        ),

        "Argument_Pattern": (
            before["Argument_Pattern"]
        ),

        "ID_Mode": before["ID_Mode"],

        "Transformation": (
            before["Transformation"]
        ),

        "Buggy_Outcome": before["Outcome"],

        "Fixed_Outcome": after["Outcome"],

        "Buggy_Summary_Relation": (
            before["Summary_Relation_Satisfied"]
        ),

        "Fixed_Summary_Relation": (
            after["Summary_Relation_Satisfied"]
        ),

        "Buggy_Source_Mismatches": (
            before["Source_Summary_Mismatches"]
        ),

        "Fixed_Source_Mismatches": (
            after["Source_Summary_Mismatches"]
        ),

        "Buggy_Followup_Mismatches": (
            before["Followup_Summary_Mismatches"]
        ),

        "Fixed_Followup_Mismatches": (
            after["Followup_Summary_Mismatches"]
        ),

        "Buggy_Mismatch_pct": (
            before["Followup_Mismatch_pct"]
        ),

        "Fixed_Mismatch_pct": (
            after["Followup_Mismatch_pct"]
        ),

        "Buggy_Classification": (
            before["Classification"]
        ),

        "Fixed_Classification": (
            after["Classification"]
        ),

        "Defect_Manifestation": manifestation,

    })


# ==========================================
# 6. Revision summary
# ==========================================

summary = []

for revision, observations, cached in [

    ("buggy", buggy, buggy_sources),

    ("fixed", fixed, fixed_sources),

]:

    rows = list(observations.values())

    passed = sum(
        row["Outcome"] == "Passed"
        for row in rows
    )

    failed = sum(
        row["Outcome"] == "Failed"
        for row in rows
    )

    relation_satisfied = sum(
        row["Summary_Relation_Satisfied"]
        for row in rows
    )

    classes = Counter(
        row["Classification"]
        for row in rows
    )

    source_tool_calls = sum(
        row["Tool_Call_Count"]
        for row in rows
        if not row["Source_Reused"]
    )

    followup_tool_calls = sum(
        row["Tool_Call_Count"]
        for row in rows
    )

    summary.append({

        "Experiment": "PV02",

        "Framework": "AutoGen",

        "Revision": revision,

        "Total_Cases": len(rows),

        "Passed": passed,

        "Failed": failed,

        "Pass_Rate_pct": round(
            passed / len(rows) * 100,
            2,
        ),

        "Summary_Relations_Satisfied": (
            relation_satisfied
        ),

        "Summary_Relations_Violated": (
            len(rows) - relation_satisfied
        ),

        "Execution_Relations_Satisfied": sum(
            row["Execution_Relation_Satisfied"]
            for row in rows
        ),

        "Masked_Defect_Configurations": (
            classes["Defect_Masked_By_Relation"]
        ),

        "Execution_Errors": 0,

        "Cached_Sources": cached,

        "Source_Reuses": len(rows) - cached,

        "Design_Derived_Agent_Executions": (
            cached + len(rows)
        ),

        "Design_Derived_Tool_Requests": (
            source_tool_calls + followup_tool_calls
        ),

        "Outcome_Inconsistencies": 0,

    })


# ==========================================
# 7. Tool-call count sensitivity
# ==========================================

count_cases = [

    "P01_one_call",

    "P02_two_calls",

    "P03_three_calls",

    "P04_five_calls",

    "P05_ten_calls",

]

count_sensitivity = []

for row in comparison:

    if row["Case_ID"] not in count_cases:
        continue

    n = row["Tool_Call_Count"]

    expected = round(
        (n - 1) / n * 100,
        2,
    )

    count_sensitivity.append({

        "Case_ID": row["Case_ID"],

        "Tool_Call_Count": n,

        "ID_Mode": row["ID_Mode"],

        "Expected_Buggy_Mismatch_pct": expected,

        "Observed_Buggy_Mismatch_pct": (
            row["Buggy_Mismatch_pct"]
        ),

        "Observed_Fixed_Mismatch_pct": (
            row["Fixed_Mismatch_pct"]
        ),

        "Hypothesis_Satisfied": (
            abs(
                expected
                - row["Buggy_Mismatch_pct"]
            ) < 0.01
        ),

    })


# ==========================================
# 8. Compare oracle detection conditions
# ==========================================

manifestations = [

    row

    for row in comparison

    if row["Defect_Manifestation"]

]

total_manifestations = len(manifestations)

assert total_manifestations > 0

relation_detected = sum(

    not row["Buggy_Summary_Relation"]

    for row in manifestations
)

hybrid_detected = sum(

    row["Buggy_Outcome"] == "Failed"

    for row in manifestations
)

oracle_comparison = []

for oracle, detected in [

    ("Summary_Relation_Only", relation_detected),

    ("Hybrid_Oracle", hybrid_detected),

]:

    oracle_comparison.append({

        "Experiment": "PV02",

        "Oracle": oracle,

        "Observed_Defect_Manifestations": (
            total_manifestations
        ),

        "Detected_Manifestations": detected,

        "Missed_Manifestations": (
            total_manifestations - detected
        ),

        "Configuration_Detection_pct": round(

            detected
            / total_manifestations
            * 100,

            2,
        ),

        "Historical_Defects_Detected": int(
            detected > 0
        ),

    })


# ==========================================
# 9. Export research results
# ==========================================

write_csv(
    "pv02_individual_observations.csv",
    details,
)

write_csv(
    "pv02_parameter_comparison.csv",
    comparison,
)

write_csv(
    "pv02_summary.csv",
    summary,
)

write_csv(
    "pv02_tool_count_sensitivity.csv",
    count_sensitivity,
)

write_csv(
    "pv02_oracle_comparison.csv",
    oracle_comparison,
)


# ==========================================
# 10. Metadata
# ==========================================

test_file = EVIDENCE / (
    "test_pv02_tool_variation.py"
)

metadata = {

    "Experiment": "PV02",

    "Framework": "AutoGen",

    "PR": 5509,

    "Root_Cause": "R5",

    "Symptom": "S2",

    "Component": "AC",

    "Parameter_Cases": len(comparison),

    "Total_Observations": len(details),

    "Historical_Defects": 1,

    "Defect_Manifestation_Cases": [
        row["Case_ID"]
        for row in manifestations
    ],

    "Masked_Defect_Cases": [
        row["Case_ID"]
        for row in comparison
        if row["Buggy_Classification"]
        == "Defect_Masked_By_Relation"
    ],

    "Test_SHA256": hashlib.sha256(
        test_file.read_bytes()
    ).hexdigest(),

    "Outcome_Inconsistencies": 0,

    "Execution_Errors": 0,

    "External_LLM": False,

    "Excluded_Attempt": (
        "Initial run with unsupported "
        "ReplayChatCompletionClient.close()"
    ),

    "Limitations": [

        "One known historical defect.",

        "Targeted input configurations.",

        "Deterministic replay model client.",

        "Oracle comparison is retrospective.",

        "Manifestations are not independent bugs.",

        "Execution budget is derived from "
        "completed configurations, not "
        "independent invocation instrumentation.",

    ],

}

(RESULTS / "pv02_metadata.json").write_text(

    json.dumps(metadata, indent=2),

    encoding="utf-8",
)


# ==========================================
# 11. Terminal summary
# ==========================================

print("\n===== PV02 SUMMARY =====")

for row in summary:

    print(
        f"{row['Revision']}: "
        f"{row['Passed']} passed, "
        f"{row['Failed']} failed"
    )

    print(
        "Summary relations satisfied:",
        row["Summary_Relations_Satisfied"],
    )

    print(
        "Agent execution budget:",
        row["Design_Derived_Agent_Executions"],
    )

    print(
        "Tool request budget:",
        row["Design_Derived_Tool_Requests"],
    )

print("\n===== ORACLE COMPARISON =====")

for row in oracle_comparison:

    print(
        f"{row['Oracle']}: "
        f"{row['Detected_Manifestations']}/"
        f"{total_manifestations} "
        f"({row['Configuration_Detection_pct']}%)"
    )

print(
    "\nMasked defect cases:",
    metadata["Masked_Defect_Cases"],
)

print("Total observations:", len(details))

print("Outcome inconsistencies: 0")

print("PV02 analysis completed.")

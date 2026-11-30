
"""
PV03: AutoGen Context Buffer Sensitivity Analysis

Historical PR: 6337

Objectives:
- Extract structured observations.
- Validate TXT and JUnit XML consistency.
- Evaluate context and buffer preservation.
- Distinguish numerical relation violations
  from unevaluable relations.
- Generate consolidated research results.
"""

import csv
import json
import hashlib
import re
import xml.etree.ElementTree as ET

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent

EVIDENCE = BASE_DIR / "evidence"

RESULTS = BASE_DIR / "results"

RESULTS.mkdir(parents=True, exist_ok=True)


# ==========================================
# 1. Read and write utilities
# ==========================================

def read_text(path):

    data = path.read_bytes()

    if data.startswith((b"\xff\xfe", b"\xfe\xff")):

        return data.decode("utf-16")

    return data.decode("utf-8-sig")


def write_csv(filename, rows):

    assert rows, "Empty result dataset"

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

            writer.writerow({

                key: (
                    json.dumps(value)
                    if isinstance(value, (list, dict))
                    else value
                )

                for key, value in row.items()

            })

    print(f"Generated: {filename}")


# ==========================================
# 2. Extract structured observations
# ==========================================

def extract_observations(revision):

    text = read_text(

        EVIDENCE /
        f"pv03_{revision}_results.txt"

    )

    decoder = json.JSONDecoder()

    observations = {}

    for match in re.finditer(

        r"PV03_OBSERVATION\s+(?=\{)",

        text,

    ):

        row, _ = decoder.raw_decode(
            text[match.end():]
        )

        case_id = row["Case_ID"]

        assert case_id not in observations, (
            f"Duplicate observation: {case_id}"
        )

        observations[case_id] = {

            "Experiment": "PV03",

            "Framework": "AutoGen",

            "PR": 6337,

            "Revision": revision,

            **row,

        }

    assert len(observations) == 9, (
        f"{revision}: expected 9 observations"
    )

    expected_location = (
        f".venv_{revision}\\lib\\site-packages\\"
        "autogen_agentchat\\"
    )

    assert any(

        expected_location in line.lower()

        for line in text.splitlines()

        if "TARGET_MODULE:" in line

    ), f"Incorrect module location: {revision}"

    source_matches = list(re.finditer(

        r"PV03_SOURCE\s+(?=\{)",

        text,

    ))

    assert len(source_matches) == 1, (
        "Expected exactly one shared source"
    )

    source, _ = decoder.raw_decode(

        text[source_matches[0].end():]

    )

    assert source["Requested_Buffer_Size"] == 2

    assert source["Construction_Valid"] is True

    assert source["Serialization_Valid"] is True

    return observations, source


# ==========================================
# 3. Extract JUnit XML outcomes
# ==========================================

def extract_xml(revision):

    root = ET.parse(

        EVIDENCE /
        f"pv03_{revision}_results.xml"

    ).getroot()

    outcomes = {}

    for testcase in root.iter("testcase"):

        name = testcase.attrib["name"]

        match = re.search(
            r"\[([^\]]+)\]$",
            name,
        )

        if match:

            case_id = match.group(1)

        elif name == "test_pv03_default_context_control":

            case_id = "C01_default_context"

        else:

            raise RuntimeError(
                f"Unexpected test: {name}"
            )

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


# ==========================================
# 4. Validate evidence consistency
# ==========================================

def validate(revision):

    observations, source = (
        extract_observations(revision)
    )

    outcomes = extract_xml(revision)

    assert set(observations) == set(outcomes)

    for case_id, row in observations.items():

        assert row["Outcome"] in (
            "Passed",
            "Failed",
        )

        assert row["Outcome"] == outcomes[case_id]

        row["Pytest_Outcome"] = outcomes[case_id]

        row["Outcome_Consistent"] = True

        if row["Case_Type"] == "Buffered":

            assert row["Source_Input_Valid"] is True

            assert row["Followup_Input_Valid"] is True

            assert row["Source_Details"] == source

            assert row["Expected_Delta"] == (
                row["Buffer_Size"] - 2
            )

            if row["Numerical_Relation_Evaluable"]:

                assert type(
                    row["Source_Restored_Buffer"]
                ) is int

                assert type(
                    row["Followup_Restored_Buffer"]
                ) is int

                assert row["Observed_Delta"] == (

                    row["Followup_Restored_Buffer"]

                    - row["Source_Restored_Buffer"]

                )

                assert row[
                    "Numerical_Relation_Satisfied"
                ] == (

                    row["Observed_Delta"]
                    == row["Expected_Delta"]

                )

                row["Numerical_Relation_Status"] = (

                    "Satisfied"

                    if row[
                        "Numerical_Relation_Satisfied"
                    ]

                    else "Violated"

                )

            else:

                assert row["Observed_Delta"] is None

                assert row[
                    "Numerical_Relation_Satisfied"
                ] is None

                row["Numerical_Relation_Status"] = (
                    "Not_Evaluable"
                )

        else:

            assert row["Case_Type"] == (
                "Explicit_Control"
            )

            assert row["Control_Details"][
                "Construction_Valid"
            ] is True

            row["Numerical_Relation_Status"] = (
                "Not_Applicable"
            )

    buffered = [

        row

        for row in observations.values()

        if row["Case_Type"] == "Buffered"

    ]

    assert len(buffered) == 8

    assert sorted(

        row["Buffer_Size"]
        for row in buffered

    ) == [1, 2, 3, 5, 8, 10, 20, 50]

    return observations, source


buggy, buggy_source = validate("buggy")

fixed, fixed_source = validate("fixed")

assert set(buggy) == set(fixed)


# ==========================================
# 5. Parameter comparison
# ==========================================

details = []

comparison = []

for case_id in buggy:

    before = buggy[case_id]

    after = fixed[case_id]

    for field in [

        "Case_Type",

        "Buffer_Size",

        "Source_Buffer_Size",

        "Expected_Delta",

    ]:

        assert before.get(field) == after.get(field)

    details.extend([before, after])

    manifestation = (

        before["Case_Type"] == "Buffered"

        and before["Outcome"] == "Failed"

        and after["Outcome"] == "Passed"

        and not before["Followup_Restoration_Valid"]

        and after["Followup_Restoration_Valid"]

    )

    comparison.append({

        "Experiment": "PV03",

        "Case_ID": case_id,

        "Case_Type": before["Case_Type"],

        "Requested_Buffer_Size": (
            before["Buffer_Size"]
        ),

        "Expected_Delta": (
            before.get("Expected_Delta")
        ),

        "Buggy_Observed_Delta": (
            before.get("Observed_Delta")
        ),

        "Fixed_Observed_Delta": (
            after.get("Observed_Delta")
        ),

        "Buggy_Restored_Type": (
            before["Followup_Restored_Type"]
        ),

        "Fixed_Restored_Type": (
            after["Followup_Restored_Type"]
        ),

        "Buggy_Restored_Buffer": (
            before.get("Followup_Restored_Buffer")
        ),

        "Fixed_Restored_Buffer": (
            after.get("Followup_Restored_Buffer")
        ),

        "Buggy_Type_Preserved": (
            before["Followup_Type_Preserved"]
        ),

        "Fixed_Type_Preserved": (
            after["Followup_Type_Preserved"]
        ),

        "Buggy_Buffer_Preserved": (
            before.get("Followup_Buffer_Preserved")
        ),

        "Fixed_Buffer_Preserved": (
            after.get("Followup_Buffer_Preserved")
        ),

        "Buggy_Config_Preserved": (
            before["Followup_Config_Preserved"]
        ),

        "Fixed_Config_Preserved": (
            after["Followup_Config_Preserved"]
        ),

        "Buggy_Provider_Relation": (
            before.get("Provider_Relation_Satisfied")
        ),

        "Fixed_Provider_Relation": (
            after.get("Provider_Relation_Satisfied")
        ),

        "Buggy_Numerical_Relation": (
            before["Numerical_Relation_Status"]
        ),

        "Fixed_Numerical_Relation": (
            after["Numerical_Relation_Status"]
        ),

        "Buggy_Classification": (
            before["Classification"]
        ),

        "Fixed_Classification": (
            after["Classification"]
        ),

        "Buggy_Outcome": before["Outcome"],

        "Fixed_Outcome": after["Outcome"],

        "Defect_Manifestation": manifestation,

    })


# ==========================================
# 6. Revision-level summary
# ==========================================

summary = []

for revision, observations in [

    ("buggy", buggy),

    ("fixed", fixed),

]:

    rows = list(observations.values())

    buffered = [

        row

        for row in rows

        if row["Case_Type"] == "Buffered"

    ]

    controls = [

        row

        for row in rows

        if row["Case_Type"] == "Explicit_Control"

    ]

    passed = sum(
        row["Outcome"] == "Passed"
        for row in rows
    )

    summary.append({

        "Experiment": "PV03",

        "Framework": "AutoGen",

        "Revision": revision,

        "Total_Cases": len(rows),

        "Passed": passed,

        "Failed": len(rows) - passed,

        "Pass_Rate_pct": round(
            passed / len(rows) * 100,
            2,
        ),

        "Buffered_Cases": len(buffered),

        "Context_Types_Preserved": sum(

            row["Followup_Type_Preserved"]

            for row in buffered

        ),

        "Buffer_Sizes_Preserved": sum(

            row["Followup_Buffer_Preserved"]

            for row in buffered

        ),

        "Configurations_Preserved": sum(

            row["Followup_Config_Preserved"]

            for row in buffered

        ),

        "Provider_Relations_Satisfied": sum(

            row["Provider_Relation_Satisfied"]

            for row in buffered

        ),

        "Numerical_Relations_Evaluable": sum(

            row["Numerical_Relation_Evaluable"]

            for row in buffered

        ),

        "Numerical_Relations_Satisfied": sum(

            row["Numerical_Relation_Status"]
            == "Satisfied"

            for row in buffered

        ),

        "Numerical_Relations_Violated": sum(

            row["Numerical_Relation_Status"]
            == "Violated"

            for row in buffered

        ),

        "Numerical_Relations_Unevaluable": sum(

            row["Numerical_Relation_Status"]
            == "Not_Evaluable"

            for row in buffered

        ),

        "Explicit_Controls": len(controls),

        "Controls_Passed": sum(

            row["Outcome"] == "Passed"

            for row in controls

        ),

        "Design_Derived_Round_Trips": (
            1 + len(rows)
        ),

        "Execution_Errors": 0,

        "Outcome_Inconsistencies": 0,

    })


# ==========================================
# 7. Oracle condition comparison
# ==========================================

manifestations = [

    row

    for row in comparison

    if row["Defect_Manifestation"]

]

total = len(manifestations)

assert total > 0

provider_detected = sum(

    row["Buggy_Provider_Relation"] is False

    for row in manifestations

)

numerical_detected = sum(

    row["Buggy_Numerical_Relation"]
    == "Violated"

    for row in manifestations

)

numerical_unevaluable = sum(

    row["Buggy_Numerical_Relation"]
    == "Not_Evaluable"

    for row in manifestations

)

hybrid_detected = sum(

    row["Buggy_Outcome"] == "Failed"

    for row in manifestations

)

oracle_comparison = []

for name, detected, unevaluable in [

    (
        "Provider_Equality_Only",
        provider_detected,
        0,
    ),

    (
        "Numerical_Relation_Only",
        numerical_detected,
        numerical_unevaluable,
    ),

    (
        "Hybrid_Oracle",
        hybrid_detected,
        0,
    ),

]:

    evaluable = total - unevaluable

    oracle_comparison.append({

        "Experiment": "PV03",

        "Oracle": name,

        "Observed_Defect_Manifestations": total,

        "Evaluable_Configurations": evaluable,

        "Detected_Manifestations": detected,

        "Evaluable_But_Missed": (
            evaluable - detected
        ),

        "Unevaluable_Configurations": (
            unevaluable
        ),

        "Detection_Among_Evaluable_pct": (

            round(
                detected / evaluable * 100,
                2,
            )

            if evaluable

            else "N/A"

        ),

        "Detection_Across_All_Manifestations_pct": (

            round(
                detected / total * 100,
                2,
            )

        ),

        "Historical_Defects_Detected": int(
            detected > 0
        ),

    })


# ==========================================
# 8. Buffer size sensitivity
# ==========================================

buffer_sensitivity = []

for row in comparison:

    if row["Case_Type"] != "Buffered":
        continue

    buffer_sensitivity.append({

        "Case_ID": row["Case_ID"],

        "Requested_Buffer_Size": (
            row["Requested_Buffer_Size"]
        ),

        "Buggy_Restored_Buffer": (
            row["Buggy_Restored_Buffer"]
        ),

        "Fixed_Restored_Buffer": (
            row["Fixed_Restored_Buffer"]
        ),

        "Buggy_Buffer_Preservation_pct": (

            100 if row["Buggy_Buffer_Preserved"]
            else 0

        ),

        "Fixed_Buffer_Preservation_pct": (

            100 if row["Fixed_Buffer_Preserved"]
            else 0

        ),

        "Expected_Delta": row["Expected_Delta"],

        "Buggy_Observed_Delta": (
            row["Buggy_Observed_Delta"]
        ),

        "Fixed_Observed_Delta": (
            row["Fixed_Observed_Delta"]
        ),

        "Buggy_Numerical_Relation": (
            row["Buggy_Numerical_Relation"]
        ),

        "Fixed_Numerical_Relation": (
            row["Fixed_Numerical_Relation"]
        ),

    })


# ==========================================
# 9. Export consolidated results
# ==========================================

write_csv(

    "pv03_individual_observations.csv",

    details,

)

write_csv(

    "pv03_parameter_comparison.csv",

    comparison,

)

write_csv(

    "pv03_summary.csv",

    summary,

)

write_csv(

    "pv03_buffer_sensitivity.csv",

    buffer_sensitivity,

)

write_csv(

    "pv03_oracle_comparison.csv",

    oracle_comparison,

)


# ==========================================
# 10. Metadata
# ==========================================

test_file = EVIDENCE / (
    "test_pv03_context_variation.py"
)

metadata = {

    "Experiment": "PV03",

    "Framework": "AutoGen",

    "PR": 6337,

    "Root_Cause": "R3",

    "Symptom": "S2",

    "Component": "AC",

    "Source_Buffer_Size": 2,

    "Tested_Buffer_Sizes": [
        1, 2, 3, 5, 8, 10, 20, 50
    ],

    "Parameter_Cases": len(comparison),

    "Total_Observations": len(details),

    "Historical_Defects": 1,

    "Defect_Manifestation_Cases": [

        row["Case_ID"]

        for row in manifestations

    ],

    "Buggy_Source": buggy_source,

    "Fixed_Source": fixed_source,

    "Test_SHA256": hashlib.sha256(
        test_file.read_bytes()
    ).hexdigest(),

    "Execution_Errors": 0,

    "Outcome_Inconsistencies": 0,

    "External_LLM": False,

    "Limitations": [

        "One known historical defect.",

        "Selected positive buffer sizes only.",

        "Shared source creates dependent cases.",

        "Tests configuration restoration, "
        "not conversation truncation.",

        "Provider equality can pass on "
        "incorrect restored contexts.",

        "Numerical relation is unevaluable "
        "when required properties are absent.",

        "Oracle comparison is retrospective.",

        "An unevaluable relation may be "
        "flagged by other testing policies.",

    ],

}

(RESULTS / "pv03_metadata.json").write_text(

    json.dumps(metadata, indent=2),

    encoding="utf-8",

)


# ==========================================
# 11. Terminal summary
# ==========================================

print("\n===== PV03 SUMMARY =====")

for row in summary:

    print(
        f"{row['Revision']}: "
        f"{row['Passed']} passed, "
        f"{row['Failed']} failed"
    )

    print(
        "Context types preserved:",
        row["Context_Types_Preserved"],
        "/",
        row["Buffered_Cases"],
    )

    print(
        "Numerical relations satisfied:",
        row["Numerical_Relations_Satisfied"],
    )

    print(
        "Numerical relations violated:",
        row["Numerical_Relations_Violated"],
    )

    print(
        "Numerical relations unevaluable:",
        row["Numerical_Relations_Unevaluable"],
    )

    print(
        "Agent round-trip budget:",
        row["Design_Derived_Round_Trips"],
    )

print("\n===== ORACLE COMPARISON =====")

for row in oracle_comparison:

    print(

        f"{row['Oracle']}: "

        f"{row['Detected_Manifestations']}/"

        f"{total} detected; "

        f"{row['Unevaluable_Configurations']} "

        "unevaluable"

    )

print("\nTotal observations:", len(details))

print("Execution errors: 0")

print("Outcome inconsistencies: 0")

print("PV03 analysis completed.")

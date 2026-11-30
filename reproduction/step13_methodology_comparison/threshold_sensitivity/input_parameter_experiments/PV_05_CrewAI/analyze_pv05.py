
"""
PV05: CrewAI Recursive Schema Sensitivity Analysis

Historical PR: 5500

Objectives:
- Validate structured observations against JUnit XML.
- Distinguish structural violations from target exceptions.
- Evaluate schema and payload depth sensitivity.
- Account for cached recursive operations.
- Generate consolidated research results.
"""

import csv
import json
import hashlib
import re
import ast
import xml.etree.ElementTree as ET

from pathlib import Path
from collections import Counter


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

    assert rows, "Empty dataset"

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
                    if isinstance(value, (dict, list))
                    else value
                )

                for key, value in row.items()

            })

    print(f"Generated: {filename}")


# ==========================================
# 2. Expected experimental configurations
# ==========================================

EXPECTED_CASES = {

    **{
        f"R1_depth_{depth}": (
            "R1_Resolve_Refs",
            depth,
            None,
        )
        for depth in [2, 3, 5, 10]
    },

    **{
        f"R2_depth_{depth}": (
            "R2_Model_Validation",
            max(depth, 2),
            depth,
        )
        for depth in [1, 2, 3, 5, 10]
    },

    **{
        f"R3_depth_{depth}": (
            "R3_Strict_Sanitization",
            depth,
            None,
        )
        for depth in [2, 3, 5, 10]
    },

    "C01_nonrecursive_control": (
        "Explicit_Control",
        None,
        None,
    ),

}


# ==========================================
# 3. Extract structured observations
# ==========================================

def extract_observations(revision):

    text = read_text(
        EVIDENCE /
        f"pv05_{revision}_results.txt"
    )

    decoder = json.JSONDecoder()

    observations = {}

    for match in re.finditer(
        r"PV05_OBSERVATION\s+(?=\{)",
        text,
    ):

        row, _ = decoder.raw_decode(
            text[match.end():]
        )

        case_id = row["Case_ID"]

        assert case_id not in observations

        observations[case_id] = {

            "Experiment": "PV05",

            "Framework": "CrewAI",

            "PR": 5500,

            "Revision": revision,

            **row,

        }

    assert set(observations) == set(
        EXPECTED_CASES
    )

    # Verify historical module location.

    expected_location = (
        f"crewai_{revision}\\lib\\crewai\\src\\"
        "crewai\\utilities\\"
        "pydantic_schema_utils.py"
    )

    assert any(

        expected_location in line.lower()

        for line in text.splitlines()

        if "TARGET_MODULE:" in line

    ), f"Incorrect module location: {revision}"

    # Verify randomized execution seed.

    assert re.search(

        r"Using --randomly-seed=42\b",

        text,

    ), f"Incorrect random seed: {revision}"

    # Verify recursive operation cache.

    cache_match = re.search(

        r"PV05 CACHED RECURSIVE OPERATIONS:\s*"
        r"(\[[^\]]+\])",

        text,

    )

    assert cache_match is not None

    cached_operations = ast.literal_eval(
        cache_match.group(1)
    )

    assert set(cached_operations) == {

        "R1_Resolve_Refs",

        "R2_Create_Model",

        "R3_Strict_Sanitization",

    }

    return observations, cached_operations


# ==========================================
# 4. Extract XML results
# ==========================================

def extract_xml(revision):

    root = ET.parse(
        EVIDENCE /
        f"pv05_{revision}_results.xml"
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

        elif name == "test_pv05_nonrecursive_control":

            case_id = "C01_nonrecursive_control"

        else:

            raise RuntimeError(
                f"Unexpected testcase: {name}"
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
# 5. Validate signatures
# ==========================================

SIGNATURE_FIELDS = [

    "Root_Type",

    "Name_Type",

    "Children_Type",

    "Child_Type",

]


def valid_signature(signature):

    if not isinstance(signature, dict):
        return False

    return (

        signature.get("Root_Type") == "object"

        and signature.get("Name_Type") == "string"

        and signature.get("Children_Type") == "array"

        and signature.get("Child_Type") == "object"

    )


def valid_payload(details, expected, depth):

    if not isinstance(details, dict):
        return False

    names = [

        f"node-{level}"

        for level in range(1, depth + 1)

    ]

    structure = details["Structure"]

    return all([

        structure["Valid_Structure"],

        structure["Observed_Depth"] == depth,

        structure["Node_Names"] == names,

        details["Typed_Nodes_Valid"],

        details["Typed_Node_Names"] == names,

        details["Payload"] == expected,

    ])


# ==========================================
# 6. Validate experimental evidence
# ==========================================

def validate(revision):

    observations, cache = (
        extract_observations(revision)
    )

    xml_outcomes = extract_xml(revision)

    assert set(observations) == set(xml_outcomes)

    fresh_operations = Counter()

    for case_id, row in observations.items():

        assert row["Outcome"] in [
            "Passed",
            "Failed",
        ]

        assert (
            row["Outcome"]
            == xml_outcomes[case_id]
        )

        row["Pytest_Outcome"] = (
            xml_outcomes[case_id]
        )

        row["Outcome_Consistent"] = True

        actual_configuration = (

            row["Group"],

            row["Schema_Depth"],

            row["Payload_Depth"],

        )

        assert (
            actual_configuration
            == EXPECTED_CASES[case_id]
        )

        if row["Group"] == "Explicit_Control":

            row["Relation_Status"] = (
                "Not_Applicable"
            )

            assert row["Outcome"] == (

                "Passed"

                if row["Followup_Valid"]

                else "Failed"

            )

            continue

        assert row["Source_Completed"] is True

        assert row["Source_Valid"] is True

        assert row["Source_Exception_Type"] is None

        if not row["Followup_Reused"]:

            fresh_operations[row["Group"]] += 1

        expected_evaluable = (

            row["Source_Valid"]

            and row["Followup_Completed"]

        )

        assert (
            row["Relation_Evaluable"]
            == expected_evaluable
        )

        if row["Group"] == "R2_Model_Validation":

            depth = row["Payload_Depth"]

            assert row["Source_Model_Completed"]

            assert row["Source_Valid"] == (

                valid_payload(

                    row["Source_Details"],

                    row["Expected_Payload"],

                    depth,

                )

            )

            assert row["Followup_Valid"] == (

                valid_payload(

                    row["Followup_Details"],

                    row["Expected_Payload"],

                    depth,

                )

            )

            if expected_evaluable:

                expected_relation = (

                    row["Source_Details"]["Payload"]

                    == row["Followup_Details"]["Payload"]

                )

        else:

            assert row["Source_Valid"] == (

                valid_signature(
                    row["Source_Signature"]
                )

            )

            assert row["Followup_Valid"] == (

                valid_signature(
                    row["Followup_Signature"]
                )

            )

            if expected_evaluable:

                expected_relation = all(

                    row["Source_Signature"][field]

                    == row["Followup_Signature"][field]

                    for field in SIGNATURE_FIELDS

                )

        if expected_evaluable:

            assert (
                row["Relation_Satisfied"]
                == expected_relation
            )

            row["Relation_Status"] = (

                "Satisfied"

                if expected_relation

                else "Violated"

            )

        else:

            assert row["Relation_Satisfied"] is None

            row["Relation_Status"] = (
                "Not_Evaluable"
            )

        hybrid_pass = all([

            row["Source_Valid"],

            row["Followup_Completed"],

            row["Followup_Valid"],

            row["Relation_Satisfied"] is True,

        ])

        assert row["Outcome"] == (

            "Passed"

            if hybrid_pass

            else "Failed"

        )

    assert fresh_operations == {

        "R1_Resolve_Refs": 1,

        "R2_Model_Validation": 1,

        "R3_Strict_Sanitization": 1,

    }

    reused = sum(

        row.get("Followup_Reused") is True

        for row in observations.values()

    )

    assert reused == 10

    return observations, cache


buggy, buggy_cache = validate("buggy")

fixed, fixed_cache = validate("fixed")

assert set(buggy) == set(fixed)

assert list(buggy) == list(fixed), (
    "Execution order differs between revisions"
)


# ==========================================
# 7. Matched parameter comparison
# ==========================================

details = []

comparison = []

for case_id in EXPECTED_CASES:

    before = buggy[case_id]

    after = fixed[case_id]

    group = before["Group"]

    for field in [

        "Group",

        "Schema_Depth",

        "Payload_Depth",

        "Expected_Payload",

    ]:

        assert before.get(field) == after.get(field)

    details.extend([before, after])

    manifestation = (

        before["Outcome"] == "Failed"

        and after["Outcome"] == "Passed"

        and before.get("Source_Valid") is True

        and not before["Followup_Valid"]

    )

    comparison.append({

        "Experiment": "PV05",

        "Case_ID": case_id,

        "Group": group,

        "Schema_Depth": before["Schema_Depth"],

        "Payload_Depth": before["Payload_Depth"],

        **{

            f"{prefix}_{field}": row.get(field)

            for prefix, row in [

                ("Buggy", before),

                ("Fixed", after),

            ]

            for field in [

                "Source_Valid",

                "Followup_Completed",

                "Followup_Valid",

                "Followup_Reused",

                "Relation_Status",

                "Followup_Exception_Type",

                "Classification",

                "Outcome",

            ]

        },

        "Defect_Manifestation": manifestation,

    })


# ==========================================
# 8. Revision-level summary
# ==========================================

summary = []

for revision, observations, cache in [

    ("buggy", buggy, buggy_cache),

    ("fixed", fixed, fixed_cache),

]:

    rows = list(observations.values())

    relational = [

        row

        for row in rows

        if row["Group"] != "Explicit_Control"

    ]

    controls = [

        row

        for row in rows

        if row["Group"] == "Explicit_Control"

    ]

    classes = Counter(

        row["Classification"]

        for row in rows

    )

    passed = sum(

        row["Outcome"] == "Passed"

        for row in rows

    )

    exception_records = sum(

        row.get("Followup_Exception_Type")
        is not None

        for row in rows

    )

    unique_recursive_model_exceptions = sum(

        row["Group"] == "R2_Model_Validation"

        and row["Followup_Reused"] is False

        and row["Followup_Model_Completed"] is False

        for row in relational

    )

    summary.append({

        "Experiment": "PV05",

        "Framework": "CrewAI",

        "Revision": revision,

        "Total_Cases": len(rows),

        "Passed": passed,

        "Failed": len(rows) - passed,

        "Pass_Rate_pct": round(
            passed / len(rows) * 100,
            2,
        ),

        "Relational_Cases": len(relational),

        "Valid_Sources": sum(

            row["Source_Valid"]

            for row in relational

        ),

        "Relations_Evaluable": sum(

            row["Relation_Evaluable"]

            for row in relational

        ),

        "Relations_Satisfied": sum(

            row["Relation_Status"] == "Satisfied"

            for row in relational

        ),

        "Relations_Violated": sum(

            row["Relation_Status"] == "Violated"

            for row in relational

        ),

        "Relations_Unevaluable": sum(

            row["Relation_Status"] == "Not_Evaluable"

            for row in relational

        ),

        "Schema_Structure_Loss_Cases": (
            classes["Schema_Structure_Lost"]
        ),

        "Model_Construction_Exception_Cases": (

            classes[
                "Followup_Model_Construction_Exception"
            ]

        ),

        "Followup_Exception_Records": (
            exception_records
        ),

        "Unique_Recursive_Model_Exceptions": (
            unique_recursive_model_exceptions
        ),

        "Cached_Recursive_Operations": len(cache),

        "Recursive_Operation_Reuses": sum(

            row.get("Followup_Reused") is True

            for row in rows

        ),

        "Design_Derived_Utility_Calls": (

            len(relational)
            + len(cache)
            + len(controls)

        ),

        "Uncached_Utility_Call_Budget": (

            len(relational) * 2
            + len(controls)

        ),

        "Explicit_Controls": len(controls),

        "Controls_Passed": sum(

            row["Outcome"] == "Passed"

            for row in controls

        ),

        "Harness_Errors": 0,

        "Outcome_Inconsistencies": 0,

    })


# ==========================================
# 9. Oracle comparison
# ==========================================

manifestations = [

    row

    for row in comparison

    if row["Defect_Manifestation"]

]

total = len(manifestations)

assert total > 0

relation_detected = sum(

    row["Buggy_Relation_Status"] == "Violated"

    for row in manifestations

)

relation_unevaluable = sum(

    row["Buggy_Relation_Status"] == "Not_Evaluable"

    for row in manifestations

)

hybrid_detected = sum(

    row["Buggy_Outcome"] == "Failed"

    for row in manifestations

)

oracle_comparison = []

for name, detected, unevaluable in [

    (
        "Relation_Violation_Only",
        relation_detected,
        relation_unevaluable,
    ),

    (
        "Hybrid_Oracle",
        hybrid_detected,
        0,
    ),

]:

    evaluable = total - unevaluable

    oracle_comparison.append({

        "Experiment": "PV05",

        "Oracle": name,

        "Observed_Defect_Manifestations": total,

        "Evaluable_Configurations": evaluable,

        "Detected_Manifestations": detected,

        "Evaluable_But_Missed": evaluable - detected,

        "Unevaluable_Configurations": unevaluable,

        "Detection_Among_Evaluable_pct": (

            round(detected / evaluable * 100, 2)

            if evaluable

            else "N/A"

        ),

        "Detection_Across_All_Manifestations_pct": (

            round(detected / total * 100, 2)

        ),

        "Historical_Defects_Detected": int(
            detected > 0
        ),

    })


# ==========================================
# 10. Schema depth sensitivity
# ==========================================

schema_sensitivity = [

    row

    for row in comparison

    if row["Group"] in [

        "R1_Resolve_Refs",

        "R3_Strict_Sanitization",

    ]

]


# ==========================================
# 11. Payload depth sensitivity
# ==========================================

payload_sensitivity = []

for depth in [1, 2, 3, 5, 10]:

    case_id = f"R2_depth_{depth}"

    before = buggy[case_id]

    after = fixed[case_id]

    result = {

        "Experiment": "PV05",

        "Case_ID": case_id,

        "Payload_Depth": depth,

        "Expected_Depth": depth,

    }

    for prefix, row in [

        ("Buggy", before),

        ("Fixed", after),

    ]:

        source_details = row["Source_Details"]

        followup_details = row["Followup_Details"]

        result.update({

            f"{prefix}_Source_Depth": (

                source_details["Structure"][
                    "Observed_Depth"
                ]

            ),

            f"{prefix}_Model_Completed": (
                row["Followup_Model_Completed"]
            ),

            f"{prefix}_Observed_Depth": (

                followup_details["Structure"][
                    "Observed_Depth"
                ]

                if followup_details is not None

                else None

            ),

            f"{prefix}_Typed_Nodes_Valid": (

                followup_details["Typed_Nodes_Valid"]

                if followup_details is not None

                else None

            ),

            f"{prefix}_Outcome": row["Outcome"],

            f"{prefix}_Relation_Status": (
                row["Relation_Status"]
            ),

        })

    payload_sensitivity.append(result)


# ==========================================
# 12. Utility-level sensitivity
# ==========================================

group_summary = []

for group in [

    "R1_Resolve_Refs",

    "R2_Model_Validation",

    "R3_Strict_Sanitization",

    "Explicit_Control",

]:

    rows = [

        row

        for row in comparison

        if row["Group"] == group

    ]

    group_summary.append({

        "Experiment": "PV05",

        "Group": group,

        "Total_Cases": len(rows),

        "Buggy_Passed": sum(

            row["Buggy_Outcome"] == "Passed"

            for row in rows

        ),

        "Buggy_Failed": sum(

            row["Buggy_Outcome"] == "Failed"

            for row in rows

        ),

        "Fixed_Passed": sum(

            row["Fixed_Outcome"] == "Passed"

            for row in rows

        ),

        "Fixed_Failed": sum(

            row["Fixed_Outcome"] == "Failed"

            for row in rows

        ),

        "Buggy_Relations_Unevaluable": sum(

            row["Buggy_Relation_Status"]
            == "Not_Evaluable"

            for row in rows

        ),

    })


# ==========================================
# 13. Export results
# ==========================================

write_csv(

    "pv05_individual_observations.csv",

    details,

)

write_csv(

    "pv05_parameter_comparison.csv",

    comparison,

)

write_csv(

    "pv05_summary.csv",

    summary,

)

write_csv(

    "pv05_oracle_comparison.csv",

    oracle_comparison,

)

write_csv(

    "pv05_schema_depth_sensitivity.csv",

    schema_sensitivity,

)

write_csv(

    "pv05_payload_depth_sensitivity.csv",

    payload_sensitivity,

)

write_csv(

    "pv05_group_summary.csv",

    group_summary,

)


# ==========================================
# 14. Metadata
# ==========================================

test_file = EVIDENCE / (
    "test_pv05_recursive_variation.py"
)

metadata = {

    "Experiment": "PV05",

    "Framework": "CrewAI",

    "PR": 5500,

    "Root_Cause": "R5",

    "Symptom": "S3",

    "Symptom_Classification_Status": (
        "Provisional"
    ),

    "Component": "CS",

    "Schema_Depths": [2, 3, 5, 10],

    "Payload_Depths": [1, 2, 3, 5, 10],

    "Parameter_Cases": len(comparison),

    "Total_Observations": len(details),

    "Historical_Defects": 1,

    "Random_Seed": 42,

    "Matched_Test_Order": True,

    "External_LLM": False,

    "Test_SHA256": hashlib.sha256(
        test_file.read_bytes()
    ).hexdigest(),

    "Defect_Manifestation_Cases": [

        row["Case_ID"]

        for row in manifestations

    ],

    "Limitations": [

        "One known historical defect.",

        "Selected finite schema and payload depths.",

        "R1 and R3 compare selected structural "
        "properties, not full schema equivalence.",

        "Identical recursive utility inputs are cached.",

        "Cached exceptions are dependent observations.",

        "Buggy recursive model construction fails "
        "before payload depth can be evaluated.",

        "Oracle comparison is retrospective.",

        "Alternative relation-only policies may "
        "classify target exceptions as failures.",

        "Execution-budget reduction is design-derived "
        "rather than a measured runtime improvement.",

        "The fixed historical revision may include "
        "other changes beyond the specific bug fix.",

    ],

}

(RESULTS / "pv05_metadata.json").write_text(

    json.dumps(metadata, indent=2),

    encoding="utf-8",

)


# ==========================================
# 15. Terminal summary
# ==========================================

print("\n===== PV05 SUMMARY =====")

for row in summary:

    print(

        f"{row['Revision']}: "

        f"{row['Passed']} passed, "

        f"{row['Failed']} failed"

    )

    print(
        "Valid sources:",
        row["Valid_Sources"],
    )

    print(
        "Relations satisfied:",
        row["Relations_Satisfied"],
    )

    print(
        "Relations violated:",
        row["Relations_Violated"],
    )

    print(
        "Relations unevaluable:",
        row["Relations_Unevaluable"],
    )

    print(
        "Follow-up exception records:",
        row["Followup_Exception_Records"],
    )

    print(
        "Unique recursive model exceptions:",
        row["Unique_Recursive_Model_Exceptions"],
    )

    print(
        "Utility execution budget:",
        row["Design_Derived_Utility_Calls"],
    )

    print(
        "Recursive operation reuses:",
        row["Recursive_Operation_Reuses"],
    )

print("\n===== ORACLE COMPARISON =====")

for row in oracle_comparison:

    print(

        f"{row['Oracle']}: "

        f"{row['Detected_Manifestations']}/{total} "

        f"("
        f"{row['Detection_Across_All_Manifestations_pct']}"
        f"%)"

    )

print("\nTotal observations:", len(details))

print("Harness errors: 0")

print("Outcome inconsistencies: 0")

print("PV05 analysis completed.")

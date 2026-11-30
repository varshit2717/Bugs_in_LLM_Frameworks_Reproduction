
"""
PV01: Input Parameter Sensitivity Analysis

Extract structured observations from test logs.
Cross-check observations against JUnit XML.
Generate detailed, comparative and summary CSVs.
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
# 1. Read PowerShell-generated logs
# ==========================================

def read_text(path):

    data = path.read_bytes()

    if data.startswith((b"\xff\xfe", b"\xfe\xff")):

        return data.decode("utf-16")

    return data.decode("utf-8-sig")


# ==========================================
# 2. Write CSV files
# ==========================================

def write_csv(filename, rows):

    if not rows:
        raise ValueError("No results to write.")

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
        writer.writerows(rows)

    print(f"Generated: {filename}")


# ==========================================
# 3. Extract structured observations
# ==========================================

def extract_observations(revision):

    path = EVIDENCE / (
        f"pv01_{revision}_results.txt"
    )

    text = read_text(path)

    observations = {}

    decoder = json.JSONDecoder()

    for match in re.finditer(
        r"PV01_OBSERVATION\s+(?=\{)",
        text,
    ):

        row, _ = decoder.raw_decode(
            text[match.end():]
        )

        case = row["Case_ID"]

        if case in observations:

            raise RuntimeError(
                f"Duplicate observation: {case}"
            )

        row = {
            "Experiment": "PV01",
            "Framework": "LlamaIndex",
            "PR": 22169,
            "Revision": revision,
            **row,
        }

        observations[case] = row

    if len(observations) != 11:

        raise RuntimeError(
            f"{revision}: expected 11 observations, "
            f"found {len(observations)}"
        )

    # Ensure the target module was loaded
    # from the intended historical revision.

    target_lines = [
        line
        for line in text.splitlines()
        if "TARGET_MODULE:" in line
    ]

    expected_path = (
        f"historical\\{revision}\\"
    )

    if not any(
        expected_path in line.lower()
        for line in target_lines
    ):

        raise RuntimeError(
            f"Historical import verification failed: "
            f"{revision}"
        )

    return observations


# ==========================================
# 4. Extract pytest outcomes
# ==========================================

def extract_xml(revision):

    path = EVIDENCE / (
        f"pv01_{revision}_results.xml"
    )

    root = ET.parse(path).getroot()

    outcomes = {}

    for testcase in root.iter("testcase"):

        name = testcase.attrib["name"]

        match = re.search(
            r"\[([^\]]+)\]$",
            name,
        )

        if not match:

            raise RuntimeError(
                f"Cannot identify case: {name}"
            )

        case = match.group(1)

        if case in outcomes:

            raise RuntimeError(
                f"Duplicate XML case: {case}"
            )

        if testcase.find("error") is not None:

            outcome = "Error"

        elif testcase.find("failure") is not None:

            outcome = "Failed"

        elif testcase.find("skipped") is not None:

            outcome = "Skipped"

        else:

            outcome = "Passed"

        outcomes[case] = outcome

    return outcomes


# ==========================================
# 5. Validate evidence
# ==========================================

def validate(revision):

    observations = extract_observations(
        revision
    )

    outcomes = extract_xml(revision)

    assert set(observations) == set(outcomes)

    for case, row in observations.items():

        assert row["Source_Valid"] is True

        assert row["Followup_Completed"] is True

        assert row["Outcome"] == outcomes[case], (
            f"Outcome mismatch: {revision} {case}"
        )

        row["Pytest_Outcome"] = outcomes[case]

        row["Outcome_Consistent"] = True

        row["Identifier_JSON"] = json.dumps(
            row["Identifier"]
        )

    return observations


# ==========================================
# 6. Build comparison and summary
# ==========================================

buggy = validate("buggy")

fixed = validate("fixed")

assert set(buggy) == set(fixed)

details = []

comparison = []

for case in buggy:

    before = buggy[case]

    after = fixed[case]

    assert (
        before["Identifier_JSON"]
        == after["Identifier_JSON"]
    )

    assert (
        before["Identifier_Type"]
        == after["Identifier_Type"]
    )

    details.extend([before, after])

    comparison.append({
        "Experiment": "PV01",
        "Case_ID": case,
        "Identifier": before["Identifier_JSON"],
        "Identifier_Type": before["Identifier_Type"],
        "Oracle_Type": before["Oracle_Type"],
        "Expected_Call_Count": (
            before["Expected_Call_Count"]
        ),
        "Buggy_Call_Count": (
            before["Observed_Call_Count"]
        ),
        "Fixed_Call_Count": (
            after["Observed_Call_Count"]
        ),
        "Buggy_Outcome": before["Outcome"],
        "Fixed_Outcome": after["Outcome"],
        "Buggy_Relation_Satisfied": (
            before["Relation_Satisfied"]
        ),
        "Fixed_Relation_Satisfied": (
            after["Relation_Satisfied"]
        ),
        "Defect_Manifestation": (
            before["Outcome"] == "Failed"
            and after["Outcome"] == "Passed"
        ),
    })


summary = []

for revision, observations in [
    ("buggy", buggy),
    ("fixed", fixed),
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

    relational = [
        row for row in rows
        if row["Relation_Satisfied"] is not None
    ]

    satisfied = sum(
        row["Relation_Satisfied"] is True
        for row in relational
    )

    controls = [
        row for row in rows
        if row["Relation_Satisfied"] is None
    ]

    summary.append({
        "Experiment": "PV01",
        "Framework": "LlamaIndex",
        "Revision": revision,
        "Total_Cases": len(rows),
        "Passed": passed,
        "Failed": failed,
        "Pass_Rate_pct": round(
            passed / len(rows) * 100, 2
        ),
        "Relational_Cases": len(relational),
        "Relations_Satisfied": satisfied,
        "Relations_Violated": (
            len(relational) - satisfied
        ),
        "Relation_Satisfaction_pct": round(
            satisfied / len(relational) * 100, 2
        ),
        "Explicit_Controls": len(controls),
        "Controls_Passed": sum(
            row["Outcome"] == "Passed"
            for row in controls
        ),
    })


# ==========================================
# 7. Export results
# ==========================================

write_csv(
    "pv01_individual_observations.csv",
    details,
)

write_csv(
    "pv01_parameter_comparison.csv",
    comparison,
)

write_csv(
    "pv01_summary.csv",
    summary,
)


test_file = EVIDENCE / (
    "test_pv01_shard_variation.py"
)

metadata = {
    "Experiment": "PV01",
    "Framework": "LlamaIndex",
    "PR": 22169,
    "Target": "QdrantVectorStore.aquery",
    "Root_Cause": "R5",
    "Symptom": "S2",
    "Component": "DP",
    "Source_Identifier": 1,
    "Parameter_Cases": len(comparison),
    "Total_Observations": len(details),
    "Test_SHA256": hashlib.sha256(
        test_file.read_bytes()
    ).hexdigest(),
    "Outcome_Inconsistencies": 0,
    "Defect_Manifestation_Cases": [
        row["Case_ID"]
        for row in comparison
        if row["Defect_Manifestation"]
    ],
    "Limitation": (
        "Mocked shard selector with local "
        "in-memory Qdrant; not production routing."
    ),
}

(RESULTS / "pv01_metadata.json").write_text(
    json.dumps(metadata, indent=2),
    encoding="utf-8",
)


print("\n===== PV01 SUMMARY =====")

for row in summary:

    print(
        f"{row['Revision']}: "
        f"{row['Passed']} passed, "
        f"{row['Failed']} failed"
    )

    print(
        f"Relations satisfied: "
        f"{row['Relations_Satisfied']}/"
        f"{row['Relational_Cases']}"
    )

print(
    "Defect manifestation cases:",
    metadata["Defect_Manifestation_Cases"],
)

print("Observations:", len(details))

print("Outcome inconsistencies: 0")

print("PV01 analysis completed.")


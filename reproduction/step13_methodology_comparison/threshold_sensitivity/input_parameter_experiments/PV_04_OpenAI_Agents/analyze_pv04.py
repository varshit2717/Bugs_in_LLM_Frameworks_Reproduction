
"""
PV04: OpenAI Agents SDK History Limit Sensitivity Analysis

Historical PR: 4365

Objectives:
- Validate structured observations against JUnit XML.
- Evaluate history limit and history size sensitivity.
- Compare output, interaction and hybrid oracles.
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
        f"pv04_{revision}_results.txt"
    )

    decoder = json.JSONDecoder()

    observations = {}

    for match in re.finditer(
        r"PV04_OBSERVATION\s+(?=\{)",
        text,
    ):

        row, _ = decoder.raw_decode(
            text[match.end():]
        )

        case_id = row["Case_ID"]

        assert case_id not in observations

        observations[case_id] = {

            "Experiment": "PV04",

            "Framework": "OpenAI Agents SDK",

            "PR": 4365,

            "Revision": revision,

            **row,

        }

    assert len(observations) == 18

    expected_location = (
        f".venv_{revision}\\lib\\site-packages\\"
        "agents\\memory\\"
        "openai_conversations_session.py"
    )

    assert any(

        expected_location in line.lower()

        for line in text.splitlines()

        if "TARGET_MODULE:" in line

    ), f"Incorrect module location: {revision}"

    cache_match = re.search(
        r"PV04 UNIQUE CACHED SOURCES:\s*(\d+)",
        text,
    )

    assert cache_match is not None

    cached_sources = int(
        cache_match.group(1)
    )

    assert cached_sources == 5

    return observations, cached_sources


# ==========================================
# 3. Extract JUnit XML results
# ==========================================

def extract_xml(revision):

    root = ET.parse(
        EVIDENCE /
        f"pv04_{revision}_results.xml"
    ).getroot()

    outcomes = {}

    for testcase in root.iter("testcase"):

        match = re.search(
            r"\[([^\]]+)\]$",
            testcase.attrib["name"],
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


# ==========================================
# 4. Validate experimental evidence
# ==========================================

def validate(revision):

    observations, cached_sources = (
        extract_observations(revision)
    )

    outcomes = extract_xml(revision)

    assert set(observations) == set(outcomes)

    sources = {}

    for case_id, row in observations.items():

        assert row["Outcome"] in (
            "Passed",
            "Failed",
        )

        assert row["Outcome"] == outcomes[case_id]

        assert row["Source_Valid"] is True

        row["Pytest_Outcome"] = outcomes[case_id]

        row["Outcome_Consistent"] = True

        history_size = row["History_Size"]

        explicit = row["Explicit_Limit"]

        settings = row["Settings_Limit"]

        effective = (
            explicit
            if explicit is not None
            else settings
        )

        assert row["Effective_Limit"] == effective

        assert row["Source_Limit"] == max(
            history_size,
            1,
        )

        if not row["Source_Reused"]:

            assert history_size not in sources

            sources[history_size] = (
                row["Source_Details"]
            )

        else:

            assert (
                sources[history_size]
                == row["Source_Details"]
            )

        # Independently verify expected counts.

        expected_count = (

            history_size

            if effective is None

            else min(effective, history_size)

        )

        assert (
            row["Expected_History_Count"]
            == expected_count
        )

        assert (
            row["Observed_History_Count"]
            == len(row["Followup_Details"]["History"])
        )

        assert row["History_Count_Correct"] == (

            row["Observed_History_Count"]
            == expected_count

        )

        assert row["History_Content_Correct"] == (

            row["Followup_Details"]["History"]
            == row["Expected_History"]

        )

        expected_list_count = (
            0 if effective == 0 else 1
        )

        assert (
            row["Expected_List_Count"]
            == expected_list_count
        )

        assert row["Observed_List_Count"] == (
            row["Followup_Details"]["List_Count"]
        )

        assert row["Listing_Count_Correct"] == (

            row["Observed_List_Count"]
            == expected_list_count

        )

        # Verify combined oracle outcomes.

        assert row["Output_Oracle_Satisfied"] == all([

            row["History_Count_Correct"],

            row["History_Content_Correct"],

        ])

        assert row[
            "Interaction_Oracle_Satisfied"
        ] == all([

            row["Listing_Count_Correct"],

            row["Listing_Arguments_Correct"],

            row["Yielded_Count_Correct"],

        ])

        assert row[
            "Hybrid_Oracle_Satisfied"
        ] == all([

            row["Source_Valid"],

            row["Output_Oracle_Satisfied"],

            row["History_Relation_Satisfied"],

            row["Interaction_Oracle_Satisfied"],

            row["Listing_Relation_Satisfied"],

            row["Initialization_Relation_Satisfied"],

            row["Initialization_Correct"],

        ])

        assert row["Hybrid_Oracle_Satisfied"] == (

            row["Outcome"] == "Passed"

        )

    assert len(sources) == cached_sources

    assert set(sources) == {
        0, 1, 5, 10, 20
    }

    return observations, sources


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

        "Mode",

        "History_Size",

        "Explicit_Limit",

        "Settings_Limit",

        "Effective_Limit",

        "Expected_History_Count",

        "Expected_List_Count",

        "Expected_History",

    ]:

        assert before[field] == after[field]

    details.extend([before, after])

    manifestation = (

        before["Outcome"] == "Failed"

        and after["Outcome"] == "Passed"

        and (

            not before["Output_Oracle_Satisfied"]

            or not before[
                "Interaction_Oracle_Satisfied"
            ]

        )

    )

    comparison.append({

        "Experiment": "PV04",

        "Case_ID": case_id,

        **{

            field: before[field]

            for field in [

                "Mode",

                "History_Size",

                "Explicit_Limit",

                "Settings_Limit",

                "Effective_Limit",

                "Expected_History_Count",

                "Expected_List_Count",

            ]

        },

        **{

            f"{prefix}_{field}": row[field]

            for prefix, row in [

                ("Buggy", before),

                ("Fixed", after),

            ]

            for field in [

                "Observed_History_Count",

                "Observed_List_Count",

                "Observed_Items_Yielded",

                "History_Relation_Satisfied",

                "Listing_Relation_Satisfied",

                "Output_Oracle_Satisfied",

                "Interaction_Oracle_Satisfied",

                "Hybrid_Oracle_Satisfied",

                "Classification",

                "Outcome",

            ]

        },

        "Defect_Manifestation": manifestation,

    })


# ==========================================
# 6. Revision-level summary
# ==========================================

summary = []

for revision, observations, sources in [

    ("buggy", buggy, buggy_sources),

    ("fixed", fixed, fixed_sources),

]:

    rows = list(observations.values())

    passed = sum(
        row["Outcome"] == "Passed"
        for row in rows
    )

    classes = Counter(
        row["Classification"]
        for row in rows
    )

    summary.append({

        "Experiment": "PV04",

        "Framework": "OpenAI Agents SDK",

        "Revision": revision,

        "Total_Cases": len(rows),

        "Passed": passed,

        "Failed": len(rows) - passed,

        "Pass_Rate_pct": round(
            passed / len(rows) * 100,
            2,
        ),

        "Output_Oracles_Satisfied": sum(

            row["Output_Oracle_Satisfied"]
            for row in rows

        ),

        "Interaction_Oracles_Satisfied": sum(

            row["Interaction_Oracle_Satisfied"]
            for row in rows

        ),

        "History_Relations_Satisfied": sum(

            row["History_Relation_Satisfied"]
            for row in rows

        ),

        "Listing_Relations_Satisfied": sum(

            row["Listing_Relation_Satisfied"]
            for row in rows

        ),

        "Output_And_Interaction_Violations": (
            classes["Output_And_Interaction_Violation"]
        ),

        "Interaction_Only_Violations": (
            classes["Interaction_Only_Violation"]
        ),

        "Output_Only_Violations": (
            classes["Output_Only_Violation"]
        ),

        "Cached_Sources": len(sources),

        "Source_Reuses": len(rows) - len(sources),

        "Design_Derived_Get_Items_Executions": (
            len(sources) + len(rows)
        ),

        "Observed_Mock_Listing_Calls": (

            sum(
                source["List_Count"]
                for source in sources.values()
            )

            + sum(
                row["Observed_List_Count"]
                for row in rows
            )

        ),

        "Observed_Mock_Create_Calls": (

            sum(
                source["Create_Count"]
                for source in sources.values()
            )

            + sum(
                row["Followup_Details"]["Create_Count"]
                for row in rows
            )

        ),

        "External_API_Requests": 0,

        "Execution_Errors": 0,

        "Outcome_Inconsistencies": 0,

    })


# ==========================================
# 7. Oracle effectiveness comparison
# ==========================================

manifestations = [

    row

    for row in comparison

    if row["Defect_Manifestation"]

]

total = len(manifestations)

assert total > 0

oracle_comparison = []

for name, field in [

    (
        "Output_Only",
        "Buggy_Output_Oracle_Satisfied",
    ),

    (
        "Interaction_Only",
        "Buggy_Interaction_Oracle_Satisfied",
    ),

    (
        "Hybrid_Oracle",
        "Buggy_Hybrid_Oracle_Satisfied",
    ),

]:

    detected = sum(

        not row[field]

        for row in manifestations

    )

    oracle_comparison.append({

        "Experiment": "PV04",

        "Oracle": name,

        "Observed_Defect_Manifestations": total,

        "Detected_Manifestations": detected,

        "Missed_Manifestations": (
            total - detected
        ),

        "Configuration_Detection_pct": round(
            detected / total * 100,
            2,
        ),

        "Historical_Defects_Detected": int(
            detected > 0
        ),

    })


# ==========================================
# 8. History limit sensitivity
# ==========================================

limit_sensitivity = [

    row

    for row in comparison

    if (

        row["Mode"] == "explicit"

        and row["History_Size"] == 10

    )

]

limit_sensitivity.sort(
    key=lambda row: row["Effective_Limit"]
)

assert [

    row["Effective_Limit"]
    for row in limit_sensitivity

] == [0, 1, 2, 5, 10, 20]


# ==========================================
# 9. Available history size sensitivity
# ==========================================

history_sensitivity = [

    row

    for row in comparison

    if (

        row["Mode"] == "explicit"

        and row["Effective_Limit"] == 0

    )

]

history_sensitivity.sort(
    key=lambda row: row["History_Size"]
)

assert [

    row["History_Size"]
    for row in history_sensitivity

] == [0, 1, 5, 10, 20]


# ==========================================
# 10. Configuration mode sensitivity
# ==========================================

mode_sensitivity = []

for mode in sorted({

    row["Mode"]
    for row in comparison

}):

    rows = [

        row

        for row in comparison

        if row["Mode"] == mode

    ]

    mode_sensitivity.append({

        "Experiment": "PV04",

        "Mode": mode,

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

    })


# ==========================================
# 11. Export CSV files
# ==========================================

write_csv(
    "pv04_individual_observations.csv",
    details,
)

write_csv(
    "pv04_parameter_comparison.csv",
    comparison,
)

write_csv(
    "pv04_summary.csv",
    summary,
)

write_csv(
    "pv04_oracle_comparison.csv",
    oracle_comparison,
)

write_csv(
    "pv04_limit_sensitivity.csv",
    limit_sensitivity,
)

write_csv(
    "pv04_history_size_sensitivity.csv",
    history_sensitivity,
)

write_csv(
    "pv04_mode_sensitivity.csv",
    mode_sensitivity,
)


# ==========================================
# 12. Metadata
# ==========================================

test_file = EVIDENCE / (
    "test_pv04_history_variation.py"
)

metadata = {

    "Experiment": "PV04",

    "Framework": "OpenAI Agents SDK",

    "PR": 4365,

    "Root_Cause": "R4",

    "Symptom": "S2",

    "Component": "FM",

    "Parameter_Cases": len(comparison),

    "Total_Observations": len(details),

    "Historical_Defects": 1,

    "History_Sizes": [
        0, 1, 5, 10, 20
    ],

    "Explicit_Limit_Grid": [
        0, 1, 2, 5, 10, 20
    ],

    "Defect_Manifestation_Cases": [

        row["Case_ID"]

        for row in manifestations

    ],

    "Interaction_Only_Cases": [

        row["Case_ID"]

        for row in comparison

        if row["Buggy_Classification"]
        == "Interaction_Only_Violation"

    ],

    "Test_SHA256": hashlib.sha256(
        test_file.read_bytes()
    ).hexdigest(),

    "External_API_Requests": 0,

    "Execution_Errors": 0,

    "Outcome_Inconsistencies": 0,

    "Limitations": [

        "One known historical defect.",

        "Targeted exploratory input grid.",

        "Mocked history listing dependency.",

        "The mock exposes available items at "
        "limit zero to preserve the historical "
        "defect-triggering condition.",

        "No production API cost or network "
        "performance measurements.",

        "Oracle comparison is retrospective.",

        "Manifestations are not independent bugs.",

        "Source reuse creates dependent cases.",

    ],

}

(RESULTS / "pv04_metadata.json").write_text(

    json.dumps(metadata, indent=2),

    encoding="utf-8",

)


# ==========================================
# 13. Terminal summary
# ==========================================

print("\n===== PV04 SUMMARY =====")

for row in summary:

    print(

        f"{row['Revision']}: "

        f"{row['Passed']} passed, "

        f"{row['Failed']} failed"

    )

    print(
        "Output oracles satisfied:",
        row["Output_Oracles_Satisfied"],
    )

    print(
        "Interaction oracles satisfied:",
        row["Interaction_Oracles_Satisfied"],
    )

    print(
        "Get items execution budget:",
        row["Design_Derived_Get_Items_Executions"],
    )

    print(
        "Observed mocked listing calls:",
        row["Observed_Mock_Listing_Calls"],
    )

print("\n===== ORACLE COMPARISON =====")

for row in oracle_comparison:

    print(

        f"{row['Oracle']}: "

        f"{row['Detected_Manifestations']}/"

        f"{total} "

        f"({row['Configuration_Detection_pct']}%)"

    )

print(
    "\nInteraction-only cases:",
    metadata["Interaction_Only_Cases"],
)

print("Total observations:", len(details))

print("Execution errors: 0")

print("Outcome inconsistencies: 0")

print("PV04 analysis completed.")


"""
Task 13.2: Parameter Evaluation

Extract experimental results from archived JUnit XML
reports for conventional and improved metamorphic tests.

Outputs:
    experiment_results.csv
    individual_test_results.csv
    methodology_summary.csv
    matched_experiment_comparison.csv
    evidence_inventory.csv

No additional Python packages required.
"""

import csv
import xml.etree.ElementTree as ET
from pathlib import Path


# ==================================================
# 1. Directory configuration
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

COMPARISON_DIR = BASE_DIR.parent

BASELINE_DIR = COMPARISON_DIR / "baseline_testing"

IMPROVEMENT_DIR = (
    COMPARISON_DIR / "methodology_improvement"
)

RESULTS_DIR = BASE_DIR / "results"

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==================================================
# 2. Experiment metadata
# ==================================================

BASELINE_METADATA = {
    "BL_01": ("MR01", "LlamaIndex", 22169),
    "BL_02": ("MR02", "AutoGen", 5509),
    "BL_03": ("MR03", "AutoGen", 6337),
    "BL_04": ("MR04", "OpenAI Agents SDK", 4365),
    "BL_05": ("MR05", "CrewAI", 5500),
    "BL_06": ("EV01", "Haystack", 12790),
    "BL_07": ("EV02", "LlamaIndex", 21780),
    "BL_08": ("EV03", "CrewAI", 7435),
    "BL_09": ("EV04", "OpenAI Agents SDK", 4655),
    "BL_10": ("EV05", "LlamaIndex", 20839),
}

IMPROVED_METADATA = {
    "MR_01_V2": ("MR01", "LlamaIndex", 22169),
    "MR_02_V2": ("MR02", "AutoGen", 5509),
    "MR_03_V2": ("MR03", "AutoGen", 6337),
    "MR_04_V2": ("MR04", "OpenAI Agents SDK", 4365),
    "MR_05_V2": ("MR05", "CrewAI", 5500),
    "MR_05_V3": ("MR05", "CrewAI", 5500),
}

MATCHED_EXPERIMENTS = {
    "MR01": ("BL_01", "MR_01_V2", 3, 3),
    "MR02": ("BL_02", "MR_02_V2", 3, 3),
    "MR03": ("BL_03", "MR_03_V2", 4, 4),
    "MR04": ("BL_04", "MR_04_V2", 4, 4),
    "MR05": ("BL_05", "MR_05_V3", 4, 7),
}


# ==================================================
# 3. Helper functions
# ==================================================

def percentage(numerator, denominator):

    if denominator == 0:
        return ""

    return round(
        numerator / denominator * 100,
        2,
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
            fieldnames=list(rows[0].keys()),
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated: {path.name}")


# ==================================================
# 4. Distinguish behavioral and diagnostic tests
# ==================================================

def classify_test(test_name):

    name = test_name.lower()

    diagnostic_patterns = [
        "record_import",
        "record_loaded_modules",
        "report_loaded_modules",
        "record_imported_modules",
        "record_imported",
    ]

    if any(
        pattern in name
        for pattern in diagnostic_patterns
    ):
        return "Environment"

    return "Behavioral"


# ==================================================
# 5. Locate archived XML reports
# ==================================================

def find_xml(directory, revision):

    candidates = sorted(
        path
        for path in directory.glob("*.xml")
        if revision in path.name.lower()
    )

    if len(candidates) != 1:

        raise RuntimeError(
            f"{directory.name}: expected one "
            f"{revision} XML report, "
            f"found {len(candidates)}"
        )

    return candidates[0]


# ==================================================
# 6. Parse individual JUnit test cases
# ==================================================

def parse_xml(path):

    root = ET.parse(path).getroot()

    cases = []

    for testcase in root.iter("testcase"):

        name = testcase.attrib.get("name", "")

        classname = testcase.attrib.get(
            "classname", ""
        )

        duration = float(
            testcase.attrib.get("time", 0)
        )

        failure = testcase.find("failure")
        error = testcase.find("error")
        skipped = testcase.find("skipped")

        message = ""

        if error is not None:

            status = "Error"

            message = error.attrib.get(
                "message", ""
            )

        elif failure is not None:

            status = "Failed"

            message = failure.attrib.get(
                "message", ""
            )

        elif skipped is not None:

            status = "Skipped"

            message = skipped.attrib.get(
                "message", ""
            )

        else:

            status = "Passed"

        cases.append({
            "Test_ID": f"{classname}::{name}",
            "Test_Name": name,
            "Test_Type": classify_test(name),
            "Status": status,
            "Test_Duration_Seconds": duration,
            "Failure_Message": message,
        })

    if not cases:

        raise RuntimeError(
            f"No test cases found: {path}"
        )

    # Suite time is different from summed
    # individual test durations.

    if "time" in root.attrib:

        suite_time = float(
            root.attrib["time"]
        )

    else:

        suites = root.findall("testsuite")

        if suites and all(
            "time" in suite.attrib
            for suite in suites
        ):

            suite_time = sum(
                float(suite.attrib["time"])
                for suite in suites
            )

        else:

            suite_time = ""

    return cases, suite_time


# ==================================================
# 7. Calculate revision-level statistics
# ==================================================

def revision_statistics(cases):

    behavioral = [
        case for case in cases
        if case["Test_Type"] == "Behavioral"
    ]

    environment = [
        case for case in cases
        if case["Test_Type"] == "Environment"
    ]

    result = {
        "Total": len(cases),
        "Behavioral": len(behavioral),
        "Environment": len(environment),
    }

    for status in [
        "Passed",
        "Failed",
        "Error",
        "Skipped",
    ]:

        result[status] = sum(
            case["Status"] == status
            for case in cases
        )

        result[f"Behavioral_{status}"] = sum(
            case["Status"] == status
            for case in behavioral
        )

        result[f"Environment_{status}"] = sum(
            case["Status"] == status
            for case in environment
        )

    return result


# ==================================================
# 8. Analyze each historical experiment
# ==================================================

def analyze_experiment(
    directory,
    methodology,
    metadata,
    include_final=True,
):

    defect_id, framework, pr = metadata

    buggy_xml = find_xml(directory, "buggy")

    fixed_xml = find_xml(directory, "fixed")

    buggy_cases, buggy_time = parse_xml(
        buggy_xml
    )

    fixed_cases, fixed_time = parse_xml(
        fixed_xml
    )

    buggy_ids = sorted(
        case["Test_ID"]
        for case in buggy_cases
    )

    fixed_ids = sorted(
        case["Test_ID"]
        for case in fixed_cases
    )

    matching_tests = buggy_ids == fixed_ids

    buggy = revision_statistics(
        buggy_cases
    )

    fixed = revision_statistics(
        fixed_cases
    )

    # Candidate detection:
    # At least one behavioral failure on buggy,
    # every behavioral test passes on fixed,
    # and no errors or skipped cases.
    #
    # Historical attribution still requires
    # manual failure-log verification.

    candidate_detection = int(
        matching_tests
        and buggy["Behavioral_Failed"] > 0
        and fixed["Behavioral_Passed"]
        == fixed["Behavioral"]
        and buggy["Error"] == 0
        and fixed["Error"] == 0
        and buggy["Skipped"] == 0
        and fixed["Skipped"] == 0
        and buggy["Environment_Failed"] == 0
        and fixed["Environment_Failed"] == 0
    )

    row = {
        "Experiment": directory.name,
        "Defect_ID": defect_id,
        "Framework": framework,
        "PR": pr,
        "Methodology": methodology,
        "Include_Final": include_final,
        "Matching_Test_Cases": matching_tests,

        "Buggy_Total": buggy["Total"],
        "Buggy_Passed": buggy["Passed"],
        "Buggy_Failed": buggy["Failed"],
        "Buggy_Errors": buggy["Error"],
        "Buggy_Skipped": buggy["Skipped"],

        "Fixed_Total": fixed["Total"],
        "Fixed_Passed": fixed["Passed"],
        "Fixed_Failed": fixed["Failed"],
        "Fixed_Errors": fixed["Error"],
        "Fixed_Skipped": fixed["Skipped"],

        "Buggy_Behavioral_Tests": (
            buggy["Behavioral"]
        ),

        "Fixed_Behavioral_Tests": (
            fixed["Behavioral"]
        ),

        "Environment_Tests": (
            buggy["Environment"]
        ),

        "Buggy_Behavioral_Failed": (
            buggy["Behavioral_Failed"]
        ),

        "Buggy_Behavioral_Passed": (
            buggy["Behavioral_Passed"]
        ),

        "Fixed_Behavioral_Passed": (
            fixed["Behavioral_Passed"]
        ),

        "Behavioral_Failure_Rate_pct": percentage(
            buggy["Behavioral_Failed"],
            buggy["Behavioral"],
        ),

        "Fixed_Behavioral_Pass_Rate_pct": percentage(
            fixed["Behavioral_Passed"],
            fixed["Behavioral"],
        ),

        "Candidate_Defect_Detected": (
            candidate_detection
        ),

        "Buggy_Suite_Time_s": buggy_time,
        "Fixed_Suite_Time_s": fixed_time,
    }

    details = []

    for revision, cases in [
        ("Buggy", buggy_cases),
        ("Fixed", fixed_cases),
    ]:

        for case in cases:

            details.append({
                "Experiment": directory.name,
                "Defect_ID": defect_id,
                "Framework": framework,
                "Methodology": methodology,
                "Include_Final": include_final,
                "Revision": revision,
                **case,
            })

    inventory = {
        "Experiment": directory.name,
        "Methodology": methodology,
        "Python_Files": len(
            list(directory.glob("*.py"))
        ),
        "XML_Files": len(
            list(directory.glob("*.xml"))
        ),
        "TXT_Files": len(
            list(directory.glob("*.txt"))
        ),
        "Dependency_Manifests": len(
            list(directory.glob("dependencies*.txt"))
        ),
        "Buggy_XML": buggy_xml.name,
        "Fixed_XML": fixed_xml.name,
    }

    return row, details, inventory


# ==================================================
# 9. Aggregate methodology results
# ==================================================

def summarize(label, experiments):

    total = len(experiments)

    defective_cases = sum(
        row["Candidate_Defect_Detected"]
        for row in experiments
    )

    behavioral = sum(
        row["Buggy_Behavioral_Tests"]
        for row in experiments
    )

    failures = sum(
        row["Buggy_Behavioral_Failed"]
        for row in experiments
    )

    fixed_behavioral = sum(
        row["Fixed_Behavioral_Tests"]
        for row in experiments
    )

    fixed_passes = sum(
        row["Fixed_Behavioral_Passed"]
        for row in experiments
    )

    return {
        "Comparison_Group": label,
        "Frameworks": len({
            row["Framework"]
            for row in experiments
        }),
        "Historical_Defects": total,

        "Collected_Tests": sum(
            row["Buggy_Total"]
            for row in experiments
        ),

        "Behavioral_Tests": behavioral,

        "Environment_Tests": sum(
            row["Environment_Tests"]
            for row in experiments
        ),

        "Buggy_Behavioral_Failures": failures,

        "Buggy_Behavioral_Passes": sum(
            row["Buggy_Behavioral_Passed"]
            for row in experiments
        ),

        "Fixed_Behavioral_Passes": fixed_passes,

        "Candidate_Defects_Detected": (
            defective_cases
        ),

        "Candidate_Detection_Rate_pct": percentage(
            defective_cases,
            total,
        ),

        "Behavioral_Failure_Rate_pct": percentage(
            failures,
            behavioral,
        ),

        "Fixed_Behavioral_Pass_Rate_pct": percentage(
            fixed_passes,
            fixed_behavioral,
        ),
    }


# ==================================================
# 10. Main evaluation
# ==================================================

def main():

    experiments = []
    test_details = []
    inventory = []

    for experiment, metadata in (
        BASELINE_METADATA.items()
    ):

        result, details, evidence = (
            analyze_experiment(
                BASELINE_DIR / experiment,
                "Conventional",
                metadata,
            )
        )

        experiments.append(result)

        test_details.extend(details)

        inventory.append(evidence)

    for experiment, metadata in (
        IMPROVED_METADATA.items()
    ):

        # Retain V2 as refinement evidence.
        # Use V3 in the final comparison.

        include_final = (
            experiment != "MR_05_V2"
        )

        result, details, evidence = (
            analyze_experiment(
                IMPROVEMENT_DIR / experiment,
                "Improved",
                metadata,
                include_final,
            )
        )

        experiments.append(result)

        test_details.extend(details)

        inventory.append(evidence)

    baseline = [
        row for row in experiments
        if row["Methodology"] == "Conventional"
    ]

    improved = [
        row for row in experiments
        if row["Methodology"] == "Improved"
        and row["Include_Final"]
    ]

    matched_baseline = [
        row for row in baseline
        if row["Defect_ID"] in MATCHED_EXPERIMENTS
    ]

    summary = [
        summarize(
            "All_Conventional_10",
            baseline,
        ),
        summarize(
            "Matched_Conventional_5",
            matched_baseline,
        ),
        summarize(
            "Matched_Improved_5",
            improved,
        ),
    ]

    # Paired comparison of the same five defects.

    indexed = {
        row["Experiment"]: row
        for row in experiments
    }

    comparisons = []

    for defect_id, config in (
        MATCHED_EXPERIMENTS.items()
    ):

        (
            baseline_id,
            improved_id,
            baseline_invocations,
            improved_invocations,
        ) = config

        bl = indexed[baseline_id]
        mr = indexed[improved_id]

        baseline_tests = bl[
            "Buggy_Behavioral_Tests"
        ]

        improved_tests = mr[
            "Buggy_Behavioral_Tests"
        ]

        comparisons.append({
            "Defect_ID": defect_id,
            "Framework": bl["Framework"],

            "Baseline_Experiment": baseline_id,
            "Improved_Experiment": improved_id,

            "Baseline_Behavioral_Tests": (
                baseline_tests
            ),

            "Improved_Behavioral_Tests": (
                improved_tests
            ),

            "Test_Count_Reduction_pct": percentage(
                baseline_tests - improved_tests,
                baseline_tests,
            ),

            "Baseline_Planned_Invocations": (
                baseline_invocations
            ),

            "Improved_Planned_Invocations": (
                improved_invocations
            ),

            "Planned_Invocation_Overhead_pct": (
                percentage(
                    improved_invocations
                    - baseline_invocations,
                    baseline_invocations,
                )
            ),

            "Baseline_Buggy_Failures": bl[
                "Buggy_Behavioral_Failed"
            ],

            "Improved_Buggy_Failures": mr[
                "Buggy_Behavioral_Failed"
            ],

            "Baseline_Candidate_Detected": bl[
                "Candidate_Defect_Detected"
            ],

            "Improved_Candidate_Detected": mr[
                "Candidate_Defect_Detected"
            ],

            "Baseline_Buggy_Time_s": bl[
                "Buggy_Suite_Time_s"
            ],

            "Improved_Buggy_Time_s": mr[
                "Buggy_Suite_Time_s"
            ],

            "Baseline_Fixed_Time_s": bl[
                "Fixed_Suite_Time_s"
            ],

            "Improved_Fixed_Time_s": mr[
                "Fixed_Suite_Time_s"
            ],
        })

    write_csv(
        "experiment_results.csv",
        experiments,
    )

    write_csv(
        "individual_test_results.csv",
        test_details,
    )

    write_csv(
        "methodology_summary.csv",
        summary,
    )

    write_csv(
        "matched_experiment_comparison.csv",
        comparisons,
    )

    write_csv(
        "evidence_inventory.csv",
        inventory,
    )

    print("\n===== METHODOLOGY SUMMARY =====")

    for row in summary:

        print(
            f"\n{row['Comparison_Group']}"
        )

        for key, value in row.items():

            if key != "Comparison_Group":

                print(f"  {key}: {value}")

    print("\n===== MATCHED COMPARISON =====")

    for row in comparisons:

        print(
            f"{row['Defect_ID']}: "
            f"Tests "
            f"{row['Baseline_Behavioral_Tests']}"
            f" -> "
            f"{row['Improved_Behavioral_Tests']}"
        )

    print("\n===== VALIDATION WARNINGS =====")

    for row in experiments:

        if not row["Matching_Test_Cases"]:

            print(
                "WARNING: test mismatch:",
                row["Experiment"],
            )

        if (
            row["Buggy_Errors"]
            or row["Fixed_Errors"]
            or row["Buggy_Skipped"]
            or row["Fixed_Skipped"]
        ):

            print(
                "WARNING: error/skipped cases:",
                row["Experiment"],
            )

    print(
        "\nDetection counts are XML-based "
        "candidates requiring failure attribution."
    )

    print(
        "Invocation counts are planned, "
        "not dynamically instrumented."
    )

    print(
        "Runtime values are single-run "
        "observations only."
    )

    print(
        "\nParameter extraction completed."
    )


if __name__ == "__main__":
    main()

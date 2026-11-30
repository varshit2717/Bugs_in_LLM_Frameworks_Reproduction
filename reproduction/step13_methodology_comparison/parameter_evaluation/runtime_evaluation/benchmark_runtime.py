
"""
Task 13.2.4: Repeated Runtime Evaluation

Five matched historical defects.
Two methodologies.
Two historical revisions.

Default:
    1 warm-up per configuration
    10 measured repetitions per configuration
    200 measured suite executions

Measurements:
    Fresh-process wall-clock runtime
    Pytest suite runtime
    Outcome consistency

No additional Python packages required.
"""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from pathlib import Path
from datetime import datetime
from collections import defaultdict


# =============================================
# 1. Directory configuration
# =============================================

BASE_DIR = Path(__file__).resolve().parent

COMPARISON_DIR = BASE_DIR.parent.parent

REPRO_DIR = COMPARISON_DIR.parent

MR_ROOT = REPRO_DIR / "step11_metamorphic_testing"

BASELINE_ROOT = COMPARISON_DIR / "baseline_testing"

IMPROVED_ROOT = (
    COMPARISON_DIR / "methodology_improvement"
)


# =============================================
# 2. Experiment configuration
# =============================================

EXPERIMENTS = {
    "MR01": {
        "framework": "LlamaIndex",
        "folder": "step11_pr22169",
        "baseline": "BL_01",
        "improved": "MR_01_V2",
        "module": "llama_index.vector_stores.qdrant",
    },
    "MR02": {
        "framework": "AutoGen",
        "folder": "step11_autogen_pr5509",
        "baseline": "BL_02",
        "improved": "MR_02_V2",
        "module": "autogen_agentchat",
    },
    "MR03": {
        "framework": "AutoGen",
        "folder": "step11_autogen_pr6337",
        "baseline": "BL_03",
        "improved": "MR_03_V2",
        "module": "autogen_agentchat",
    },
    "MR04": {
        "framework": "OpenAI Agents SDK",
        "folder": "step11_openai_agents_pr4365",
        "baseline": "BL_04",
        "improved": "MR_04_V2",
        "module": (
            "agents.memory.openai_conversations_session"
        ),
    },
    "MR05": {
        "framework": "CrewAI",
        "folder": "MR_05_CrewAI",
        "baseline": "BL_05",
        "improved": "MR_05_V3",
        "module": (
            "crewai.utilities.pydantic_schema_utils"
        ),
    },
}


DIAGNOSTIC_PATTERNS = [
    "record_import",
    "record_loaded_modules",
    "report_loaded_modules",
    "record_imported_modules",
    "record_imported",
]


# =============================================
# 3. Helper functions
# =============================================

def sha256(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def is_diagnostic(name):

    return any(
        pattern in name.lower()
        for pattern in DIAGNOSTIC_PATTERNS
    )


def require_file(path):

    if not path.is_file():

        raise FileNotFoundError(path)

    return path


def only_one(paths, description):

    paths = list(paths)

    if len(paths) != 1:

        raise RuntimeError(
            f"{description}: expected one file, "
            f"found {len(paths)}: {paths}"
        )

    return paths[0]


def write_csv(path, rows):

    if not rows:
        return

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


def run_command(command, cwd, timeout=300):

    env = os.environ.copy()

    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)

    env.pop("PYTEST_ADDOPTS", None)
    env.pop("PYTEST_PLUGINS", None)

    env["PYTHONHASHSEED"] = "42"

    return subprocess.run(
        [str(arg) for arg in command],
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=timeout,
    )


def is_inside(path, parent):

    return Path(path).resolve().is_relative_to(
        Path(parent).resolve()
    )


# =============================================
# 4. Parse JUnit XML
# =============================================

def parse_xml(path, exclude_diagnostics=True):

    root = ET.parse(path).getroot()

    outcomes = {}

    for case in root.iter("testcase"):

        name = case.attrib["name"]

        if exclude_diagnostics and is_diagnostic(name):
            continue

        if case.find("error") is not None:

            status = "Error"

        elif case.find("failure") is not None:

            status = "Failed"

        elif case.find("skipped") is not None:

            status = "Skipped"

        else:

            status = "Passed"

        if name in outcomes:

            raise RuntimeError(
                f"Duplicate test name: {name}"
            )

        outcomes[name] = status

    if not outcomes:

        raise RuntimeError(
            f"No behavioral tests found: {path}"
        )

    if "time" in root.attrib:

        suite_time = float(root.attrib["time"])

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

            suite_time = None

    return outcomes, suite_time


# =============================================
# 5. MR01 historical package switching
# =============================================

def find_qdrant_package(snapshot):

    candidates = []

    for path in snapshot.rglob("pyproject.toml"):

        if path.parent.name == (
            "llama-index-vector-stores-qdrant"
        ):

            candidates.append(path.parent)

    if (snapshot / "pyproject.toml").is_file():

        text = (
            snapshot / "pyproject.toml"
        ).read_text(encoding="utf-8")

        if "llama-index-vector-stores-qdrant" in text:

            candidates.append(snapshot)

    candidates = sorted(set(candidates))

    return only_one(
        candidates,
        f"MR01 Qdrant package: {snapshot}",
    )


def switch_mr01_revision(
    python,
    folder,
    revision,
    logs,
):

    snapshot = (
        folder / "historical" / revision
    )

    package = find_qdrant_package(snapshot)

    print(
        f"Installing MR01 {revision}: {package}",
        flush=True,
    )

    result = run_command(
        [
            python,
            "-m",
            "pip",
            "install",
            "--no-deps",
            "--force-reinstall",
            "-e",
            package,
        ],
        cwd=folder,
        timeout=300,
    )

    log = logs / f"MR01_{revision}_install.txt"

    log.write_text(
        result.stdout,
        encoding="utf-8",
    )

    if result.returncode != 0:

        raise RuntimeError(
            f"MR01 installation failed: {log}"
        )

    return snapshot


# =============================================
# 6. Historical environment configuration
# =============================================

def prepare_environment(
    defect,
    revision,
    logs,
):

    config = EXPERIMENTS[defect]

    folder = MR_ROOT / config["folder"]

    if defect == "MR01":

        cwd = folder

        python = require_file(
            folder / ".venv_mr"
            / "Scripts" / "python.exe"
        )

        expected_root = switch_mr01_revision(
            python,
            folder,
            revision,
            logs,
        )

    elif defect == "MR05":

        cwd = folder / f"crewAI_{revision}"

        python = require_file(
            cwd / ".venv"
            / "Scripts" / "python.exe"
        )

        expected_root = cwd

    else:

        cwd = folder

        python = require_file(
            folder / f".venv_{revision}"
            / "Scripts" / "python.exe"
        )

        expected_root = folder / f".venv_{revision}"

    probe_code = (
        "import importlib, json, sys; "
        f"m=importlib.import_module("
        f"{config['module']!r}); "
        "print(json.dumps({"
        "'python': sys.executable, "
        "'version': sys.version, "
        "'module': m.__file__"
        "}))"
    )

    probe = run_command(
        [python, "-c", probe_code],
        cwd=cwd,
    )

    probe_log = (
        logs / f"{defect}_{revision}_environment.txt"
    )

    probe_log.write_text(
        probe.stdout,
        encoding="utf-8",
    )

    if probe.returncode != 0:

        raise RuntimeError(
            f"Import verification failed: {probe_log}"
        )

    info = json.loads(
        probe.stdout.strip().splitlines()[-1]
    )

    loaded = Path(info["module"]).resolve()

    valid = is_inside(
        loaded,
        expected_root,
    )

    # Allow revision-specific editable installations.
    if defect in ("MR02", "MR03", "MR04"):

        editable_root = folder / revision

        if editable_root.exists():

            valid = valid or is_inside(
                loaded,
                editable_root,
            )

    if not valid:

        raise RuntimeError(
            f"{defect} {revision}: unexpected import "
            f"path {loaded}. "
            f"Expected location: {expected_root}"
        )

    print(
        f"Verified {defect} {revision}: {loaded}",
        flush=True,
    )

    return python, cwd, info


# =============================================
# 7. Verify and locate test files
# =============================================

def prepare_test(
    defect,
    methodology,
    revision,
    cwd,
):

    config = EXPERIMENTS[defect]

    if methodology == "Conventional":

        archive = (
            BASELINE_ROOT / config["baseline"]
        )

        test_dir = cwd / "baseline_tests"

    else:

        archive = (
            IMPROVED_ROOT / config["improved"]
        )

        test_dir = (
            cwd / "improved_metamorphic_tests"
        )

    archived_test = only_one(
        archive.glob("*.py"),
        f"{archive.name} test file",
    )

    local_test = require_file(
        test_dir / archived_test.name
    )

    if sha256(local_test) != sha256(archived_test):

        raise RuntimeError(
            f"Test hash mismatch: {local_test}"
        )

    archived_xml = only_one(
        (
            path
            for path in archive.glob("*.xml")
            if revision in path.name.lower()
        ),
        f"{archive.name} {revision} XML",
    )

    expected, _ = parse_xml(archived_xml)

    if any(
        status not in ("Passed", "Failed")
        for status in expected.values()
    ):

        raise RuntimeError(
            f"Unexpected archived outcomes: "
            f"{archived_xml}"
        )

    return local_test, expected


# =============================================
# 8. Execute one benchmark repetition
# =============================================

def benchmark_once(
    defect,
    revision,
    methodology,
    repetition,
    phase,
    python,
    cwd,
    test,
    expected,
    logs,
):

    tag = (
        f"{defect}_{revision}_{methodology}"
        f"_{phase}_{repetition:02d}"
    )

    xml_path = logs / f"{tag}.xml"
    log_path = logs / f"{tag}.txt"

    diagnostic_filter = " and ".join(
        f"not {pattern}"
        for pattern in DIAGNOSTIC_PATTERNS
    )

    command = [
        python,
        "-m",
        "pytest",
        test,
        "-q",
        "-o", "addopts=",
        "--noconftest",
        "-k", diagnostic_filter,
        f"--junitxml={xml_path}",
    ]

    if defect in ("MR01", "MR02", "MR04"):

        command.extend([
            "-o",
            "asyncio_default_fixture_loop_scope=function",
        ])

    if defect == "MR05":

        command.append("--randomly-seed=42")

    start = time.perf_counter()

    result = run_command(
        command,
        cwd=cwd,
        timeout=120,
    )

    wall_time = time.perf_counter() - start

    log_path.write_text(
        result.stdout,
        encoding="utf-8",
    )

    if result.returncode not in (0, 1):

        raise RuntimeError(
            f"Unexpected pytest exit code "
            f"{result.returncode}: {log_path}"
        )

    actual, suite_time = parse_xml(
        require_file(xml_path),
        exclude_diagnostics=False,
    )

    expected_exit = (
        1 if "Failed" in expected.values()
        else 0
    )

    consistent = (
        actual == expected
        and result.returncode == expected_exit
    )

    row = {
        "Defect_ID": defect,
        "Framework": EXPERIMENTS[defect]["framework"],
        "Revision": revision,
        "Methodology": methodology,
        "Phase": phase,
        "Repetition": repetition,
        "Wall_Time_s": round(wall_time, 6),
        "Pytest_Suite_Time_s": (
            suite_time
            if suite_time is not None
            else ""
        ),
        "Behavioral_Tests": len(actual),
        "Passed": sum(
            status == "Passed"
            for status in actual.values()
        ),
        "Failed": sum(
            status == "Failed"
            for status in actual.values()
        ),
        "Errors": sum(
            status == "Error"
            for status in actual.values()
        ),
        "Skipped": sum(
            status == "Skipped"
            for status in actual.values()
        ),
        "Outcome_Consistent": consistent,
        "Exit_Code": result.returncode,
        "Log_File": log_path.name,
        "XML_File": xml_path.name,
    }

    print(
        f"{tag}: {wall_time:.3f}s | "
        f"consistent={consistent}",
        flush=True,
    )

    return row


# =============================================
# 9. Calculate descriptive statistics
# =============================================

def percentile(values, proportion):

    values = sorted(values)

    index = (
        len(values) - 1
    ) * proportion

    lower = math.floor(index)
    upper = math.ceil(index)

    if lower == upper:

        return values[lower]

    weight = index - lower

    return (
        values[lower] * (1 - weight)
        + values[upper] * weight
    )


def summarize(rows):

    groups = defaultdict(list)

    for row in rows:

        if row["Phase"] != "Measured":
            continue

        if not row["Outcome_Consistent"]:
            continue

        key = (
            row["Defect_ID"],
            row["Framework"],
            row["Revision"],
            row["Methodology"],
        )

        groups[key].append(row)

    summary = []

    for key, measurements in sorted(
        groups.items()
    ):

        defect, framework, revision, methodology = key

        wall = [
            row["Wall_Time_s"]
            for row in measurements
        ]

        suite = [
            float(row["Pytest_Suite_Time_s"])
            for row in measurements
            if row["Pytest_Suite_Time_s"] != ""
        ]

        summary.append({
            "Defect_ID": defect,
            "Framework": framework,
            "Revision": revision,
            "Methodology": methodology,
            "Repetitions": len(wall),
            "Mean_Wall_Time_s": round(
                statistics.mean(wall), 6
            ),
            "Median_Wall_Time_s": round(
                statistics.median(wall), 6
            ),
            "StdDev_Wall_Time_s": round(
                statistics.stdev(wall)
                if len(wall) > 1
                else 0,
                6,
            ),
            "Min_Wall_Time_s": min(wall),
            "Max_Wall_Time_s": max(wall),
            "P95_Wall_Time_s": round(
                percentile(wall, 0.95), 6
            ),
            "Median_Pytest_Suite_Time_s": (
                round(statistics.median(suite), 6)
                if suite else ""
            ),
        })

    return summary


def compare_runtime(summary):

    indexed = {
        (
            row["Defect_ID"],
            row["Revision"],
            row["Methodology"],
        ): row
        for row in summary
    }

    comparisons = []

    for defect in EXPERIMENTS:

        for revision in ("buggy", "fixed"):

            bl = indexed.get(
                (defect, revision, "Conventional")
            )

            mr = indexed.get(
                (defect, revision, "Improved")
            )

            if not bl or not mr:
                continue

            baseline = bl["Median_Wall_Time_s"]

            improved = mr["Median_Wall_Time_s"]

            comparisons.append({
                "Defect_ID": defect,
                "Revision": revision,
                "Baseline_Median_s": baseline,
                "Improved_Median_s": improved,
                "Baseline_Repetitions": bl["Repetitions"],
                "Improved_Repetitions": mr["Repetitions"],
                "Runtime_Reduction_pct": round(
                    (baseline - improved)
                    / baseline * 100,
                    2,
                ),
            })

    return comparisons


# =============================================
# 10. Main benchmark workflow
# =============================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--repetitions",
        type=int,
        default=10,
    )

    parser.add_argument(
        "--experiment",
        choices=["all", *EXPERIMENTS],
        default="all",
    )

    args = parser.parse_args()

    if args.repetitions < 1:

        parser.error(
            "--repetitions must be positive"
        )

    selected = (
        list(EXPERIMENTS)
        if args.experiment == "all"
        else [args.experiment]
    )

    session_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    session = (
        BASE_DIR / "results" / session_id
    )

    logs = (
        BASE_DIR / "raw_logs" / session_id
    )

    session.mkdir(
        parents=True,
        exist_ok=False,
    )

    logs.mkdir(
        parents=True,
        exist_ok=False,
    )

    metadata = {
        "Run_ID": session_id,
        "Platform": platform.platform(),
        "Controller_Python": sys.version,
        "Measured_Repetitions": args.repetitions,
        "Warmup_Repetitions": 1,
        "Experiments": selected,
        "Expected_Measured_Executions": (
            len(selected) * 4 * args.repetitions
        ),
        "Expected_Warmup_Executions": (
            len(selected) * 4
        ),
        "Completion_Status": "InProgress",
        "Environments": [],
    }

    manifest = session / "benchmark_metadata.json"

    rows = []

    try:

        for defect in selected:

            for revision in ("buggy", "fixed"):

                python, cwd, info = (
                    prepare_environment(
                        defect,
                        revision,
                        logs,
                    )
                )

                metadata["Environments"].append({
                    "Defect": defect,
                    "Revision": revision,
                    **info,
                })

                configurations = {}

                for methodology in (
                    "Conventional",
                    "Improved",
                ):

                    configurations[methodology] = (
                        prepare_test(
                            defect,
                            methodology,
                            revision,
                            cwd,
                        )
                    )

                for repetition in range(
                    args.repetitions + 1
                ):

                    phase = (
                        "Warmup"
                        if repetition == 0
                        else "Measured"
                    )

                    order = [
                        "Conventional",
                        "Improved",
                    ]

                    if repetition % 2 == 0:

                        order.reverse()

                    for methodology in order:

                        test, expected = (
                            configurations[methodology]
                        )

                        row = benchmark_once(
                            defect,
                            revision,
                            methodology,
                            repetition,
                            phase,
                            python,
                            cwd,
                            test,
                            expected,
                            logs,
                        )

                        rows.append(row)

                        write_csv(
                            session
                            / "runtime_measurements.csv",
                            rows,
                        )

                        if not row["Outcome_Consistent"]:

                            raise RuntimeError(
                                "Outcome differs from "
                                "archived evidence. "
                                "Inspect latest raw logs."
                            )

        metadata["Completion_Status"] = "Completed"

    except BaseException as exc:

        metadata["Completion_Status"] = "Incomplete"

        metadata["Error"] = str(exc)

        raise

    finally:

        manifest.write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8",
        )

        if rows:

            summary = summarize(rows)

            write_csv(
                session / "runtime_summary.csv",
                summary,
            )

            write_csv(
                session / "runtime_comparison.csv",
                compare_runtime(summary),
            )

        measured = [
            row for row in rows
            if row["Phase"] == "Measured"
        ]

        warmup = [
            row for row in rows
            if row["Phase"] == "Warmup"
        ]

        print("\n===== BENCHMARK STATUS =====")

        print(
            "Status:",
            metadata["Completion_Status"],
        )

        print(
            "Measured executions:",
            len(measured),
        )

        print(
            "Warm-up executions:",
            len(warmup),
        )

        print(
            "Outcome inconsistencies:",
            sum(
                not row["Outcome_Consistent"]
                for row in rows
            ),
        )

        print("Results:", session)
        print("Raw logs:", logs)


if __name__ == "__main__":
    main()

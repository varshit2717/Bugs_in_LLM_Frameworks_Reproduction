"""
Config A data collector for Microsoft Agent Framework PRs.

Goal:
  Collect merged pull requests from microsoft/agent-framework where the title contains "fix".

Output:
  - JSON dataset
  - CSV dataset
  - XLSX dataset with a Collection_Summary sheet and a PRs_Config_A sheet

Recommended:
  Set GITHUB_TOKEN as an environment variable before running to avoid low rate limits.
  PowerShell:
      $env:GITHUB_TOKEN="ghp_your_token_here"
  CMD:
      set GITHUB_TOKEN=ghp_your_token_here
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
except ImportError:
    Workbook = None  # type: ignore[assignment]


DEFAULT_OWNER = "microsoft"
DEFAULT_REPO = "agent-framework"
DEFAULT_CONFIG_ID = "Config_A_fix_in_merged_PR_title"
DEFAULT_KEYWORD = "fix"

COLUMNS = [
    "Dataset_Config",
    "Repository",
    "Search_Query",
    "Keyword",
    "PR_Number",
    "PR_Title",
    "PR_URL",
    "Author",
    "Created_At",
    "Updated_At",
    "Closed_At",
    "Merged_At",
    "State",
    "Labels",
    "Base_Ref",
    "Head_Ref",
    "Merge_Commit_SHA",
    "Commits",
    "Changed_Files",
    "Additions",
    "Deletions",
    "Body",
    # Empty columns for your later manual labeling step.
    "Final_Bug_Status",
    "Root_Cause",
    "Symptom",
    "Component",
    "Notes",
]


def github_headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "llm-framework-bug-study-config-a",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def github_get(url: str, headers: dict[str, str], params: dict[str, Any] | None = None, max_retries: int = 5) -> Any:
    """GET request with basic rate-limit and transient-error handling."""
    for attempt in range(1, max_retries + 1):
        response = requests.get(url, headers=headers, params=params, timeout=30)

        if response.status_code == 200:
            return response.json()

        remaining = response.headers.get("X-RateLimit-Remaining")
        reset = response.headers.get("X-RateLimit-Reset")
        if response.status_code in {403, 429}:
            if remaining == "0" and reset:
                wait_seconds = max(0, int(reset) - int(time.time())) + 5
                print(f"[rate limit] Sleeping {wait_seconds}s until GitHub rate limit resets...")
                time.sleep(wait_seconds)
                continue
            # Secondary rate limit or abuse detection. Back off gradually.
            wait_seconds = min(60, 10 * attempt)
            print(f"[secondary limit] HTTP {response.status_code}. Sleeping {wait_seconds}s...")
            time.sleep(wait_seconds)
            continue

        if response.status_code in {500, 502, 503, 504}:
            wait_seconds = min(60, 5 * attempt)
            print(f"[transient error] HTTP {response.status_code}. Sleeping {wait_seconds}s...")
            time.sleep(wait_seconds)
            continue

        raise RuntimeError(
            f"GitHub request failed: HTTP {response.status_code}\n"
            f"URL: {response.url}\n"
            f"Response: {response.text[:1000]}"
        )

    raise RuntimeError(f"GitHub request failed after {max_retries} retries: {url}")


def build_query(owner: str, repo: str, keyword: str, require_success: bool) -> str:
    # Config A baseline: keyword in merged PR titles.
    parts = [f"repo:{owner}/{repo}", "type:pr", "is:merged", f"{keyword} in:title"]
    if require_success:
        parts.append("status:success")
    return " ".join(parts)


def search_prs(query: str, headers: dict[str, str], sort: str, order: str) -> list[dict[str, Any]]:
    """Search merged PRs via GitHub Search API. Returns issue search items."""
    url = "https://api.github.com/search/issues"
    all_items: list[dict[str, Any]] = []
    seen_numbers: set[int] = set()

    # Search API gives up to 1000 results. For Config A this should normally be enough.
    for page in range(1, 11):
        params = {
            "q": query,
            "sort": sort,
            "order": order,
            "per_page": 100,
            "page": page,
        }
        data = github_get(url, headers, params=params)
        items = data.get("items", [])

        if page == 1:
            print(f"GitHub reported total_count = {data.get('total_count', 0)}")
            if data.get("total_count", 0) > 1000:
                print(
                    "WARNING: GitHub Search API returns only the first 1000 search results. "
                    "If this happens, split the query by merged date ranges."
                )

        if not items:
            break

        for item in items:
            number = int(item["number"])
            if number not in seen_numbers:
                all_items.append(item)
                seen_numbers.add(number)

        print(f"Collected search page {page}: {len(items)} items; total unique so far: {len(all_items)}")
        time.sleep(0.5)

        if len(items) < 100:
            break

    return all_items


def fetch_pull_request(owner: str, repo: str, number: int, headers: dict[str, str]) -> dict[str, Any]:
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{number}"
    return github_get(url, headers)


def labels_to_text(labels: list[dict[str, Any]]) -> str:
    return "; ".join(label.get("name", "") for label in labels if label.get("name"))


def build_row(
    search_item: dict[str, Any],
    pr_data: dict[str, Any],
    config_id: str,
    repo_full: str,
    query: str,
    keyword: str,
) -> dict[str, Any]:
    body = search_item.get("body") or ""
    labels = labels_to_text(search_item.get("labels", []))

    return {
        "Dataset_Config": config_id,
        "Repository": repo_full,
        "Search_Query": query,
        "Keyword": keyword,
        "PR_Number": search_item.get("number"),
        "PR_Title": search_item.get("title"),
        "PR_URL": search_item.get("html_url"),
        "Author": (search_item.get("user") or {}).get("login"),
        "Created_At": search_item.get("created_at"),
        "Updated_At": search_item.get("updated_at"),
        "Closed_At": search_item.get("closed_at"),
        "Merged_At": pr_data.get("merged_at"),
        "State": search_item.get("state"),
        "Labels": labels,
        "Base_Ref": (pr_data.get("base") or {}).get("ref"),
        "Head_Ref": (pr_data.get("head") or {}).get("ref"),
        "Merge_Commit_SHA": pr_data.get("merge_commit_sha"),
        "Commits": pr_data.get("commits"),
        "Changed_Files": pr_data.get("changed_files"),
        "Additions": pr_data.get("additions"),
        "Deletions": pr_data.get("deletions"),
        "Body": body,
        "Final_Bug_Status": "",
        "Root_Cause": "",
        "Symptom": "",
        "Component": "",
        "Notes": "",
    }


def write_json(path: Path, rows: list[dict[str, Any]]) -> None:
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

def sanitize_excel_value(value):
    """Remove characters that Excel/openpyxl cannot store."""

    if value is None:
        return ""

    if not isinstance(value, str):
        return value

    # Remove illegal XML/Excel control characters.
    cleaned = "".join(
        ch for ch in value
        if ch in "\t\n\r" or ord(ch) >= 32
    )

    # Excel allows a maximum of 32,767 characters per cell.
    if len(cleaned) > 32767:
        cleaned = cleaned[:32767]

    return cleaned


def write_xlsx(path: Path, rows: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    if Workbook is None:
        print("openpyxl is not installed, skipping XLSX output. Run: pip install openpyxl")
        return

    wb = Workbook()
    ws_summary = wb.active
    ws_summary.title = "Collection_Summary"

    header_fill = PatternFill(start_color="D9EAF7", end_color="D9EAF7", fill_type="solid")
    header_font = Font(bold=True)

    ws_summary.append(["Field", "Value"])
    for cell in ws_summary[1]:
        cell.fill = header_fill
        cell.font = header_font
    for key, value in summary.items():
        ws_summary.append([key, json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value])
    ws_summary.column_dimensions["A"].width = 28
    ws_summary.column_dimensions["B"].width = 120

    ws = wb.create_sheet("PRs_Config_A")
    ws.append(COLUMNS)
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in rows:
        ws.append([row.get(col, "") for col in COLUMNS])

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions

    width_by_col = {
        "A": 30, "B": 28, "C": 70, "D": 12, "E": 12, "F": 70,
        "G": 60, "H": 22, "I": 22, "J": 22, "K": 22, "L": 22,
        "M": 12, "N": 35, "O": 18, "P": 30, "Q": 45, "R": 10,
        "S": 14, "T": 10, "U": 10, "V": 100, "W": 20, "X": 24,
        "Y": 24, "Z": 24, "AA": 70,
    }
    for idx in range(1, len(COLUMNS) + 1):
        col_letter = get_column_letter(idx)
        ws.column_dimensions[col_letter].width = width_by_col.get(col_letter, 20)

    # Keep long PR bodies readable but not huge in Excel.
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    wb.save(path)


def write_readme(path: Path, summary: dict[str, Any]) -> None:
    readme = f"""# Microsoft Agent Framework Dataset - Config A

## Goal
Collect merged Microsoft Agent Framework pull requests whose titles contain `fix`.

## Repository
`{summary['repository']}`

## Query
```text
{summary['search_query']}
```

## Output files
- `{summary['json_file']}`
- `{summary['csv_file']}`
- `{summary['xlsx_file']}`

## Count
Collected PRs: **{summary['collected_pr_count']}**

## Notes
This is only the first baseline collection. The next step is manual filtering/labeling:
- Include only real bug-fix PRs.
- Exclude documentation-only, typo-only, formatting-only, dependency-only-without-bug-context, and purely refactor/cleanup PRs unless they clearly fix a bug.
- Fill `Final_Bug_Status`, `Root_Cause`, `Symptom`, `Component`, and `Notes`.
"""
    path.write_text(readme, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect Config A baseline PRs for Microsoft Agent Framework.")
    parser.add_argument("--owner", default=DEFAULT_OWNER)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--keyword", default=DEFAULT_KEYWORD)
    parser.add_argument("--out-dir", default="reproduction/microsoft_agent_framework/config_A_fix_title")
    parser.add_argument("--sort", default="created", choices=["created", "updated", "comments"])
    parser.add_argument("--order", default="desc", choices=["asc", "desc"])
    parser.add_argument("--require-success", action="store_true", help="Add status:success to the GitHub search query.")
    parser.add_argument("--strict-title-keyword", action="store_true", default=True, help="Locally keep only rows whose title contains keyword.")
    parser.add_argument("--no-strict-title-keyword", dest="strict_title_keyword", action="store_false")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    token = os.getenv("GITHUB_TOKEN")
    if not token:
        print("WARNING: GITHUB_TOKEN is not set. Unauthenticated GitHub API calls have low rate limits.")

    owner = args.owner
    repo = args.repo
    repo_full = f"{owner}/{repo}"
    config_id = DEFAULT_CONFIG_ID if args.keyword.lower() == "fix" else f"Config_A_{args.keyword}_in_merged_PR_title"
    query = build_query(owner, repo, args.keyword, args.require_success)

    headers = github_headers(token)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 80)
    print("Microsoft Agent Framework PR Collection")
    print(f"Repository : {repo_full}")
    print(f"Config     : {config_id}")
    print(f"Query      : {query}")
    print(f"Output dir : {out_dir}")
    print("=" * 80)

    search_items = search_prs(query, headers, args.sort, args.order)

    rows: list[dict[str, Any]] = []
    for idx, item in enumerate(search_items, start=1):
        number = int(item["number"])
        title = item.get("title") or ""
        if args.strict_title_keyword and args.keyword.lower() not in title.lower():
            continue

        print(f"[{idx}/{len(search_items)}] Fetching PR #{number}: {title[:80]}")
        pr_data = fetch_pull_request(owner, repo, number, headers)
        if not pr_data.get("merged_at"):
            # Extra safety even though query uses is:merged.
            continue
        rows.append(build_row(item, pr_data, config_id, repo_full, query, args.keyword))
        time.sleep(0.25)

    # Sort newest merged first; rows with missing merged date go last.
    rows.sort(key=lambda r: r.get("Merged_At") or "", reverse=True)

    json_path = out_dir / "microsoft_agent_framework_config_A_fix_title.json"
    csv_path = out_dir / "microsoft_agent_framework_config_A_fix_title.csv"
    xlsx_path = out_dir / "microsoft_agent_framework_config_A_fix_title.xlsx"
    summary_path = out_dir / "collection_summary.json"
    readme_path = out_dir / "README_config_A.md"

    summary = {
        "dataset_config": config_id,
        "repository": repo_full,
        "search_query": query,
        "keyword": args.keyword,
        "require_success": args.require_success,
        "strict_title_keyword": args.strict_title_keyword,
        "collected_pr_count": len(rows),
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "json_file": json_path.name,
        "csv_file": csv_path.name,
        "xlsx_file": xlsx_path.name,
    }

    write_json(json_path, rows)
    write_csv(csv_path, rows)
    write_xlsx(xlsx_path, rows, summary)
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    write_readme(readme_path, summary)

    print("\nDONE")
    print(f"Collected PRs: {len(rows)}")
    print(f"JSON : {json_path}")
    print(f"CSV  : {csv_path}")
    print(f"XLSX : {xlsx_path}")
    print(f"Summary: {summary_path}")
    print(f"README : {readme_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrupted by user.", file=sys.stderr)
        raise SystemExit(130)

"""Reproducible GitHub candidate retrieval and fixed-size blind-review sampling.

Run from the step5_cross_repo_validation folder:
    python collect_prs.py

The GitHub API is contacted at RUN TIME on the user's machine. Recommended:
    $env:GH_TOKEN = '<token-with-public-repo-read-access>'
No tokens are printed or written to the dataset.
"""
from __future__ import annotations

import calendar
import csv
import hashlib
import json
import os
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = Path(__file__).resolve().parent
DATA = BASE / 'data'
RAW = DATA / 'raw_queries'
REPOS = [('AutoGen', 'microsoft/autogen'), ('CrewAI', 'crewAIInc/crewAI')]
START_YEAR, START_MONTH = 2025, 1
END_YEAR, END_MONTH = 2026, 3
SAMPLE_SIZE_PER_REPO = 50
SEED = 42
PAGE_SIZE = 100

LABEL_COLUMNS = [
    'Blind_ID', 'Round', 'PR_Title', 'PR_URL', 'Bug_Status',
    'Root_Cause', 'Symptom', 'Component', 'Evidence_Notes'
]
MANIFEST_COLUMNS = [
    'Blind_ID', 'Round', 'Framework', 'Repository', 'PR_Number',
    'Title', 'Page_URL', 'Merged_At', 'Created_At',
    'GitHub_Query', 'Retrieved_UTC'
]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def dates_by_month():
    for y in range(START_YEAR, END_YEAR + 1):
        for m in range(1, 13):
            if (y, m) < (START_YEAR, START_MONTH) or (y, m) > (END_YEAR, END_MONTH):
                continue
            yield f'{y:04d}-{m:02d}-01', f'{y:04d}-{m:02d}-{calendar.monthrange(y,m)[1]:02d}'


def get_json(url: str) -> dict:
    token = os.getenv('GH_TOKEN') or os.getenv('GITHUB_TOKEN')
    headers = {'Accept': 'application/vnd.github+json',
               'User-Agent': 'llm-agent-framework-research-step5',
               'X-GitHub-Api-Version': '2022-11-28'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    for attempt in range(5):
        try:
            with urlopen(Request(url, headers=headers), timeout=35) as r:
                result = json.load(r)
                remaining = r.headers.get('X-RateLimit-Remaining')
                print(f'  status=200 rate_remaining={remaining}', flush=True)
                # Authenticated GitHub search typically has a tight/minute quota.
                time.sleep(2.2 if token else 6.5)
                return result
        except HTTPError as exc:
            body = exc.read(1500).decode('utf-8', errors='replace')
            if exc.code in (403, 429, 502, 503, 504) and attempt < 4:
                delay = max(10, min(80, int(exc.headers.get('Retry-After', '15'))))
                reset = exc.headers.get('X-RateLimit-Reset')
                if exc.code in (403, 429) and reset:
                    delay = max(delay, min(90, int(reset) - int(time.time()) + 2))
                print(f'  HTTP {exc.code}, retry in {delay}s: {body[:120]}')
                time.sleep(delay)
                continue
            raise RuntimeError(f'GitHub HTTP {exc.code}: {body}') from exc
        except (URLError, TimeoutError) as exc:
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError('GitHub API retries exhausted')


def collect_repo(repo_name: str, repo: str) -> list[dict]:
    collected: dict[int, dict] = {}
    for first, last in dates_by_month():
        q = f'repo:{repo} type:pr is:merged fix in:title merged:{first}..{last}'
        page = 1
        while True:
            params = urlencode({'q': q, 'per_page': PAGE_SIZE, 'page': page, 'sort': 'created', 'order': 'desc'})
            print(f'[{repo_name}] merged {first}..{last} page {page}', flush=True)
            response = get_json('https://api.github.com/search/issues?' + params)
            total = response.get('total_count', 0)
            if total > 1000:
                raise RuntimeError(f'GitHub search cap 1000 exceeded for {repo}, {first}..{last}; stop and record protocol deviation')
            if response.get('incomplete_results', False):
                raise RuntimeError(f'GitHub reports incomplete results for {repo}, {first}..{last}')
            items = response.get('items', [])
            (RAW / f'{repo_name}_{first}_{last}_page{page}.json').write_text(
                json.dumps({'query': q, 'total_count': total, 'response': response}, ensure_ascii=False, indent=2), encoding='utf-8')
            for item in items:
                number = item['number']
                if not item.get('pull_request') or not item.get('html_url'):
                    continue
                # Merged-date search is authoritative for selection. The index
                # does not guarantee merged_at is included in each issue result.
                merged_at = item.get('pull_request', {}).get('merged_at', '') or ''
                collected[number] = {
                    'Framework': repo_name, 'Repository': repo,
                    'PR_Number': number, 'Title': item.get('title', ''),
                    'Page_URL': item['html_url'],
                    'Merged_At': merged_at,
                    'Created_At': item.get('created_at', ''),
                    'GitHub_Query': q,
                    'Retrieved_UTC': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                }
            if len(items) < PAGE_SIZE or page * PAGE_SIZE >= total:
                break
            page += 1
    return sorted(collected.values(), key=lambda d: d['PR_Number'])


def main() -> None:
    DATA.mkdir(exist_ok=True)
    RAW.mkdir(exist_ok=True)
    outputs = [DATA / 'candidate_pool.csv', DATA / 'sample_manifest.csv',
               DATA / 'A1_assignments.csv', DATA / 'A2_assignments.csv']
    if any(p.exists() for p in outputs):
        sys.exit('STOP: This data folder contains an existing selection. Preserve the locked snapshot; do not overwrite it.')

    all_candidates = []
    chosen = []
    collected_counts = {}
    for i, (framework, repo) in enumerate(REPOS):
        repo_candidates = collect_repo(framework, repo)
        if not repo_candidates:
            raise RuntimeError(f'Zero candidates for {repo}; do not silently change date/keyword constraints')
        collected_counts[framework] = len(repo_candidates)
        all_candidates.extend(repo_candidates)
        rng = random.Random(SEED + i)
        selected = rng.sample(repo_candidates, min(SAMPLE_SIZE_PER_REPO, len(repo_candidates)))
        # Evenly spread each framework into 4 balanced review rounds.
        for j, pr in enumerate(selected):
            item = pr.copy()
            item['Round'] = f'Round{1 + (j % 4)}'
            chosen.append(item)

    random.Random(SEED + 911).shuffle(chosen)
    for i, item in enumerate(chosen, 1):
        item['Blind_ID'] = f'V{i:04d}'

    save_csv(DATA / 'candidate_pool.csv', MANIFEST_COLUMNS[2:11], all_candidates)
    save_csv(DATA / 'sample_manifest.csv', MANIFEST_COLUMNS, chosen)

    for name, seed in [('A1', SEED + 1001), ('A2', SEED + 2002)]:
        order = [r.copy() for r in chosen]
        random.Random(seed).shuffle(order)
        packet = []
        for r in order:
            packet.append({
                'Blind_ID': r['Blind_ID'], 'Round': r['Round'], 'PR_Title': r['Title'],
                'PR_URL': r['Page_URL'], 'Bug_Status': '', 'Root_Cause': '',
                'Symptom': '', 'Component': '', 'Evidence_Notes': ''
            })
        save_csv(DATA / f'{name}_assignments.csv', LABEL_COLUMNS, packet)

    receipt = {
        'protocol_version': '1.0', 'date_period': '2025-01-01..2026-03-31',
        'repos': dict(REPOS), 'query_keyword': 'fix in:title', 'seed': SEED,
        'requested_per_repo': SAMPLE_SIZE_PER_REPO,
        'retrieved_candidates': collected_counts,
        'selected_per_repo': {name: sum(x['Framework'] == name for x in chosen) for name, _ in REPOS},
        'created_utc': datetime.now(timezone.utc).isoformat(),
        'protocol_sha256': digest(BASE / 'FROZEN_PROTOCOL.md'),
        'taxonomy_sha256': digest(BASE / 'taxonomy.csv'),
        'pool_sha256': digest(DATA / 'candidate_pool.csv'),
        'manifest_sha256': digest(DATA / 'sample_manifest.csv'),
        'a1_packet_sha256_at_creation': digest(DATA / 'A1_assignments.csv'),
        'a2_packet_sha256_at_creation': digest(DATA / 'A2_assignments.csv'),
    }
    (DATA / 'collection_receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print('\nCOLLECTION LOCKED')
    print(json.dumps(receipt, indent=2))
    print('A1_assignments.csv and A2_assignments.csv must be labeled separately by two different people.')
    print('Do not disclose labels across raters until BOTH files are finalized.')


if __name__ == '__main__':
    main()

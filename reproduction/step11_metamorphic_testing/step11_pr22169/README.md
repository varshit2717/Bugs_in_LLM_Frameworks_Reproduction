# Step 11 — MR-01: LlamaIndex PR #22169

## Verified upstream defect

PR: https://github.com/run-llama/llama_index/pull/22169

Affected path:
`llama-index-integrations/vector_stores/llama-index-vector-stores-qdrant/llama_index/vector_stores/qdrant/base.py`

The upstream `aquery` expression was changed from:

```python
shard_key = self._generate_shard_key_selector(shard_identifier) if shard_identifier else None
```

to:

```python
shard_key = self._generate_shard_key_selector(shard_identifier) if shard_identifier is not None else None
```

Upstream also added `test_aquery_falsy_shard_identifier_not_dropped` to
`tests/test_vector_stores_qdrant.py` and updated package version 0.10.1 → 0.10.2.

**MR-01:** For an explicitly supplied shard identifier, including a falsy yet
valid value such as integer `0`, the asynchronous query must invoke the shard
selector with precisely that identifier. Supplying `None` intentionally skips
selection. This is a *shard-argument preservation* property, not a claim of
identical output values from synchronous and asynchronous search.

### Level 0: offline patch-expression sanity check (no dependencies)

```powershell
python -m unittest -v test_patch_expression_offline.py
```

The assertions reflect the actual PR diff but do **not** execute upstream library
code. Run this first to verify your Python environment.

### Level 1: actual historical source-expression experiment (Python + Git)

In a NEW empty directory outside your main Project-1 working tree:

```powershell
mkdir pr22169_source
cd pr22169_source
git init
git remote add origin https://github.com/run-llama/llama_index.git
git fetch --no-tags --filter=blob:none --depth=2 origin pull/22169/head
```

Then from the folder containing `run_source_mr.py`:

```powershell
python run_source_mr.py --repo "C:\path\to\pr22169_source"
```

This retrieves the actual `base.py` from the PR commit and its first parent,
extracts the `aquery` shard-key assignment via Python AST and executes **only
that expression** with a selector stub. It writes a CSV to
`results/pr22169_source_mr.csv`. The expected observed source-level difference is:

| Identifier | Buggy | Fixed |
|---|---|---|
| `0` | FAIL | PASS |
| `1` | PASS | PASS |
| `"shard-a"` | PASS | PASS |
| `None` | PASS | PASS |

This is closer to the true code than Level 0, but it still **does not run the
complete upstream `aquery` function**. The source-level experiment is not a
real-world integration result.

### Level 2: full library integration (optional, environment setup required)

Set up two separate Python environments for the first-parent and PR-head
revisions, or use one at a time after rebuilding the editable integration.
The Qdrant integration package folder is:

`llama-index-integrations/vector_stores/llama-index-vector-stores-qdrant`

Install the checked-out integration in editable mode, plus `pytest` and
`pytest-asyncio`. Use dependency versions compatible with each historical
revision, as specified by its `pyproject.toml`; do not mix versions between
revisions. Then run:

```powershell
python -m pytest -q test_pr22169_integration.py
```

The integration test uses an in-memory Qdrant client, no paid API. It expects
buggy `0` to fail and corrected `0` to pass; other cases should pass both.
If setup fails, record it as *environment failure*, not a detected bug.

### Evidence status

- GitHub changed-file list, `base.py` diff and upstream regression test: **verified**.
- Level 0 offline patch-fragment sanity test: **can run locally**.
- Level 1 full source-expression test: **requires fetching historical commit**.
- Level 2 complete integration test: **not executed in this package**.

Cite upstream PR and log actual SHAs, dependency versions, commands, observations,
and output CSVs in the final report. Do not claim full framework bug detection
based solely on Levels 0 or 1.

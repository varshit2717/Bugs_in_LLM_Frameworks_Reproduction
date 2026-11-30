# MR-04 – OpenAI Agents SDK PR #4365

## Scope and evidence

- Upstream PR: https://github.com/openai/openai-agents-python/pull/4365
- Buggy revision (parent): `863b96cfe99b5388910ff5b8cd85329003330132`
- Fixed revision (commit): `420f11120ac01b68ec433cae6df0bbee7b27dde9`
- Source: `src/agents/memory/openai_conversations_session.py`
- Defect: `get_items(limit=0)` forwarded a zero limit to `conversations.items.list`.
- Fix: return `[]` for an effective zero limit, **after** `_get_session_id()`.
- MR-04: reducing the effective history limit to zero must return no history, must not request a remote history page, and must retain session initialization.
- Scope: real historical session method with a simulated remote Conversations API. This is not a live service test.

## Setup (Windows PowerShell, Python 3.11)

Extract the starter ZIP into the `step11_openai_agents_pr4365` folder. In that folder:

```powershell
$study = (Get-Location).Path
mkdir history -ErrorAction SilentlyContinue
git -C history init
git -C history remote add origin https://github.com/openai/openai-agents-python.git
git -C history fetch --no-tags --filter=blob:none origin pull/4365/head
git -C history show --no-patch --oneline 863b96cf
git -C history show --no-patch --oneline 420f1112
```

If the buggy parent is unavailable, use `git -C history fetch --deepen=5 origin pull/4365/head` and retry.

Export and extract the historical snapshots:

```powershell
git -C history archive --format=zip -o "$study\buggy.zip" 863b96cf src pyproject.toml README.md
Expand-Archive "$study\buggy.zip" "$study\buggy" -Force
git -C history archive --format=zip -o "$study\fixed.zip" 420f1112 src pyproject.toml README.md
Expand-Archive "$study\fixed.zip" "$study\fixed" -Force
```

> The `pyproject.toml` uses Hatchling, and the source is under `src/agents`. Both snapshots must be installed from **their own** source directory.

Create separate venvs:

```powershell
py -3.11 -m venv .venv_buggy
py -3.11 -m venv .venv_fixed
& "$study\.venv_buggy\Scripts\python.exe" -m pip install pytest pytest-asyncio "$study\buggy"
& "$study\.venv_fixed\Scripts\python.exe" -m pip install pytest pytest-asyncio "$study\fixed"
& "$study\.venv_buggy\Scripts\python.exe" -m pip check
& "$study\.venv_fixed\Scripts\python.exe" -m pip check
```

Inspect the source difference and execute tests:

```powershell
Select-String -Path "$study\buggy\src\agents\memory\openai_conversations_session.py" -Pattern 'session_limit == 0'
Select-String -Path "$study\fixed\src\agents\memory\openai_conversations_session.py" -Pattern 'session_limit == 0'
mkdir results -ErrorAction SilentlyContinue
& "$study\.venv_buggy\Scripts\python.exe" -m pytest -v -s "$study\test_mr04_sessions.py" --junitxml="$study\results\mr04_buggy.xml"
& "$study\.venv_fixed\Scripts\python.exe" -m pytest -v -s "$study\test_mr04_sessions.py" --junitxml="$study\results\mr04_fixed.xml"
& "$study\.venv_buggy\Scripts\python.exe" -m pip freeze > "$study\dependencies_buggy.txt"
& "$study\.venv_fixed\Scripts\python.exe" -m pip freeze > "$study\dependencies_fixed.txt"
```

The buggy source should **not** contain the zero-guard; fixed source should contain it. We predict 3 MR failures + 2 control passes on buggy, and 5 passes on fixed. A failure due to import or environment is inconclusive; do not label as detected.

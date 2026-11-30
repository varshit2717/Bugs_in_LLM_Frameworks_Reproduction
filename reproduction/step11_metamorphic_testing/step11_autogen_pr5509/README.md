# MR-02 — AutoGen PR #5509: Tool-result correlation with empty IDs

**Upstream:** https://github.com/microsoft/autogen/pull/5509 (merged 2025-02-14).

Bug: when 2+ independent tool calls have empty IDs (`id=''`), the old
implementation correlated each tool result by `call_id` equality, so more than
one call could match the first result. The fix preserves `(call, result)` pairs.

**MR-02:** If independent tool requests with unique input payloads are permuted,
the summary of outputs must be permuted in the *same way* and retain the
correspondence between each request and its own output, even if tool-call IDs
are empty. The relation does NOT claim that the completion timing or any order
of dependent calls is interchangeable. Distinct deterministic tool outputs are
used, so the relationship can be checked without an LLM answer oracle.

**Verified GitHub revisions:**
- Buggy: first parent of first PR fix commit `492b106b19592462b189d7013d49ebface57936b`.
- Fixed: first PR fix commit `2db3f82de884655e9dcb5f024c46ffde2a437f9b`.
- The PR's final head includes an extra merge commit, so use the two SHAs above.

## Windows PowerShell — staged setup

Open PowerShell in your `step11_metamorphic_testing` folder. Keep MR-01's `.venv_mr`
untouched. Create separate environments for the two historical snapshots.

```powershell
$root = 'V:\Concordia\Fall 2026\PROJECT\Project-1\Bugs_in_LLM_Frameworks\reproduction\step11_metamorphic_testing'
$study = "$root\step11_autogen_pr5509"
New-Item -ItemType Directory -Force $study | Out-Null
# Copy test_mr02_autogen.py and this README.md into $study.
cd $study

git init autogen_history
cd autogen_history
git remote add origin https://github.com/microsoft/autogen.git
git fetch --no-tags --filter=blob:none origin 492b106b19592462b189d7013d49ebface57936b 2db3f82de884655e9dcb5f024c46ffde2a437f9b
# Verify both revisions are available before installing:
git show 492b106b:python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py | Select-String 'Tool call result not found'
git show 2db3f82:python/packages/autogen-agentchat/src/autogen_agentchat/agents/_assistant_agent.py | Select-String 'executed_calls_and_results'
```

### Extract the package sources

```powershell
cd "$study\autogen_history"
$subtree = 'python/packages'
# Exports these exact commits; no branch checkout or local edits are needed.
git archive --format=zip -o "$study\buggy.zip" 492b106b19592462b189d7013d49ebface57936b $subtree
git archive --format=zip -o "$study\fixed.zip" 2db3f82de884655e9dcb5f024c46ffde2a437f9b $subtree
Expand-Archive -Path "$study\buggy.zip" -DestinationPath "$study\buggy" -Force
Expand-Archive -Path "$study\fixed.zip" -DestinationPath "$study\fixed" -Force
```

### Install historical packages in two separate environments

Use the same Python 3.11 installation you used for MR-01. The following
installs versions consistent *within each historical snapshot*, but resolves
third-party dependencies at install time; record those versions afterward.

```powershell
cd $study
py -3.11 -m venv .venv_buggy
py -3.11 -m venv .venv_fixed

$versions = @('buggy', 'fixed')
foreach ($version in $versions) {
    $python = "$study\.venv_$version\Scripts\python.exe"
    $packages = "$study\$version\python\packages"
    & $python -m pip install --upgrade pip
    & $python -m pip install pytest pytest-asyncio
    & $python -m pip install "$packages\autogen-core" "$packages\autogen-agentchat" "$packages\autogen-ext"
    & $python -m pip freeze | Out-File -Encoding utf8 "$study\dependencies_$version.txt"
}
```

If pip reports package dependency conflicts or repository architecture changes,
stop and save the exact error. Do not install a newer package silently as a fix.

### Run the test

```powershell
New-Item -ItemType Directory -Force "$study\results" | Out-Null
& "$study\.venv_buggy\Scripts\python.exe" -m pytest -v -s "$study\test_mr02_autogen.py" --junitxml="$study\results\mr02_buggy.xml"
& "$study\.venv_fixed\Scripts\python.exe" -m pytest -v -s "$study\test_mr02_autogen.py" --junitxml="$study\results\mr02_fixed.xml"
```

Expected (unverified): buggy permutations fail with duplicated or mismatched
summary outputs; fixed permutations pass. `test_record_imported_autogen_modules`
should pass both and show where Python imported modules from. A failed import
is environment setup failure, not fault detection.

**Evidence needed:** terminal output, Git SHAs, imported source paths, dependency
freezes, both pytest XML files, and the tested transformation assumptions.

The selected case is closely related to the upstream added regression test
`test_run_with_parallel_tools_with_empty_call_ids`, but this MR also permutes
requests and tests preservation of request/output association.

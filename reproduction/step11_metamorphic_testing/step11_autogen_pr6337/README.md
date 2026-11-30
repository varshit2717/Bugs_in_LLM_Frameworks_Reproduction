# MR-03 — AutoGen PR #6337 (model-context configuration roundtrip)

**Bug and patch verified:** https://github.com/microsoft/autogen/pull/6337

The pre-fix `AssistantAgent._from_config` assigns `model_context=None`, discarding the explicitly serialized `model_context`. The patch replaces it with `ChatCompletionContext.load_component(config.model_context) if config.model_context else None`. An upstream test checks the equality of original and deserialized contexts.

## Research classification in your dataset

- Framework: AutoGen
- PR: #6337
- Root cause: R3 (Assignment Issue)
- Symptom: S2 (Incorrect Functionality)
- Component: AC (Agent Construction)

## Metamorphic relation and assumptions

**MR-03:** For a serializable context configuration, transforming `buffer_size` to another valid value and then serializing/deserializing the agent must preserve that context's type and settings. We use `BufferedChatCompletionContext(buffer_size=n)` with `n = 2, 5, 8` and compare component configuration representations.

This tests *configuration round-trip preservation*, not full chat conversation checkpoint/resume or persistence of in-memory message history. This is a deliberate narrowing to the actual PR behavior. No live LLM call, API key, or network service is needed for the tests. The default-context case is a control.

### Exact historical commits

- Buggy: `183dbb8dd169b3bf6bc311a5157cef2e10ce7d82` (parent of first code-fix commit)
- Fixed: `118317efb50544e36c6696a74199921d8922727b` (first code-fix commit)

These are a direct parent/child pair from the PR history, preferable to using the final merge commit and an unrelated parent. Both should be checked with `git show` and the exact source expression before evaluation.

## Windows PowerShell procedure

Run from your *existing* `reproduction\step11_metamorphic_testing` directory. Replace `<PROJECT_ROOT>` with your existing directory as shown below.

```powershell
$study = 'V:\Concordia\Fall 2026\PROJECT\Project-1\Bugs_in_LLM_Frameworks\reproduction\step11_metamorphic_testing\step11_autogen_pr6337'
New-Item -ItemType Directory -Force $study | Out-Null
cd $study
# Copy test_mr03_autogen.py and README.md from this package here.
git init autogen_history
git -C autogen_history remote add origin https://github.com/microsoft/autogen.git
git -C autogen_history fetch --no-tags --filter=blob:none origin pull/6337/head
git -C autogen_history show --no-patch --oneline 183dbb8d
git -C autogen_history show --no-patch --oneline 118317ef
```

If Git cannot locate `183dbb8d`, run `git -C autogen_history fetch --deepen=15 origin pull/6337/head` and retry.

```powershell
$packagePath = 'python/packages'
git -C autogen_history archive --format=zip -o "$study\buggy.zip" 183dbb8d $packagePath
Expand-Archive "$study\buggy.zip" "$study\buggy" -Force
git -C autogen_history archive --format=zip -o "$study\fixed.zip" 118317ef $packagePath
Expand-Archive "$study\fixed.zip" "$study\fixed" -Force

Select-String -Path "$study\buggy\python\packages\autogen-agentchat\src\autogen_agentchat\agents\_assistant_agent.py" -Pattern 'model_context=None' -SimpleMatch
Select-String -Path "$study\fixed\python\packages\autogen-agentchat\src\autogen_agentchat\agents\_assistant_agent.py" -Pattern 'model_context=ChatCompletionContext.load_component' -SimpleMatch
```

Each Select-String command should report a matching line. If either does not, stop and inspect the patch rather than label a run as buggy/fixed.

Create separate Python 3.11 environments; run each `python.exe` directly (no activation required). `autogen-ext` alone does not include replay-client extras by default; the installed historical replay module should be checked by the test imports.

```powershell
py -3.11 -m venv "$study\.venv_buggy"
py -3.11 -m venv "$study\.venv_fixed"
foreach ($version in @('buggy','fixed')) {
    $py = "$study\.venv_$version\Scripts\python.exe"
    $packages = "$study\$version\python\packages"
    & $py -m pip install pytest pytest-asyncio
    & $py -m pip install "$packages\autogen-core" "$packages\autogen-agentchat" "$packages\autogen-ext"
    & $py -m pip check
    & $py -m pip freeze | Out-File -Encoding utf8 "$study\dependencies_$version.txt"
}
```

Execute identical tests in both environments:

```powershell
New-Item -ItemType Directory -Force "$study\results" | Out-Null
& "$study\.venv_buggy\Scripts\python.exe" -m pytest -v -s "$study\test_mr03_autogen.py" --junitxml="$study\results\mr03_buggy.xml"
& "$study\.venv_fixed\Scripts\python.exe" -m pytest -v -s "$study\test_mr03_autogen.py" --junitxml="$study\results\mr03_fixed.xml"
```

Expected **if dependencies and historical APIs remain compatible**: three buffer-size tests FAIL in the buggy revision and PASS in the fixed revision; the default-context control and import-provenance test PASS in both. These outcomes **are unobserved predictions** until you run them. Preserve terminal logs, both XML reports, the commit hashes, source expressions, and dependency manifests.

If precondition or import errors arise, do not count them as fault detections; adjust the fixture only after checking the historical API and apply the same test changes to both versions.

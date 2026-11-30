# Step 5 — AutoGen and CrewAI external validation

This **add-on** belongs next to `reproduction/step2`, `reproduction/step3`, and `reproduction/step4_own_pr_analysis` in the existing repository. It never changes the older 205-PR dataset.

## 0. Read the freeze first

Read `FROZEN_PROTOCOL.md` and `taxonomy.csv`. This work **does not use a new 30% taxonomy-development pilot**: the 30% original pilot was used to *derive* categories; the external-validation taxonomy is already frozen. Here all sampled PRs are independent test cases. The four `Round` labels are purely workload batches.

> IMPORTANT: AutoGen's current README says it has been archived; the study uses the **same historical date window** for both repositories. The independent labelers must be different people to claim blind dual-review reliability.

## 1. Place the folder in your repository

```text
Bugs_in_LLM_Frameworks/
  reproduction/
    step2/
    step3/
    step4_own_pr_analysis/
    step5_cross_repo_validation/       <-- THIS FOLDER
      FROZEN_PROTOCOL.md
      taxonomy.csv
      collect_prs.py
      analyze_labels.py
      A1_Blind_Review_Template.xlsx
      A2_Blind_Review_Template.xlsx
      data/  (created by script)
```

## 2. Collect merged PRs (Windows 11 PowerShell)

From the repository root with your existing Python environment active:

```powershell
cd reproduction\step5_cross_repo_validation
$env:GH_TOKEN = 'YOUR_GITHUB_READ_TOKEN'   # recommended for API rate limits; never commit a token
python collect_prs.py
```

Do not copy a token into any script or text report. The code uses Python's standard library; no extra libraries required. Remove the environment variable after collection: `Remove-Item Env:\GH_TOKEN`.

The script queries **every calendar month**, checks for incomplete searches, handles GitHub's 1,000-result per-query cap, saves raw results, and creates:

- `data/candidate_pool.csv` — complete keyword-retrieved candidate pool.
- `data/sample_manifest.csv` — locked, pseudonymous seeded sample; contains framework identity and should **not** be shared with blind reviewers.
- `data/A1_assignments.csv`, `data/A2_assignments.csv` — separately shuffled reviewer packets; no framework label or predicted taxonomy field (the GitHub link necessarily exposes repository identity).
- `data/collection_receipt.json` — random seed, collection counts and SHA-256 fingerprints.

The collector deliberately refuses to overwrite a previous sample. This prevents accidental post-hoc resampling. It does **not** label PRs or assert that every retrieved `fix` PR is a real bug.

## 3. Perform independent labeling

Give A1 only `A1_assignments.csv` and codebook; give A2 only `A2_assignments.csv` and codebook. Use **one** of the two supplied Excel review templates if you prefer drop-down lists: paste the assignment CSV columns A–I into the corresponding template at **row 4**, without changing column order, then save a separate filled spreadsheet. For analysis, copy the completed `Bug_Status` through `Evidence_Notes` values from columns E–I of your Excel template **back into the same rows identified by `Blind_ID` in your original reviewer CSV**, and save that CSV as UTF-8. Do not simply export the whole template sheet as CSV: its title/instruction rows would interfere with the required CSV header.

Each reviewer independently assigns `Bug_Status` Include/Exclude, and for included cases *one* full taxonomy label in each field: `Root_Cause`, `Symptom`, `Component`. `Evidence_Notes` MUST document why, with a code-path/diff/issue reference. Never copy A1's answers to A2. Blank/Unsure fields must be resolved before proceeding.

## 4. Compare reviewers after both finish

```powershell
python analyze_labels.py check
```

This creates `data/reliability.json` and `data/adjudication.csv`. Reviewers may now discuss disagreements (ideally with an arbitrator). Keep the original A1 and A2 files unchanged; put agreed decisions into the `Final_*` columns, and put resolution rationale in `Final_Notes` for disagreements. **Do not** alter the original taxonomy.

## 5. Lock consensus and compare with your existing reproduction

From `reproduction/step5_cross_repo_validation`:

```powershell
python analyze_labels.py finalize --baseline "..\step3\analysis_data.csv"
```

Outputs (from **actual reviewer consensus only**): `analysis_data.csv`, `excluded_prs.csv`, `category_distributions.csv`, `cause_symptom_matrix.csv`, `baseline_comparison.csv`, and `final_validation_receipt.json`. The `analysis_data.csv` uses the same columns as your existing Step 3, so it can feed your earlier Step 4 plotting scripts in a separate folder without overwriting any original data.

Report κ separately for inclusion, root cause, symptom and component, always with denominators. Compare counts and within-framework percentages, never claim significance from raw differences. Explicitly disclose exclusions, partial blinding, AutoGen archival, and the PR-versus-bug-instance limitation.

## 6. Version control without spoiling the blind

Commit the **frozen protocol, scripts, and final anonymized outputs**, not any GitHub personal access token. Keep `data/A1_assignments.csv`, `data/A2_assignments.csv`, `data/adjudication.csv`, and raw PR reviewer notes private until the reviewers finish; ideally add a `.gitignore` entry for `step5_cross_repo_validation/data/` while annotation is in progress. A public URL containing a PR title is still identifying corpus material, so the study is not fully repository-blind.

# Task 12.1 — EV01–EV05 consolidation

From PowerShell in this directory, run:

```powershell
python -m pip install xlsxwriter matplotlib
python .\consolidate_ev_results.py
python .\generate_ev_figures.py
```

The CSVs contain recorded outcomes, not fresh test executions. Both scripts read the same CSV inputs independently. The workbook summary calculates counts from test-level results. The figures use provisional taxonomy labels; FM/UI means featured module / user interface. The generated workbook layout may differ slightly from the supplied workbook. Expected: 5 experiments, 20 test cases, 14 buggy failures, 6 buggy passes, 20 fixed passes, 0 fixed failures. One fail-to-pass test is not one independent bug.

Verification before reporting: fill EV-05 full revision hashes and EV-03 matching test SHA-256 after checking local worktrees. Confirm all historical commits, compare dependency freeze files, retain original logs, and finalize taxonomy separately. The sample is retrospective and deliberately selected, not blinded or representative. No claim of superiority over baseline tests is supported yet.

# MR01–MR05 reproducibility package

This repository package rebuilds the consolidated workbook and six comparison figures from editable, recorded research inputs.

## Contents

- `input_data/mr_experiments.csv`: five historical PRs, revision hashes, recorded test totals, taxonomy codes.
- `input_data/mr_test_evidence.csv`: 21 individual test observations (buggy/fixed PASS or FAIL).
- `input_data/mr_taxonomy_evidence.csv`: explanations and confidence for the manual taxonomy choices.
- `input_data/paper_taxonomy.csv`, `method_notes.csv`, `evidence_limitations.csv`: research context.
- `consolidate_mr_results.py`: validates test-level counts, creates the Excel workbook and derived dashboard using XlsxWriter.
- `generate_mr_figures.py`: **reads the generated Excel workbook**, then creates six charts.

## Installation (PowerShell, Python 3.11+)

```powershell
python -m pip install xlsxwriter matplotlib numpy
```

## Run from the package directory

```powershell
python .\consolidate_mr_results.py
python .\generate_mr_figures.py
```

Generated outputs:

- `metamorphic_testing_MR01_MR05_reproduced.xlsx`
- `comparison_figures/Fig_11_5_1_buggy_outcomes_by_MR.png`
- `comparison_figures/Fig_11_5_2_buggy_vs_fixed.png`
- `comparison_figures/Fig_11_5_3_framework_test_counts.png`
- `comparison_figures/Fig_11_5_4_root_causes.png`
- `comparison_figures/Fig_11_5_5_symptoms_provisional.png`
- `comparison_figures/Fig_11_5_6_components.png`

## Source and provenance

Inputs were exported from the MR01–MR05 consolidated research workbook prepared from the user's previously recorded experiment outcomes. **These scripts do not themselves execute the historical framework test suites.** They reproduce the *aggregation and visualization* of recorded outcomes. For end-to-end reproduction, keep pytest tests, buggy/fixed revision hashes, and captured logs with the research repository.

The workbook formulas recompute derived percentages from the primary test counts. Totals are cross-checked against each test-level observation and mismatches cause an error. Figure counts are computed from test-level observations and taxonomy labels.

**Taxonomy caution:** CrewAI MR05's primary symptom code S3 remains provisional; T2 and T3 also showed exception behavior. The figures count one primary symptom and root cause per historical PR; they do **not** claim prevalence across frameworks. The selected cases are not random samples. The exact visual styling of these recreated charts may differ from previously shared PNGs, but the data should agree.

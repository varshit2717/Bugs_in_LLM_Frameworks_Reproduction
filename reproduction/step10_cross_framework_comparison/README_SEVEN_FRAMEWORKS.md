# Seven-framework comparative analysis

Run from the `step10_cross_framework_comparison` folder:

```bash
python compare_seven_frameworks.py
```

The script reads the original `paper_reproduction/step4_own_pr_analysis/analysis_data.csv`
for LangChain, LlamaIndex and Haystack; `step6_individual_framework_analysis/results`
for AutoGen/CrewAI; and `step9_individual_framework_analysis/results` for Google ADK
and OpenAI Agents SDK. Dependencies: `pandas`, `matplotlib`.

The run verifies 324 included bugs across seven frameworks, preserving counts and
within-framework denominators. Data sources are the user's saved study datasets,
not the original paper's 1,026 bug records. `results_seven_frameworks/` contains
counts and percentages for R1-R9 and S1-S6, heatmaps, grouped charts, sample sizes,
and a keyword-filtered *candidate* PR review list (not a validated MR test set).

**Known threats:** LangChain n=2; heterogeneous sampling windows and filtering
protocols; all bug counts are conditioned on included PR samples. Do not treat
these as repository-wide bug rates. The 10 unresolved PRs from Google ADK and
OpenAI Agents SDK are outside the included sample and require transparent reporting.
The R5-heavy results are descriptive; no statistical significance is asserted.

Next: validate cross-framework coding comparability, add component-level mappings,
and execute real before/after tests on frozen upstream framework commits.

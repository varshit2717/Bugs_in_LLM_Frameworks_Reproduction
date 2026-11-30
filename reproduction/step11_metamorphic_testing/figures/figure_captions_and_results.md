# Task 11.3 — Figure captions and interpretation notes

**Source:** Consolidated MR-01 to MR-04 results and the Task 11.2 reviewed taxonomy classifications. These are selected historical bugs, not a representative sample. Test-case fractions are not population detection rates. Root cause, symptom, and component classifications describe historical defects; `FAIL` refers to a test assertion, not necessarily a runtime crash.

**Figure 11.1 — Test outcomes across historical revisions.** Stacked bars compare passing and failing cases on buggy versions with passes on fixed versions. Across four MRs, 10 of 17 cases fail on the buggy revisions and all 17 pass on the fixed versions. Seven buggy-revision cases are passing controls. Note: individual test-case counts are not independent bug instances.

**Figure 11.2 — Historical buggy-revision test outcomes by framework.** LlamaIndex: 1/3 failed (33.3%); AutoGen: 6/9 failed (66.7%); OpenAI Agents SDK: 3/5 failed (60.0%). Different case selection and unequal test totals prevent interpreting these as comparative framework-quality rankings.

**Figure 11.3 — Root-cause taxonomy coverage.** R5 Code Logic Issue is represented by 2 historical PRs; R3 Assignment Issue and R4 Parameter/Argument Issue by 1 PR each. Other root causes are not tested in this set. These counts are not prevalence estimates.

**Figure 11.4 — Structural-component coverage.** Agent Construction (AC) includes 2 cases, while Data Preprocessing (DP) and Featured Modules (FM) include 1 each; Core Schema (CS) has none. Classifications are based on the paper's architectural abstraction.

**Figure 11.5 — Root-cause by symptom coverage.** All four selected historical PRs map to S2 Incorrect Functionality: R3→S2 (1), R4→S2 (1), R5→S2 (2). Empty cells represent untested combinations, **not evidence of zero defects in frameworks**. R3 versus R5 for MR-03 and R4 versus R5 for MR-04 involve interpretation and should be disclosed.

**Figure 11.6 — Per-case taxonomy mapping and observed failures.** Compact reference for the four historical pull requests. Note that MR-04 uses a mocked API; a live service could manifest an API error, which has not been demonstrated by the experiment.

## Suggested results paragraph

We evaluated four metamorphic relations against four selected historical pull requests spanning LlamaIndex, AutoGen, and the OpenAI Agents SDK. Across 17 test cases, 10 failed on the historical buggy revisions and all 17 passed on the corresponding fixed revisions. The four bugs were classified under three root-cause categories (R3, R4, R5) and one observed symptom category (S2), spanning three structural components (DP, AC, FM). These findings demonstrate fix-sensitive detection for the selected regression scenarios and extend the original bug characterization taxonomy with executable behavioral checks. Because the evaluation is small, purposively sampled, and often uses mocks rather than full live systems, it does not estimate effectiveness across all bugs or frameworks.

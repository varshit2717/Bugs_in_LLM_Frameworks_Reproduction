# Step 8 — Methodology Improvement Proposals and Evidence Assessment

**Project:** Reproduction and extension of *A Characterization Study of Bugs in LLM Agent Workflow Orchestration Frameworks* (ASE 2025)  
**Status:** Evidence synthesis and proposed future validation; **not** a new holdout evaluation.  
**Evidence inspected:** archived `Project-1.zip` (Microsoft Agent Framework Config A–D scripts, collection summaries, threshold workbooks, frozen Config D v3 outputs), `Step7_Architecture_Classification_Audit_COMPLETED.xlsx`, `taxonomy_generalization_assessment.md`, and the original paper.

## 1. Objective and separation of research stages

The original paper characterized 1,026 bug instances from LangChain, LlamaIndex, and Haystack with nine root-cause labels (R1–R9), six symptoms (S1–S6), and four structural components (DP/CS/AC/FM). The local reproduction generated 205 included PR-level records. An independent cross-repository collection identified 512 keyword-matched merged PR candidates (206 AutoGen and 306 CrewAI), sampled 50 per repository, and retained 64 included PRs (34 AutoGen, 30 CrewAI), plus 33 exclusions and three unresolved records. These **are not the Microsoft Agent Framework Config A–D development data** and were not used in the D v3 evaluation reported below.

The improvement track addresses two distinct methodological problems:
1. **Candidate collection and bug screening** — how to retrieve more potential bug PRs without excessive false positives (Configs A–D, Microsoft Agent Framework).
2. **Taxonomy transferability and classification uncertainty** — whether root causes, symptoms, and components can be applied to different agent frameworks (AutoGen/CrewAI Step 7 audit).

Do **not** imply that better retrieval F1 automatically improves R1–R9/S1–S6/component labeling accuracy. Those are different prediction tasks and need separate validation.

## 2. Empirical results from the saved experiment artifacts

### 2.1 Config A vs Config B — retrieval coverage

From `microsoft_agent_framework/config_B_multi_keyword_title/collection_summary.json`:

| Retrieval condition | Method | Unique PR candidates |
|---|---|---:|
| Config A | `fix` in merged PR title | 708 |
| Config B | `fix`, `bug`, `error`, `crash` in merged PR title | 762 |
| Increment over A | B candidates not present in A | 56 |

The JSON's *individual* keyword hit counts (733 `fix`, 39 `bug`, 46 `error`, 6 `crash`) overlap and should not be summed. The count for Config A differs from the 733 single `fix` search count reported in B's collection summary; maintain the original extraction snapshots and collection cutoffs rather than silently treating the numbers as identical sampling frames. **More candidates is a retrieval-coverage increase, not demonstrated improvement in precision, recall, or confirmed bug yield** without verified labels for additional PRs.

### 2.2 Config C — evidence scoring and threshold trade-off

From `threshold_validation/threshold_metrics.xlsx`, measured on the **reviewed development cohort of 241 PRs**:

| Config C threshold | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 153 | 59 | 13 | 16 | 72.17% | 92.17% | 80.95% | 70.12% |
| 2 | 135 | 38 | 31 | 37 | 78.03% | 81.33% | 79.65% | 71.37% |
| 3 | 75 | 6 | 91 | 69 | 92.59% | 45.18% | 60.73% | 59.75% |

A higher threshold substantially reduces FPs but misses more genuine bugs. Threshold 1 has the best observed **F1** among these three on the reviewed set; threshold 2 has the best observed **accuracy**. Which threshold is preferable depends on the screening objective and the costs of false positives versus missed bugs. No threshold is universal.

**Important cohort caveat:** `matched_only_threshold_metrics.xlsx` evaluates 237 PRs and produces different FN/TN values; use the fixed, same **241-PR** cohort for all Config C/D comparison figures. Four reviewed PRs were not part of the original Config C scored corpus and are noted in the experiment reports.

### 2.3 Config D development iterations and frozen v3 comparison

From the archived `config_D_v3_package/config_D_v3_results_final/three_way_report.md` and `frozen_v3/three_way_summary.json` (same 241 previously reviewed development PRs):

| Screening configuration | Threshold | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Config C | 1 | 153 | 59 | 13 | 16 | 72.17% | 92.17% | 80.95% | 70.12% |
| Config D v2 | 2 | 165 | 59 | 1 | 16 | 73.66% | 99.40% | 84.62% | 75.10% |
| Config D v3 | 2 | 165 | 33 | 1 | 42 | 83.33% | 99.40% | 90.66% | 85.89% |

Within this **development cohort** and with its reviewed labels, D v3 improved F1 by **6.04 percentage points** over D v2 and **9.71 points** over C. D v3 suppressed 26 v2-positive predictions identified as independently verified maintenance-only changes (docs/examples/tests-only scope) and recorded 26 fewer false positives, with no additional false negatives **in this dataset**. The v3 result is a **post-tuning, in-sample comparison**. It does **not** demonstrate cross-repository generalization.

The saved report also records an exploratory development-set paired bootstrap 95% interval for ΔF1 (v3 minus v2) of `[0.038807, 0.084436]` and an exact McNemar p-value of `3e-08`. Because the method was refined after development error inspection, these must **not** be presented as confirmatory holdout significance evidence.

The frozen v3 package contains input hashes, source hashes, a Git commit record, code, requirements, PR-level predictions, and review artifacts. Preserve these frozen files unchanged.

### 2.4 Error pattern and handling limitations

- A broad keyword query retrieves non-bug changes such as documentation, tests-only, refactors, and maintenance updates; their count and impact depend on the labeling ground truth.
- Evidence-scoring thresholds trade off recall and precision. At Config C threshold 3, recall fell to 45.18% even as precision rose to 92.59%.
- D v3's improvement was produced by a **conservative evidence gate** applied only when *complete file scope* could be verified independently. The protocol should not reject mixed-purpose, unknown-scope, or verified production bug fixes simply because documentation or tests were touched.
- File-scope review must not be created using knowledge that a PR was previously an FP/FN; that would introduce label leakage. Document who inspected file scope, when, with which evidence, and whether the review was blind to ground truth.

## 3. Cross-repository taxonomy audit (separate from screening performance)

From `Step7_Architecture_Classification_Audit_COMPLETED.xlsx` (64 included AutoGen/CrewAI PRs):

| Frozen component support decision | PRs | Percent |
|---|---:|---:|
| Supported | 55 | 85.9% |
| Not supported | 8 | 12.5% |
| Insufficient evidence | 1 | 1.6% |

Six disputed cases suggest various **infrastructure-related** component boundaries (distributed runtime and transport, platform/runtime, observability, packaging/dependencies). Two suggest FM over AC; one additional record has multi-component uncertainty. The exploratory `INF` proposal is **not** a validated category, and these support judgments come from an **AI-assisted single-reviewer audit** rather than independent label accuracy testing.

The frozen 64-PR component distribution is DP 2, CS 14, AC 27, FM 21; the original paper's AC frequency is 100/1,026 (9.7%). Withholding seven not-fully-supported AC assignments leaves 20/64 (31.3%) in a sensitivity calculation, **not** a new reclassified dataset. Architecture is a plausible explanation for differences, but it is not established as the cause; selection bias and subjective mapping remain plausible.

The new validation includes three unresolved PRs (V0064, V0067, V0089) outside the 64 included sample. Label-reliability comparisons across the two passes are **intra-rater test–retest**, not independent inter-rater reliability; one PR had previous suggested-label exposure. Those limitations should accompany any claim about taxonomy fit.

## 4. Proposed method improvements

| ID | Proposed improvement | Evidence motivating proposal | How to test it prospectively |
|---|---|---|---|
| M1 | **Broaden candidate collection with deduplicated multi-keyword queries**, recording per-query and incremental counts | Config B retrieved 56 PR candidates not in A | New, disjoint date/repository sample; verify incremental *bug yield* as well as precision/recall against screened sample |
| M2 | **Pre-register evidence features and threshold selection** aligned to false-negative vs review-cost priorities | C thresholds show major precision/recall trade-off | Choose metric and threshold on development data only; freeze before untouched holdout |
| M3 | **Use conservative full-file maintenance-scope exclusion**, with explicit exceptions for mixed changes | D v3 reduced 26 FP on development cohort with unchanged FN | On holdout, compare C vs v2 vs v3 under the same reviewed labels and blind independent file-scope evidence |
| M4 | **Introduce confidence and evidence provenance**, with mandatory explicit `Insufficient evidence` / `Multi-component` flags | 3 unresolved PRs and one ambiguous architectural mapping | Measure category-specific disagreement, abstention rates, audit time, and class coverage on new PRs |
| M5 | **Experiment with versioned infrastructure component `INF`**, but do not overwrite original AC/FM labels | Six boundary-case suggestions in Step 7 audit | Write codebook rules and counterexamples; dual-blind compare v1 and v2 on new PRs |
| M6 | **Add structured root cause / symptom / component decision trees** (especially R4 vs R5, S1 vs S2/S3, AC vs FM/INF) | Symptom disagreement was larger than cause disagreement in the two-pass validation; architecture audit found boundary problems | Measure κ and abstention separately per dimension in new independent review, without adapting rules mid-test |
| M7 | **Separate bug-instance counting from PR selection** | Paper counts distinct bug instances, new work uses one primary bug per PR | Predeclare instance-splitting/exclusion; dual-audit multi-fix PRs; publish both PR and distinct-bug denominators |

These are **proposals**. The existing dataset does not prove they increase accuracy, reliability, or cross-framework generalization.

## 5. Next experimental milestone — prospective generalization test

**Purpose:** Evaluate whether frozen Config D v3 screening rules, and separately a candidate `INF` taxonomy revision, work outside the Microsoft Agent Framework development PRs.

1. **Freeze before new labeling:** archive code and hash, threshold 2 for D v3, exact feature definitions, inclusion/exclusion rules, base codebook, evaluation metric, sample window, and source PR IDs.
2. **Select a new disjoint sample** of merged PRs from explicitly named repositories and date ranges, preserving both `fix` and supplemental-keyword retrieval channels. Use fixed random seeds and record query provenance. Existing 100 AutoGen/CrewAI records should **not** automatically be called a pristine holdout if their PR evidence or labels influenced design decisions; an untouched additional sample is preferable.
3. **Collect features without label leakage:** compute scores and complete-file maintenance scope from PR evidence before the reviewer sees model predictions or ground truth. Missing evidence is `Unknown`, not a negative by default.
4. **Obtain trustworthy ground truth:** ideally two independent human labelers blinded to screening outputs; if unavailable, explicitly report one reviewer and test–retest limitations. Preserve disagreements and uncertain cases.
5. **Evaluate the candidate selector:** C vs D v2 vs frozen D v3 on the same held-out PR universe. Publish per-repository confusion matrices, precision, recall, F1, false-positive/false-negative cases, exclusion rates and interval estimates. Keep threshold fixed.
6. **Evaluate taxonomy separately:** on included genuine bugs, blind-code frozen DP/CS/AC/FM and proposed v2 with INF using a pre-written codebook. Report inter-rater reliability, ambiguity/abstention, error analysis, and the effect on distributions. Do not judge taxonomy fit using retrieval F1.
7. **State decision rules before inspection:** define what constitutes practical improvement (e.g., fewer FP at recall no worse than C by more than a predeclared margin); do not change pass criteria once results are known.

**Do not silently treat all previously labeled AutoGen/CrewAI PRs as newly blind to their own prior adjudication.** If re-used, call that analysis retrospective/exploratory.

## 6. Threats to validity and reporting boundaries

- **Selection / external validity:** keywords, merge-date windows, framework age/maintenance status, and differences between ecosystems affect which PRs enter the dataset.
- **Ground-truth quality:** one reviewer, AI assistance, PR titles/body versus actual runtime reproduction, and incomplete issue discussions can introduce bias.
- **Development-set reuse:** the reported v3 advantage is derived from a cohort inspected during method refinement; bootstrap and McNemar results remain exploratory.
- **Construct validity:** a PR may repair several bugs; infrastructure is a structural component proposal, not the same thing as the root-cause code R2 Incompatibility.
- **Data leakage:** checking target labels while deciding what files count as maintenance-only would inflate reported v3 improvement.
- **Comparability:** selecting 50 PRs per new repo differs from the paper's 1,026 distinct bug instances and may not support population-level percentages.

## 7. Source records and reproducibility paths

Paths below are relative to `Bugs_in_LLM_Frameworks/reproduction/microsoft_agent_framework/` in the uploaded archived project ZIP:

- `config_B_multi_keyword_title/collection_summary.json` — Config A/B candidate counts.
- `threshold_validation/threshold_metrics.xlsx` — Config C full reviewed-cohort threshold trade-offs.
- `threshold_validation/matched_only_threshold_metrics.xlsx` — distinct 237-PR matched-only sensitivity output.
- `config_D_implementation/config_D_v2_results/config_D_v2_scoring_summary.json` — v2 development performance.
- `config_D_v3_package/config_D_v3_results_final/three_way_report.md` — final C/v2/v3 development comparison.
- `config_D_v3_package/frozen_v3/three_way_summary.json` and `file_hashes.csv` — frozen v3 metrics and reproducibility.
- `Step7_Architecture_Classification_Audit_COMPLETED.xlsx` — evidence assessment of 64 PR component classifications.
- `taxonomy_generalization_assessment.md` — classification generalization and limits.
- Xue et al., *A Characterization Study of Bugs in LLM Agent Workflow Orchestration Frameworks*, ASE 2025, DOI: 10.1109/ASE63991.2025.00278.

## 8. Thesis-ready conclusion

The improvement experiments suggest that evidence-enriched, conservatively scoped screening can reduce non-bug PR false positives without sacrificing observed recall on the reviewed Microsoft Agent Framework development cohort: Config D v3 achieved 90.66% F1 versus 80.95% for Config C. Separately, the AutoGen/CrewAI audit found substantial but incomplete support for transferring the original four-component taxonomy, with six infrastructure-related boundary cases suggesting a candidate extension. Neither finding yet establishes out-of-sample improvement. The next scientifically defensible milestone is a **frozen, independently labeled prospective cross-repository evaluation** of screening performance, plus a **separate** test of any revised taxonomy.

# Step 5 — Frozen Cross-Repository Validation Protocol

**Study:** Extension of *A Characterization Study of Bugs in LLM Agent Workflow Orchestration Frameworks* (ASE 2025)  
**Protocol version:** 1.0 | **Locked on:** 2026-10-25 (before validation-label inspection)  
**Original reproduction:** https://github.com/varshit2717/Bugs_in_LLM_Frameworks_Reproduction  
**Target repositories:** `microsoft/autogen` and `crewAIInc/crewAI`  
**Original paper DOI:** 10.1109/ASE63991.2025.00278

## Hypotheses and objectives

- **RQ1:** Are the nine original root-cause labels applicable to independent frameworks? Compare R1–R9 frequencies within each validation repository and with the frozen earlier 205-instance dataset.
- **RQ2:** Do the six original symptoms and four architectural components describe the new data? Compare normalized distributions.
- **RQ3:** Is the association of root causes and symptoms qualitatively consistent with the original study? Produce 9x6 cause–symptom count matrices.
- **RQ4:** Which framework-specific deviations, coverage gaps, and quality-assurance implications appear? Report observations rather than invent categories from the holdout.

## Frozen retrieval and sample selection

- **Repositories:** the upstream public repositories above; no forks, issues, draft/open/unmerged PRs, or PRs in downstream applications.
- **Merge-date period (inclusive):** `2025-01-01` through `2026-03-31` (GitHub UTC merged-date search). AutoGen's README currently states the repository has been archived; this common historical window avoids a sparse contemporary AutoGen sample.
- **Primary GitHub query for each calendar month and repository:** `repo:OWNER/REPO type:pr is:merged fix in:title merged:YYYY-MM-DD..YYYY-MM-DD`. This matches the `fix in:title` keyword strategy used in the earlier reproduction; it is **candidate retrieval**, not a claim that the result is a bug.
- **Sampling frame:** union of every query result (paginated, de-duplicated on `repository + PR number`) in the period. Record original source URL, ID, title, query/window, and metadata; keep original raw JSON.
- **Sample:** fixed **50 candidate PRs per repository**, drawn by uniform seeded random sampling without replacement from all retrieved candidates. Seed: **42**. If fewer than 50 are available, use all and record the shortfall. Never refill/replace excluded or difficult PRs. Two repositories are sampled independently.
- **Order:** randomized, assigned pseudonymous IDs and four workflow batches; rounds are for annotation workload only, not taxonomy development.
- **No post-hoc choices:** do not widen dates, change keywords, choose more convenient PRs, recode labels or adjust exclusion rules after reading validation outcomes. Deviations must be explicitly logged and reported separately, not mixed into the primary validation.

## Manual inclusion / exclusion (applied independently by both raters)

**Include** only a merged PR that fixes a concrete defect in framework-owned runtime/code/configuration, with evidence from PR body, code diff, tests, linked issue, and/or developer discussion sufficient for consistent assignment of *one* primary root cause, symptom, and architectural component.

**Exclude** a documentation-only, typo-in-documentation-only, nonbug refactor, feature-only, formatting-only, test-only without a demonstrable product defect, dependency upgrade without an evidenced defect, duplicate record, or PR with inseparable multiple independent bugs / insufficient evidence for dependable categorization. Do **not** infer that every `fix` title qualifies. Use **Unsure** during review if necessary; all Unsure records must be resolved to Include/Exclude before agreement analysis or final analysis.

**Unit of analysis:** one classifiable, primary fixed bug instance per eligible PR. Do not double-count multiple related changes in one PR. Multi-bug PRs that cannot be separated reliably are excluded and counted transparently. This preserves comparability with the earlier PR-level reproduction; it is not an attempt to retrospectively reconstruct every distinct bug instance from the original publication.

## Frozen taxonomy (NO new categories)

| Kind | Code | Description |
| --- | --- | --- |
| Root cause | R1 API Misuse | Wrong/missing/redundant API calls or incorrect API use |
| Root cause | R2 Incompatibility | Version or functional incompatibility between dependencies/modules |
| Root cause | R3 Assignment Issue | Missing/wrong initialization, assignment, type, or value |
| Root cause | R4 Parameter/Argument Issue | Missing/invalid/conflicting arguments or parameters |
| Root cause | R5 Code Logic Issue | Wrong logic, branches, algorithms, sequencing, or workflow |
| Root cause | R6 Import Error | Wrong/missing/redundant imports |
| Root cause | R7 Typo | Typographic errors in source names, identifiers, or syntax |
| Root cause | R8 Incorrect Exception Handling | Missing/incorrect catch, propagation, or error handling |
| Root cause | R9 Incorrect Numerical Computation | Arithmetic, precision, or rounding error |
| Symptom | S1 Crash | Execution exception or termination |
| Symptom | S2 Incorrect Functionality | Completes or runs but behaves incorrectly |
| Symptom | S3 Unexpected Output | Unanticipated generated/returned output without a well-defined functional failure |
| Symptom | S4 Hang | Stalled/nonprogressing execution without termination |
| Symptom | S5 External Connection Failure | Service/provider/dependency connection or communication failure |
| Symptom | S6 Unidentified | Specific user-visible manifestation cannot be determined from sufficient bug evidence |
| Component | DP Data Preprocessing | Loaders, embedding, retrieval, indexing, preprocessing |
| Component | CS Core Schema | Prompt templates, chat/model interface, output parser |
| Component | AC Agent Construction | Agent setup, tool orchestration, workflow/control paths |
| Component | FM Featured Module | Other framework-specific specialized modules |

**Classification conventions:** Code the primary *fix mechanism* (root cause), primary *reported runtime manifestation* (symptom), and primary *affected architectural component*. If several symptoms are mentioned, select the symptom most directly fixed and record the alternatives in notes. R1 concerns which API call/how an API is used; R4 concerns arguments supplied to the correct operation. R3 concerns wrong storage/assignment/initialization; R5 concerns control or computation logic. S5 takes precedence over S1 when the incident is specifically failure to communicate with external services; mere occurrence of an exception does not by itself establish S5. S3 is not a synonym for any wrong deterministic result: use S2 if the failure is a clear functional requirement violation. If genuinely irreducible, mark Exclude and document the reason. These conventions are fixed before labeling and are not new taxonomy categories.

## Independent blind review

- **A1** and **A2** receive *separate* CSV packets. Each labels *all* sampled PRs independently and without viewing the other rater's outputs, historical root-cause proportions, or the study hypotheses' expected direction.
- Raters must read PR title **and** body, relevant changed code/tests, linked issue(s), and any useful discussions before an Include classification. Title-only decisions are invalid.
- The `PR_URL` exposes the upstream repository: therefore this is **blind to the other annotator's labels and to prior outcome distributions, not fully blind to repository identity**. Do not claim stronger blinding.
- Neither rater is given suggested taxonomy labels or auto-classified examples from the new sample.
- Both packets must be **complete** before the agreement check runs; no category tuning while labeling.
- A disagreement report is generated only when both raters finish. Agreement measured as unweighted **Cohen's κ separately for inclusion status (all sampled PRs), root cause, symptom, and component (PRs both marked Include)**, reporting denominators and raw agreement. Report κ as undefined if no variance/data.
- Then resolve conflicts by discussion with an optional independent arbitrator. Record every final label, inclusion decision, rationale, and any unresolved item; do not change either original rater file. If a genuine second independent annotator is unavailable, report **single-annotator exploratory labeling** and **do not compute or claim inter-rater reliability**.

## Predeclared interpretation and limitations

- **Descriptive comparison:** report counts and percentages with each repository's own eligible denominator. Report the number of candidate PRs, exclusion reasons, and selected/included Ns. Do not pool raw percentages without showing the imbalanced denominators.
- For each root cause and symptom, compare the validation groups with the earlier 205-instance independent reproduction and optionally with the published 1,026-instance benchmark. These benchmarks are NOT the same sampling frame; analyze differences descriptively.
- **Exploratory difference flag:** absolute difference >= **10 percentage points** for any category relative to earlier independent-reproduction baseline. A flag is not a significance test or proof that methodology does/doesn't generalize.
- **Review-quality checkpoint:** κ >= **0.60** may be described as a *proposed operational* moderate-agreement target (not a threshold used in the original paper and NOT a reason to modify the frozen codebook). Report actual κ, not just pass/fail.
- **Taxonomy fit:** record the fraction of candidate PRs excluded as ambiguous/unclassifiable, whether structural modules resist mapping, and examples in an *extension suggestions* appendix only after final labels are locked. No extra R/S/component codes in primary data.
- **External validity threats:** keyword-selection bias, temporal changes (especially AutoGen archival), repository differences and bug-label practices, size/selection bias, PR-versus-bug unit mismatch, human subjectivity, and the inability to hide repository names in GitHub links.

## Lock record

Capture SHA-256 of this file, `taxonomy.csv`, `sample_manifest.csv`, and the reviewed A1/A2 files. Preserve the original and report data unmodified. Record collection UTC time, API query/windows, GitHub limits/incomplete-results flags, random seed, retrieved pool Ns and sample Ns. Any departure from these precommitted decisions is a separate *deviation*, not an unannounced methodological improvement.

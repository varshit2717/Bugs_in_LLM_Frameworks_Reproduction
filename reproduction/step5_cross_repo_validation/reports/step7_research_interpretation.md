# Step 7 — Architecture Generalizability and Research Interpretation

**Study status:** Preliminary interpretation; component-level PR audit pending.  
**Data inputs:** frozen ASE 2025 paper, earlier 205-PR reproduction, and 64 included AutoGen/CrewAI PRs (34 AutoGen; 30 CrewAI).  
**Methodology:** unchanged nine root causes, six symptoms and four architectural components. Single human annotator with two passes; not independent inter-rater replication.

## 1. Research objective

Evaluate transferability of the original architecture abstraction (DP Data Preprocessing, CS Core Schema, AC Agent Construction, FM Featured Module) to AutoGen and CrewAI. Do not change any primary labels after inspecting validation outcomes. Record ambiguity as evidence for possible future taxonomy extensions.

The original study explicitly defines AC around agent construction and tool selection/arrangement, CS around prompt/chat model/parser interfaces, DP around loaders/embeddings/retrieval, and FM around specialized modules. Those definitions guide the audit; PR titles alone are insufficient evidence of component assignment.

## 2. Current results, before targeted audit

| Component | AutoGen (n=34) | CrewAI (n=30) | Combined (n=64) |
|:--|--:|--:|--:|
| DP — Data Preprocessing | 1 (2.9%) | 1 (3.3%) | 2 (3.1%) |
| CS — Core Schema | 10 (29.4%) | 4 (13.3%) | 14 (21.9%) |
| AC — Agent Construction | 13 (38.2%) | 14 (46.7%) | 27 (42.2%) |
| FM — Featured Module | 10 (29.4%) | 11 (36.7%) | 21 (32.8%) |

In the original ASE 2025 publication, AC comprised 100/1026 (9.7%), while the 205-PR independent reproduction had 37/205 (18.0%). The present validation includes 27/64 (42.2%) AC classifications. These differences are *descriptive*, not causal evidence that AutoGen/CrewAI contain more AC defects per unit of code or usage. Inclusion and data-collection windows, selection frames, frameworks, manual judgments, and sample sizes differ.

## 3. Provisional answers

**RQ1 (root causes):** R5 Code Logic Issue is the largest category in the validation (37/64, 57.8%), compared with 104/205 (50.7%) in the previous reproduction and 390/1026 (38.0%) in the paper. This is descriptive consistency in rank order, not evidence of identical population prevalence.

**RQ2 (symptoms):** S2 Incorrect Functionality dominates the new validation (29/64, 45.3%). Diagnostic interpretation is limited by subjectivity in distinguishing S1 Crash, S2 Incorrect Functionality and S3 Unexpected Output, and the absence of a second human reviewer.

**RQ3 (cause–symptom):** The new relationship table records 20 R5→S2 cases (out of 64 included bugs). This supports focused inspection of logical correctness in agent orchestration, but its prevalence should not be generalized beyond the retrieval sample.

**RQ4 (architecture/QA):** AC's enlarged share offers an architectural generalization *question*, not a proven explanation. AC may be prevalent because the target frameworks are agent-centered, because `fix in:title` captures different problem types, or because CS/AC/FM boundaries were interpreted differently by a single reviewer. Review exact changed modules and tests before proposing framework-specific causes.

## 4. Priority checks from the architecture audit

Some sampled PRs have titles or existing notes that place them near category boundaries. These are **review prompts, not established errors**:

- Tool schema, adapter, and provider handling: V0006, V0019, V0022, V0079, V0091, V0099.
- Memory/knowledge/data interfaces: V0068, V0071, V0072.
- Runtime/UI/specialized facilities: V0041, V0055, V0077, V0084, V0088.
- Other cross-boundary cases are explicitly marked in the audit workbook.

For each PR, record the primary changed *production* module/path, linked reproducing tests, rationale for preserving or questioning the component label, and degree of evidence. The frozen label remains unchanged in the final 64-PR analysis even if a possible improvement is proposed in a distinct appendix.

## 5. Feasibility criteria for generalizability

Report: (a) fraction of 64 labels for which original component is supported by inspected evidence, (b) fraction ambiguous, (c) distribution of ambiguous cases by CS/AC/DP/FM, (d) examples of proposed future subcomponents and whether they are recurrent, (e) coverage losses from three unresolved PRs V0064, V0067, V0089. Do not claim component taxonomy fits every upstream PR: the denominator for the primary sample is 64 included PRs from 100 selected, not the full 512 retrieved candidates.

## 6. Possible improvements — future validation, NOT retroactive changes

1. Clarify boundary rules between tool-schema interfaces (CS), agent tool orchestration (AC), data/knowledge preprocessing (DP), and framework-specific extensions (FM) using code path and behavior evidence.
2. Record a secondary optional subcomponent without changing primary DP/CS/AC/FM outputs; test whether it improves explanation of architecture variation.
3. Improve sampling by retaining explicit per-repository selection frames and exploring alternative retrieval terms, while keeping the current `fix in:title` sample frozen as the primary benchmark.
4. Have an additional independent human annotate a future set, if possible; otherwise report single-reviewer test–retest consistency and evidence of potential contamination transparently.
5. Separate taxonomy coverage, classification reliability, and PR retrieval recall; these are different measures and must not be collapsed into one 'validation accuracy'.

## 7. Threats to validity

Non-equivalent collection pipelines, small 64-PR inclusion set, different temporal windows and architectural feature sets, one human reviewer, possible prior external label suggestions, overlap between R/S categories, PR-as-unit rather than multiple bug instances, three unresolved PRs, and the archived status of AutoGen at study time.

**Next action:** Fill in the new workbook `Step7_Architecture_Classification_Audit.xlsx`. Do not use this document as a substitute for the code-diff audit; its statements about architectural mechanisms remain hypotheses until checked against PR evidence.

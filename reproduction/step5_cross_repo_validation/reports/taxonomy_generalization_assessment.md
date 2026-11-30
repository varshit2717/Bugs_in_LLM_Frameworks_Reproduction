# Taxonomy Generalization Assessment

**Project:** Cross-Repository Validation of Bug Characterization in LLM Agent Frameworks  
**Validation repositories:** AutoGen and CrewAI  
**Primary source:** `Step7_Architecture_Classification_Audit_COMPLETED.xlsx`, Architecture Audit sheet (64 PRs, audit date October 26, 2026)  
**Method:** AI-assisted single-reviewer evidence audit; no independent human verification  
**Status:** Exploratory taxonomy assessment; the frozen labels and results remain unchanged.

## 1. Purpose and scope

This assessment examines whether the original four-component architectural classification developed for LangChain, LlamaIndex, and Haystack transfers to AutoGen and CrewAI. The **original taxonomy remains frozen**: Data Preprocessing (DP), Core Schema (CS), Agent Construction (AC), and Featured Module (FM). The audit reviews structural component assignments, **not** a fresh validation of every root-cause or symptom label. It must not be presented as independent accuracy measurement.

The original ASE 2025 paper analyzed 1,026 bug instances. The separate local reproduction contains 205 labeled bugs. The new validation sampled 100 merged PRs from AutoGen and CrewAI and retained 64 included PRs for categorical analysis (34 AutoGen, 30 CrewAI), with three unresolved records outside the included subset. The unit of analysis in the new dataset is a PR-level classified fix, which is not guaranteed to equal one distinct bug instance as defined by the paper.

## 2. Frozen architectural distribution

| Component | AutoGen + CrewAI count | Share of included PRs |
|---|---:|---:|
| DP — Data Preprocessing | 2 | 3.1% |
| CS — Core Schema | 14 | 21.9% |
| AC — Agent Construction | 27 | 42.2% |
| FM — Featured Module | 21 | 32.8% |
| **Total** | **64** | **100%** |

The original paper's component distribution was DP 408/1,026 (39.8%), CS 247/1,026 (24.1%), AC 100/1,026 (9.7%), and FM 271/1,026 (26.4%). In the new validation, AC is proportionally much more frequent and DP much less frequent. These are **descriptive differences across non-equivalent sampling frames**, not evidence of a causal architecture effect.

## 3. Code-evidence architecture audit

The completed workbook contains 64 PR-level review decisions, associated source paths, diff URLs, rationale, and reviewer metadata. Of these, 21 were prioritized for manual inspection of likely component boundaries; the remaining 43 were also audited.

| Audit conclusion | Count | Share |
|---|---:|---:|
| Frozen component supported (`Yes`) | 55 | 85.9% |
| Frozen component not supported (`No`) | 8 | 12.5% |
| Insufficient evidence | 1 | 1.6% |
| **Total** | **64** | **100%** |

The **55/64 figure describes support judgments within this single-reviewer audit**, not independent classification accuracy. A code path being reviewable is not, by itself, proof that the proposed class is uniquely correct.

### 3.1 Review cases and candidate alternatives

| Blind ID | Repository | Frozen component | Audit decision | Exploratory alternative | Reason described in workbook |
|---|---|---|---|---|---|
| V0009 | AutoGen | AC | No | INF — platform/runtime | gRPC worker registration and cross-language runtime integration |
| V0019 | CrewAI | AC | Insufficient evidence | CS / AC multi-component | PR spans model providers, agent executor, tool adapters and shared schema utilities |
| V0026 | CrewAI | AC | No | INF — observability/shared infrastructure | Verbose reporting and error handling across several modules |
| V0045 | CrewAI | FM | No | INF — packaging/dependencies | Dependency bounds and lockfile modifications rather than an architectural feature fix |
| V0058 | CrewAI | AC | No | FM | Specialized Flow state proxy/container behavior |
| V0086 | CrewAI | AC | No | FM | Specialized Flow routing and human-feedback integration |
| V0087 | AutoGen | AC | No | INF — distributed runtime/transport | gRPC worker-registration lifecycle and race condition |
| V0096 | AutoGen | AC | No | INF — distributed runtime/transport | Missing deserializer behavior in distributed runtime |
| V0098 | AutoGen | FM | No | INF — packaging/dependencies | Project dependency version-specifier correction |

Six `No` cases propose some form of infrastructure category, two propose FM, and one additional case is a multi-component ambiguity. These proposed codes are **not present in the frozen source dataset** and must not be silently merged into its figures.

## 4. Generalization assessment

**Supported conclusion:** The original four labels can be assigned to all 64 included PRs in the frozen analysis and were judged structurally supportable for 55 of them in the later audit. This suggests practical transferability for many cases, subject to the audit's single-reviewer and evidence limitations.

**Coverage boundary:** Cases concerning distributed messaging/transport, runtime hosting, dependency packaging, and cross-cutting observability were difficult to place within the paper's four functional areas. Such cases may be squeezed into AC or FM even though their principal defect concerns underlying infrastructure.

**Multi-component boundary:** V0019 demonstrates how a single PR changing provider interfaces and agent execution may resist a unique primary component assignment. A future methodology may need a primary/secondary component model or a documented multi-component exclusion rule.

**Sensitivity:** If the seven AC cases *not confirmed as supported* (six `No` and one insufficient-evidence case) are withheld from the AC count, 20 of 64 PRs (31.3%) remain supported AC assignments. **This is a sensitivity scenario, not a reclassified distribution**, because the other component denominators and unresolved boundaries are not fully adjudicated. AC remains descriptively more prominent than the original paper's 9.7% share under this scenario.

**Interpretation limits:** The sample was drawn from PRs matching `fix` in the title over a specified window. This may privilege particular maintenance and naming conventions; PRs can contain multiple fixes; there are only two new repositories; and AutoGen's maintenance status differs from CrewAI's. Observed differences cannot be attributed uniquely to architecture.

## 5. Potential taxonomy extension: INF — Infrastructure (proposal only)

The workbook suggests an umbrella `INF` class for shared technical infrastructure beyond a framework's user-facing functional components. A defensible future codebook would require explicit inclusion/exclusion definitions and a reproducible decision procedure. Suggested **subtypes**, not yet validated labels:

- Distributed runtime and transport (gRPC worker registration, message deserialization, lifecycle race conditions).
- Platform/runtime configuration and cross-language hosting.
- Dependency packaging and version constraints.
- Shared observability and error-reporting infrastructure.

**Important caution:** `INF` may be too broad and conflate unlike concerns; some packaging fixes could belong to incompatibility root cause R2 without necessarily forming a new architectural component. Root cause and component must not be treated as the same dimension. Before adopting INF, define it against FM/AC boundaries and test label reliability on a fresh holdout with independent reviewers.

## 6. Proposed improvements for a future protocol

1. **Freeze explicit component decision rules before collection:** clarify whether a framework's internal workflow/Flow engine belongs in AC or FM and how cross-cutting infrastructure is classified.
2. **Preserve multi-component evidence:** record all touched modules, but select one primary component only if a predeclared rule yields it; otherwise flag ambiguity or exclude as stipulated.
3. **Maintain an uncertainty mechanism:** distinguish `insufficient evidence` from `multi-bug PR`, `cross-cutting module`, and `taxonomy gap`; do not force unknown cases into apparent success.
4. **Use separate versioned experimental codebooks:** evaluate `v1` four-component labels against a proposed `v2` with INF only on a new or explicitly exploratory dataset. Never overwrite the frozen 64-PR results.
5. **Require independent replication:** conduct dual-human labeling or carefully reported blinded test–retest assessment, with agreement denominators and reviewer evidence links.
6. **Quantify robustness:** compare results with/without ambiguous PRs and across repositories; provide uncertainty intervals and acknowledge selection/temporal biases.

These are recommendations; **the completed audit does not establish that any proposed change improves accuracy or reliability**.

## 7. Threats to validity and reporting requirements

- **Construct validity:** original categories abstract three frameworks, and mapping an unfamiliar framework's modules may be subjective.
- **Internal validity:** labels are based on PR evidence, which may be incomplete; reviewers may infer bugs from descriptions or patches rather than reproduce failures.
- **Reliability:** the architecture audit was marked `AI-assisted single-reviewer diff audit`; it is not an independent expert assessment. The prior A1/A2 exercise was test–retest by one person, not dual-human inter-rater reliability; its blinding/time separation cannot be independently verified here.
- **External validity:** only AutoGen and CrewAI, 50 candidate PRs per repository before eligibility filtering, time window 2025-01-01 to 2026-03-31, `fix`-title keyword sampling, and a PR-level unit of observation.
- **Comparability:** the published paper analyzed 1,026 distinct bug instances from 1,577 candidate PRs; our new sample is not guaranteed to follow the same bug-instance granularity or retrieval frame.

## 8. Next milestone and required evidence

Prepare `methodology_improvement_proposals.md` with two **clearly separate branches**: (A) the proposed architectural extension inferred from this audit, and (B) the empirical Config A–D / threshold experiments in the Microsoft Agent Framework. Retrieve actual metrics, datasets, thresholds, failures and decision rules from those artifacts before claiming any effectiveness gains. Report a proposed validation experiment for an INF-inclusive codebook using independent raters on previously unseen PRs.

**Files to preserve unchanged:** frozen `FROZEN_PROTOCOL.md`, `taxonomy.csv`, `data/final_validated_dataset.csv`, `data/final_analysis_data.csv`, original A1/A2 labels, reconciliation evidence, and this audit workbook.

## Source notes

- Xue et al., *A Characterization Study of Bugs in LLM Agent Workflow Orchestration Frameworks*, ASE 2025, DOI 10.1109/ASE63991.2025.00278; especially Sections II-B, III, IV–VIII and Figures 1, 4, 5, 7–9.
- User's completed `Step7_Architecture_Classification_Audit_COMPLETED(1).xlsx`, sheets `Architecture Audit`, `Audit Summary`, and `Audit Decision Rules`.
- Previously generated finalized 64-PR validation dataset and 205-PR comparison tables. Counts herein reconcile with those earlier project outputs.

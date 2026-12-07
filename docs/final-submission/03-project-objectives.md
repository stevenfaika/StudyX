# 3. Project Objectives

## 3.1 Purpose

This document defines the objectives of the StudyX project and the evidence used
to judge whether each was met. Objectives are separated into a primary outcome,
supporting secondary objectives, and explicit non-goals. Every success criterion
is tied to an observed artifact or test result from the final verification run of
2026-12-06. No target is stated that was not measured.

## 3.2 Primary Objective

**Deliver a coherent, locally deployable study application in which a bounded AI
agent routes a student's request to a specialised study skill, produces a
persisted study artefact, and reports its own limitations honestly.**

The primary objective is deliberately architectural rather than promotional. The
project does not claim to improve grades or to match a commercial tutoring
service. It claims that a small, auditable agent subsystem can integrate
explanation, summarisation, recall practice, assessment, planning, and progress
feedback behind one authenticated interface, and that this claim can be
demonstrated with automated evidence.

## 3.3 Secondary Objectives

| ID | Objective | Rationale |
|---|---|---|
| O1 | Implement a nine-intent, nine-step agent pipeline with deterministic routing. | Demonstrates that agent behaviour can be decomposed into testable stages. |
| O2 | Implement six study skills and nine tools behind stable interfaces. | Shows extensibility without modifying the orchestrator. |
| O3 | Persist all student artefacts in a normalised relational schema. | Ensures outputs remain useful after the request ends. |
| O4 | Enforce authenticated, per-user data isolation across every module. | Protects student material and makes multi-account use safe on one machine. |
| O5 | Provide a single-configuration switch between a mock and a real provider. | Keeps demonstration reproducible while allowing genuine model use. |
| O6 | Build an isolated evaluation harness with truthful pass, fail, and skip reporting. | Makes quality claims inspectable rather than asserted. |
| O7 | Complete the software engineering lifecycle from requirements to executed tests. | Satisfies the academic requirement for process evidence. |
| O8 | Document limitations as clearly as capabilities. | Prevents overstatement and supports academic integrity. |

## 3.4 Measurable Success Criteria

The following criteria are the acceptance basis for the project. Each cites the
final observed evidence.

| ID | Criterion | Observed evidence | Result |
|---|---|---|---|
| SC1 | All nine declared intents are classifiable and routable. | Rule-based classifier covers nine intents; harness intent routing accuracy 100%; live intent checks 10/10. | Met |
| SC2 | Six study skills plus a fallback skill are registered and reachable. | `HomeworkHelperSkill`, `AINotesSkill`, `FlashcardSkill`, `TestPrepSkill`, `StudyPlannerSkill`, `ProgressAnalysisSkill`, and `GeneralQuestionSkill` registered at startup. | Met |
| SC3 | Nine tools are registered with validated inputs and bounded execution. | Nine tools present; tool tests included in the 206 passing backend tests; harness tool category at 100%. | Met |
| SC4 | The complete backend test suite passes. | `pytest` reports 206 passed. | Met |
| SC5 | The frontend test suite passes. | Vitest reports 10 files and 39 tests passed. | Met |
| SC6 | The production frontend builds successfully. | `tsc --noEmit && vite build` succeeded; 845.54 kB JavaScript, 243.78 kB gzip. | Met |
| SC7 | The live HTTP student journey completes without failure. | Step 8 end-to-end 40/40; Step 9 memory end-to-end 24/24; Step 11 probe 31/31. | Met |
| SC8 | The evaluation harness reports honestly and reproducibly. | 60 scenarios: 59 passed, 0 failed, 1 skipped; 100% over executed scenarios; average 306.1 ms; run `harness-20261205T163802Z-468`. | Met |
| SC9 | The database contains the designed schema with referential integrity. | 16 tables; foreign-key check clean; no orphan rows. | Met |
| SC10 | One environment variable switches the LLM provider. | `LLM_PROVIDER=mock` and `LLM_PROVIDER=openai_compatible` selected at startup with no code change. | Met |
| SC11 | Student data is isolated by authenticated account. | JWT HS256 with 60-minute expiry, bcrypt cost 12, user-scoped queries; security harness scenarios at 100%. | Met |
| SC12 | Unavailable capabilities are reported rather than simulated. | Mock responses labelled; web search scenario skipped with explanation; unconfigured search reports unavailability. | Met |

The one skipped harness scenario is not counted as a success. It is evidence that
the system distinguishes "not configured" from "passed", which is itself part of
SC12.

## 3.5 Evidence Boundaries

The success criteria above deliberately stop at structural, behavioural, and
security properties. They do **not** establish:

- that a real language model produces factually correct academic explanations;
- that generated notes or quizzes are pedagogically superior to manual work;
- that student learning outcomes improve;
- that performance measured on a developer machine generalises to other hardware.

These questions would require a real provider, human or model-based judging, and a
controlled user study. They are outside the scope of this submission and are not
claimed.

## 3.6 Non-Goals

| Non-goal | Reason |
|---|---|
| Replace a lecturer, teaching assistant, or formal course. | The system supports independent study; it does not deliver curricula or assessment of record. |
| Produce submittable assignments or essays. | Conflicts with academic integrity; the homework skill coaches reasoning rather than supplying work to submit. |
| Provide institution-wide multi-tenancy. | The project targets one student per account on one deployment. |
| Guarantee factual correctness of model output. | No verification layer for arbitrary academic claims was built; honesty and citation of available context are the implemented safeguards. |
| Support scanned or handwritten material. | OCR and handwriting recognition were excluded to keep the scope defensible. |
| Provide semantic or embedding-based retrieval. | Keyword and metadata retrieval were chosen to avoid a vector-store dependency. |
| Persist free-form conversation history. | The interaction model is single-request; artefacts, not transcripts, are persisted. |
| Offer a native mobile application. | A responsive web client covers the demonstration requirement. |
| Operate as a cloud service with horizontal scaling. | Local deployment is sufficient and keeps data ownership clear. |

## 3.7 Evaluation Approach

Objectives were evaluated at four levels:

1. **Unit and API tests** verify services, registries, validators, tools, skills,
   memory policies, authentication, and error envelopes in isolation.
2. **Live HTTP scripts** verify the assembled system over real sockets, including
   CORS, bearer authentication, multipart upload, and complete student journeys.
3. **The harness** executes the real orchestrator, skills, tools, memory, and
   security checks against synthetic students in a temporary database, with each
   result classified as passed, failed, or skipped.
4. **Database inspection** verifies table presence, foreign keys, and orphan rows
   after the test runs.

This layering allows a failure to be attributed to the smallest responsible
component before higher-level behaviour is judged. It also prevents a passing
end-to-end journey from masking a broken unit, or a passing unit from being
mistaken for a working system.

## 3.8 Objective Outcomes

All twelve measurable criteria were met. Two secondary objectives are met in a
qualified form: tutoring is delivered through a general fallback rather than a
dedicated skill (O2), and the harness verifies behaviour rather than answer
quality (O6). These qualifications are documented in `01-project-overview.md`,
`06-agent-architecture.md`, and `14-security-and-performance.md`, and they define
the honest boundary of the submission.

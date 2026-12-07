# Skill Workflows (Step 5)

All diagrams describe the **existing** `AgentOrchestrator` pipeline from Step 4.
The six skills plug into steps 5–6; no orchestrator stage was replaced.

---

## 1. Intent → skill selection

```mermaid
flowchart TD
    A["Student message + optional options"] --> B["Normalise and validate"]
    B --> C["RuleBasedIntentClassifier"]
    C -->|homework_help| H["HomeworkHelperSkill"]
    C -->|generate_notes| N["AINotesSkill"]
    C -->|generate_flashcards| F["FlashcardSkill"]
    C -->|test_preparation| T["TestPrepSkill"]
    C -->|create_study_plan| P["StudyPlannerSkill"]
    C -->|analyze_progress| R["ProgressAnalysisSkill"]
    C -->|tutor_question / document_question / general_question| G["GeneralQuestionSkill"]
    H --> X["SkillRegistry.find_by_intent"]
    N --> X
    F --> X
    T --> X
    P --> X
    R --> X
    G --> X
    X --> Y["ResponseValidator"]
    Y --> Z["AgentResult + execution log"]
```

## 2. Common skill execution

```mermaid
sequenceDiagram
    autonumber
    participant API as POST /api/v1/agent/chat
    participant O as AgentOrchestrator
    participant M as MemoryManager
    participant S as Selected Skill
    participant DB as SQLite user-scoped
    participant L as LLMProvider
    participant V as ResponseValidator
    participant LOG as agent_execution_logs

    API->>O: message, options, authenticated user_id
    O->>O: validate + classify intent
    O->>O: select skill by intent
    O->>M: recall(message, limit=5)
    M-->>O: student-scoped memory items
    O->>S: execute(SkillContext with db)
    S->>DB: read/write rows WHERE user_id = ?
    alt real provider configured
        S->>L: generate(prompt, system)
        L-->>S: LLMResponse
    else MockProvider
        S->>S: deterministic extractor + fallback banner
    end
    S-->>O: SkillResult
    O->>V: validate(result, intent, skill)
    V-->>O: normalised result
    O->>M: remember(short turn summary)
    O->>LOG: status, duration, provider, prompt version
    O-->>API: AgentResult
```

## 3. HomeworkHelperSkill

```mermaid
flowchart TD
    A["homework_help request"] --> B["Detect hint-only phrasing"]
    B --> C["Heuristic subject detection"]
    C --> D{"Provider is Mock?"}
    D -->|yes| E["Checklist + explicit no-solution notice"]
    D -->|no| F["Prompt with Fact/Assumption rules"]
    F --> G["LLM step-by-step explanation"]
    E --> H["Save homework_sessions (best effort)"]
    G --> H
    H --> I["SkillResult + warnings"]
```

## 4. AINotesSkill

```mermaid
flowchart TD
    A["generate_notes request"] --> B{"Source supplied?"}
    B -->|options.source_text| C["Use pasted text"]
    B -->|options.document_id| D["Load owned document chunks"]
    B -->|message after colon| E["Use message passage"]
    B -->|nothing| F["SkillUnavailableError: need material"]
    C --> G{"Provider is Mock?"}
    D --> G
    E --> G
    G -->|yes| H["Deterministic source-quoting outline"]
    G -->|no| I["LLM notes constrained to source"]
    H --> J["Insert notes row with user_id"]
    I --> J
    J --> K["Response requires source refs"]
```

## 5. FlashcardSkill

```mermaid
flowchart TD
    A["generate_flashcards request"] --> B{"action"}
    B -->|list| C["Read flashcard_sets for user"]
    B -->|review| D["Load card by user_id, update SRS box"]
    B -->|generate| E["Resolve material and count/difficulty"]
    E --> F{"Provider is Mock?"}
    F -->|yes, no material| G["SkillUnavailableError"]
    F -->|yes, material| H["Extract Q/A from sentences"]
    F -->|no| I["LLM JSON front/back array"]
    I --> J{"Parsed at least one card?"}
    J -->|no| K["AgentError: unparseable model output"]
    J -->|yes| L["Insert set + cards for user_id"]
    H --> L
    C --> M["SkillResult"]
    D --> M
    L --> M
```

## 6. TestPrepSkill

```mermaid
flowchart TD
    A["test_preparation request"] --> B{"action"}
    B -->|generate| C["Resolve material/topic + count/difficulty/types"]
    C --> D{"Provider is Mock?"}
    D -->|yes, no material| E["SkillUnavailableError"]
    D -->|yes, material| F["Cloze MCQ / quoted true-false / short answer"]
    D -->|no| G["LLM JSON question array"]
    G --> H{"Parsed questions?"}
    H -->|no| I["AgentError: unparseable model output"]
    H -->|yes| J["Insert quiz + questions for user_id"]
    F --> J
    J --> K["Return quiz with answers + explanations"]

    B -->|submit| L["Load quiz WHERE id AND user_id"]
    L --> M{"Owned quiz?"}
    M -->|no| N["AgentValidationError"]
    M -->|yes| O["Grade MCQ / true-false / short answer"]
    O --> P["Insert quiz_attempts"]
    P --> Q["Update learning_progress per topic"]
    Q --> R["Score + weak topics"]
```

## 7. StudyPlannerSkill

```mermaid
flowchart TD
    A["create_study_plan request"] --> B{"action"}
    B -->|list| C["Read active plans + tasks for user"]
    B -->|complete_task| D["Load task by user_id, set completed"]
    B -->|generate| E["Parse subjects, deadline, daily hours"]
    E --> F["Assume 7 days / profile hours / General Study if missing"]
    F --> G["Cap horizon at 60 days"]
    G --> H["Order subjects: earliest deadline, then difficulty"]
    H --> I["For each day: allocate blocks"]
    I --> J{"Block would exceed daily budget?"}
    J -->|yes| K["Stop scheduling that day"]
    J -->|no| L["Insert study_task for user_id"]
    L --> I
    K --> M["Upsert study_plans + rationale"]
    M --> N["Day-by-day summary + assumptions in warnings"]
```

## 8. ProgressAnalysisSkill

```mermaid
flowchart TD
    A["analyze_progress request"] --> B["Read learning_progress WHERE user_id"]
    A --> C["Read quiz_attempts WHERE user_id"]
    A --> D["Read study_tasks WHERE user_id"]
    A --> E["Read flashcard_sets WHERE user_id"]
    B --> F{"Any records at all?"}
    C --> F
    D --> F
    E --> F
    F -->|no| G["Explicit 'not enough data' report"]
    F -->|yes| H["Compute mastery, quiz average, completion rate, reviews"]
    H --> I["Composite indicator from available metrics only"]
    I --> J["Strong/weak topics + deterministic recommendations"]
    J --> K{"Real provider configured?"}
    K -->|yes| L["Optional LLM coaching note, figures supplied"]
    K -->|no| M["No narrative; factual report only"]
    L --> N["SkillResult with metrics metadata"]
    M --> N
```

## 9. Failure paths

```mermaid
flowchart LR
    A["Skill raises"] --> B{"Exception type"}
    B -->|LLMProviderError| C["Log error, re-raise → HTTP 502"]
    B -->|SkillUnavailableError or AgentError| D["Log error, success=false with message"]
    B -->|AgentResponseValidationError| E["Discard response, status invalid_response"]
    B -->|unexpected Exception| F["Generic safe message, log traceback"]
```

Persistence helpers in notes/flashcards/test-prep/planner roll back on failure
and raise `AgentError` so a partial write is never reported as success.

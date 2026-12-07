# System Workflows

This document uses **Mermaid** diagrams to visualize the main runtime flows. All diagrams are valid Mermaid syntax and can be rendered in GitHub, VS Code (with the Mermaid extension), or any Mermaid live editor.

---

## 1. Overall System Workflow

How a student request flows from the browser through all layers.

```mermaid
flowchart TD
    A[Student clicks button / submits form] --> B[React page component]
    B --> C[Axios api/client function]
    C --> D[FastAPI route handler]
    D --> E{Pydantic validation passes?}
    E -- No --> F[FastAPI auto-returns 422]
    E -- Yes --> G[Business Logic Service]
    G --> H{Needs AI reasoning?}
    H -- No --> I[SQLAlchemy DB call]
    H -- Yes --> J[Agent Orchestrator.execute]
    J --> K[Intent Classification]
    K --> L[Skill Selection]
    L --> M[Memory Retrieval]
    M --> N[Prompt Manager.render]
    N --> O[LLMProvider.complete_with_system]
    O --> P[Response Validation]
    P --> Q[Execution Logging]
    Q --> R[AgentResponse]
    R --> S[Service combines with CRUD result]
    I --> S
    S --> T[Pydantic response model]
    T --> U[FastAPI returns JSON 200]
    U --> V[Axios resolves promise]
    V --> W[React updates state + re-renders]
```

---

## 2. AI Agent Execution Workflow

The detailed 9-step pipeline inside `AgentOrchestrator.execute()`.

```mermaid
sequenceDiagram
    participant API as FastAPI Route
    participant Svc as Business Logic Service
    participant Orch as Agent Orchestrator
    participant PM as Prompt Manager
    participant MM as Memory Manager
    participant Tool as Tool Registry
    participant LLM as LLM Provider
    participant Log as agent_execution_logs

    API->>Svc: handle(request_body)
    Svc->>Orch: execute(UserRequest)

    Note over Orch: Step 1: Request Validation
    Orch->>Orch: Pydantic UserRequest.parse

    Note over Orch: Step 2: Intent Classification
    Orch->>Orch: keyword + optional LLM call
    Orch->>Orch: Intent {skill_name, confidence}

    Note over Orch: Step 3: Skill Selection
    Orch->>Orch: SkillRegistry.find_by_intent
    Orch->>Orch: BaseSkill instance

    Note over Orch: Step 4: Memory Retrieval
    Orch->>MM: get_relevant_context(query)
    MM-->>Orch: [RetrievedItem, ...]

    Note over Orch: Step 5: Prompt Composition
    Orch->>PM: render(skill_name, context_dict)
    PM-->>Orch: prompt_str + system_str
    Orch->>Tool: disclaimer_injector (post hook)

    Note over Orch: Step 6: Skill Execution
    Orch->>LLM: complete_with_system(system_str, prompt_str)
    alt LLM succeeds
        LLM-->>Orch: raw_text
        Orch->>Orch: BaseSkill.parse_output(raw_text)
    else LLM fails / timeout
        LLM-->>Orch: exception
        Orch->>LLM: try fallback (mock provider)
        Orch->>Orch: still failing → AgentResponse.error
    end

    Note over Orch: Step 7: Response Validation
    Orch->>Orch: Pydantic AgentResponse.validate
    Orch->>Orch: safety check, disclaimer injection

    Note over Orch: Step 8: Final Response
    Orch-->>Svc: AgentResponse(success, content, warnings)

    Note over Orch: Step 9: Execution Logging
    Orch->>Log: INSERT (intent, skill, prompts, raw_llm, duration, status)

    Svc-->>API: Pydantic response
    API-->>API: return JSON 200
```

---

## 3. Document Upload and Processing Workflow

From student dropping a file to the document appearing searchable with auto-tagged topics.

```mermaid
flowchart LR
    subgraph Frontend
        A[Drag-and-drop zone] --> B[Axios POST /api/documents/upload]
    end
    subgraph API Layer
        C[FastAPI route] --> D{validate type + size}
        D -- fails --> E[return 422 with error_code]
        D -- passes --> F[Service.handle_upload]
    end
    subgraph Business Logic
        F --> G[save_file to data/uploads/user_id/]
        G --> H[Agent: ai_notes skill on raw text?]
        H -- async --> I[background task]
    end
    subgraph Agent
        I --> J[pdf_parser tool extracts text]
        J --> K[Chunk text if > 5000 chars]
        K --> L[LLM generates: topic_tags + brief_summary]
        L --> M[auto-tag stored in document row]
    end
    subgraph Data
        G --> N[INSERT study_documents row]
        J --> O[INSERT document_chunks rows]
        M --> N[UPDATE topic_tags column]
    end
    B --> C
```

---

## 4. Flashcard Generation Workflow

From "select these notes" to a ready-to-study flashcard set.

```mermaid
flowchart TD
    A[Student selects Note or Document] --> B[POST /api/flashcards/generate]
    B --> C[FlashcardService]
    C --> D[Agent Orchestrator]
    D --> E[SkillRegistry → FlashcardSkill]
    E --> F[MemoryManager.get_document_text]
    F --> G[PromptManager.render flashcards template]
    G --> H[LLMProvider.complete_with_system]
    H --> I[parse raw text → list[Flashcard Pydantic]]
    I --> J{Pydantic validation}
    J -- fails --> K[retry once with corrected prompt]
    J -- passes --> L[INSERT flashcard_sets row]
    L --> M[INSERT flashcards rows, each with SRS interval]
    M --> N[return set_id + card_count]
    N --> O[Frontend redirects to /flashcards/:set_id/study]
```

---

## 5. Quiz and Progress Tracking Workflow

End-to-end: generate quiz → take it → grade → update mastery → reflect on dashboard.

```mermaid
flowchart TD
    subgraph Generate
        A[POST /api/quizzes/generate] --> B[QuizService → TestPrepSkill]
        B --> C[LLM: questions + distractors + explainers]
        C --> D[INSERT quizzes + quiz_questions rows]
        D --> E[Return quiz_id]
    end

    subgraph Take and Grade
        F[Student submits answers] --> G[POST /api/quizzes/:id/attempt]
        G --> H[quiz_grader tool per question]
        H --> I[INSERT quiz_attempts row]
        I --> J[mastery_calculator tool per topic]
        J --> K[UPDATE learning_progress mastery scores]
    end

    subgraph Dashboard Reflects
        L[GET /api/progress/dashboard] --> M[ProgressService]
        M --> N[Aggregate: mastery trend, retention, score avg]
        N --> O[Return chart-ready JSON]
        O --> P[Recharts renders dashboard]
        P --> Q[Weak topics highlighted in red]
    end

    E --> F
    K --> L
```

---

## 6. Study Planner Execution Workflow

```mermaid
flowchart TD
    A[Student enters exams with dates + difficulty] --> B[POST /api/planner/exams]
    B --> C[PlannerService]
    C --> D[exam_prioritizer tool ranks exams]
    D --> E[Balance: spread across daily_hours limit]
    E --> F[INSERT/UPDATE study_plans row]
    F --> G[INSERT study_tasks rows (per day)]
    G --> H[Agent: StudyPlannerSkill adds natural-language rationale]
    H --> I[PromptManager.render study_planner template]
    I --> J[LLM: 1-paragraph rationale]
    J --> K[UPDATE study_plans.rationale]
    K --> L[Return daily_plan JSON]
```

---

## 7. Tutor Chat Workflow

Persistent conversation with semantic context retrieval.

```mermaid
sequenceDiagram
    participant FE as Tutor page
    participant API as /api/agent/tutor
    participant Svc as HomeworkService
    participant Orch as Orchestrator
    participant MM as MemoryManager
    participant Sem as semantic_retriever tool
    participant LLM as Tutor LLM call

    FE->>API: POST {conversation_id, message}
    API->>Orch: execute(TutorInput)
    Orch->>MM: get_conversation_history(conversation_id)
    MM-->>Orch: [prior_turns]
    Orch->>Sem: run({query: message, top_k: 5})
    Sem-->>Orch: [source_refs]
    Orch->>Orch: fill prompt template with history + sources + message
    Orch->>LLM: complete_with_system(system, full_prompt)
    LLM-->>Orch: raw response
    Orch->>Orch: extract follow_up_question from response
    Orch->>MM: save_turn(conversation_id, message, response)
    Orch-->>API: TutorOutput
    API-->>FE: JSON {response, follow_up, cited_sources}
    FE->>FE: append to chat window
```

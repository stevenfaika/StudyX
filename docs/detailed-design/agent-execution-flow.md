# Agent Execution Flow

## 1. High-level flow

```mermaid
flowchart TD
    A[POST /api/v1/agent/chat] --> B{Bearer token valid?}
    B -- No --> B1[401 Unauthorized]
    B -- Yes --> C[Request Validation / Normalisation]
    C -->|empty or > max length| C1[422 AGENT_VALIDATION_ERROR]
    C --> D[Intent Classification - rule based]
    D --> E[Skill Selection - SkillRegistry.find_by_intent]
    E -->|no skill for intent| E1[Unsupported result + log]
    E --> F[Memory Retrieval - student scoped]
    F --> G[Prompt Composition - PromptManager]
    G --> H[Skill Execution]
    H -->|calls| I[Tool Registry - optional]
    H -->|calls| J[LLM Provider - mock or openai_compatible]
    I --> H
    J --> H
    H -->|LLMProviderError| H1[Log error - raise - 502]
    H -->|other AgentError| H2[Log error - structured failure]
    H --> K[Response Validation]
    K -->|invalid| K1[Log error - discard response]
    K --> L[Persist memory for student]
    L --> M[Write agent_execution_logs]
    M --> N[200 AgentChatResponse]
```

## 2. Sequence diagram

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant API as FastAPI Router
    participant Auth as get_current_user
    participant Orch as AgentOrchestrator
    participant Cls as RuleBasedIntentClassifier
    participant Reg as SkillRegistry
    participant Mem as MemoryManager
    participant PM as PromptManager
    participant Skill as GeneralQuestionSkill
    participant LLM as LLMProvider
    participant Val as ResponseValidator
    participant DB as SQLite (SQLAlchemy)

    FE->>API: POST /api/v1/agent/chat {message}
    API->>Auth: validate Bearer token
    Auth->>DB: SELECT user by id
    DB-->>Auth: User
    Auth-->>API: current_user
    API->>Orch: handle(db, user_id, message)
    Orch->>Orch: normalise + validate message
    Orch->>Cls: classify(message)
    Cls-->>Orch: IntentResult(intent, confidence)
    Orch->>Reg: find_by_intent(intent)
    Reg-->>Orch: BaseSkill | None
    alt no skill
        Orch->>DB: INSERT agent_execution_logs (unsupported)
        Orch-->>API: AgentResult(success=false, status=unsupported_intent)
    else skill found
        Orch->>Mem: recall(message)
        Mem->>DB: SELECT agent_memories WHERE user_id = ?
        DB-->>Mem: rows
        Mem-->>Orch: MemoryItem[]
        Orch->>Skill: execute(SkillContext)
        Skill->>PM: build_prompt(intent, message, memory)
        PM-->>Skill: PromptBundle(system, user)
        Skill->>LLM: generate(prompt, system)
        LLM-->>Skill: LLMResponse(text, provider)
        Skill-->>Orch: SkillResult
        Orch->>Val: validate(result)
        Val-->>Orch: validated SkillResult
        Orch->>DB: INSERT agent_memories (turn)
        Orch->>DB: INSERT agent_execution_logs (success)
        Orch-->>API: AgentResult(success=true)
    end
    API-->>FE: 200 AgentChatResponse
```

## 3. Step-by-step contract

| Step | Component | Failure mode | Handled by |
|------|-----------|--------------|-----------|
| 1 | Request validation | empty / too long | 422 `AGENT_VALIDATION_ERROR` |
| 2 | Intent classification | no keyword match | fallback `general_question` (confidence 0.2) |
| 3 | Skill selection | no registered skill | structured `unsupported_intent` result, HTTP 200 |
| 4 | Memory retrieval | none found | empty context is valid |
| 5 | Prompt composition | empty message | `PromptBuildError` → structured failure |
| 6 | Skill / tool execution | tool error | `ToolExecutionError` → structured failure |
| 6 | Skill / tool execution | provider error | log + raise → HTTP 502 |
| 7 | Response validation | empty / missing sources | log + discard → `invalid_response` |
| 8 | Memory write | DB issue | logged warning, response still returned |
| 9 | Execution logging | DB issue | logged exception, response still returned |

## 4. Why the flow is safe for a university project

- **Deterministic by default** — `LLM_PROVIDER=mock` means the pipeline can be
  demonstrated without network access or API cost.
- **No silent fake AI** — mock output is labelled in the response text and in the
  `warnings` array.
- **Student isolation** — `user_id` flows from the JWT into every memory query
  and log row; there is no code path that reads memory without a user filter.
- **Failure containment** — provider outages surface as 502/503 rather than 500,
  and logging/memory failures never break a valid answer.

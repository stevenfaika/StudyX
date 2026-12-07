# AI Agent Architecture

## 1. Overview

The AI agent is StudyX's reasoning engine. It is **not** an autonomous agent that loops until a goal is met — it is a **request-response orchestrator** that classifies a single user input, dispatches it to exactly one skill (or a small multi-step pipeline), and returns one final response. This keeps behavior predictable, testable, and scoped to a university demo.

```
User Request
    │
    ▼
┌─────────────────────────┐
│  1. Request Validation   │  Pydantic check, file-size/type check
└──────────┬──────────────┘
           ▼
┌─────────────────────────┐
│  2. Intent Classification│  LLM or keyword classifier
└──────────┬──────────────┘
           ▼
┌─────────────────────────┐
│  3. Skill Selection      │  Skill Registry lookup
└──────────┬──────────────┘
           ▼
┌─────────────────────────┐
│  4. Memory Retrieval     │  Memory Manager: get prior context
└──────────┬──────────────┘
           ▼
┌─────────────────────────┐
│  5. Prompt Composition   │  Prompt Manager: fill template + context
└──────────┬──────────────┘
           ▼
┌─────────────────────────┐
│  6. Skill Execution      │  Skill calls Tools + LLM, produces response
└──────────┬──────────────┘
           ▼
┌─────────────────────────┐
│  7. Response Validation  │  Schema check, safety check, disclaimer injection
└──────────┬──────────────┘
           ▼
┌─────────────────────────┐
│  8. Final Response       │  Return to API layer
└──────────┬──────────────┘
           ▼
┌─────────────────────────┐
│  9. Execution Logging    │  Write to agent_execution_logs
└─────────────────────────┘
```

Each step is a well-defined Python function. Steps 1–4 are deterministic (no LLM calls), step 5 prepares the prompt, step 6 is where the LLM actually generates content, and steps 7–9 are post-processing.

---

## 2. Agent Orchestrator

### Responsibilities

1. Receive a `UserRequest` Pydantic model from the API layer.
2. Run steps 1–9 of the execution pipeline.
3. Catch exceptions at every boundary — the Orchestrator is the **single failure point** for agent execution. Any uncaught exception bubbles up here, is logged, and becomes a friendly "please try again" message.
4. Return an `AgentResponse` Pydantic model to the caller.

### Public Interface

```python
class AgentOrchestrator:
    def __init__(self, skill_registry, tool_registry, memory_manager,
                 prompt_manager, llm_provider): ...

    async def execute(self, request: UserRequest) -> AgentResponse: ...
    async def classify_intent(self, request: UserRequest) -> Intent: ...
```

### Multi-step workflows (P1)

The Orchestrator supports a lightweight pipeline: one skill's `SkillOutput` can be piped into another skill's `SkillInput`. Example:
```
UserRequest(intent="generate_flashcards_from_doc")
  → Step A: AINotesSkill(source_doc=doc_123)  → NotesOutput
  → Step B: FlashcardSkill(source_notes=NotesOutput) → FlashcardsOutput
  → Final: FlashcardsOutput
```

This is not a general-purpose planner — it is a configurable sequence defined at skill-registration time.

---

## 3. Skill Registry

### Responsibilities

Maintain a catalog of all skills. Support decorator-based registration.

### Skill Definition

Every skill implements a `BaseSkill` abstract class:

```python
class BaseSkill(ABC):
    name: str                        # e.g., "homework_helper"
    description: str                 # "Explains homework problems step by step"
    trigger_keywords: list[str]      # ["homework", "problem", "help me solve", ...]
    required_tools: list[str]        # names of tools this skill will call
    input_schema: type[BaseModel]    # Pydantic model
    output_schema: type[BaseModel]   # Pydantic model

    @abstractmethod
    async def execute(self, input: BaseModel, ctx: SkillContext) -> BaseModel: ...
```

`SkillContext` contains references to `ToolRegistry`, `MemoryManager`, `PromptManager`, and `LLMProvider` so a skill can call any of them without tight coupling to the Orchestrator.

### Registration

```python
skill_registry.register(HomeworkHelperSkill())
skill_registry.register(AINotesSkill())
skill_registry.register(FlashcardSkill())
# ... etc
```

Or via decorator (equivalent):
```python
@skill_registry.skill(name="homework_helper", triggers=[...])
class HomeworkHelperSkill(BaseSkill): ...
```

### Skill Lookup

```python
skill = skill_registry.find_by_intent(intent)  # returns BaseSkill | None
skill_registry.list_skills()                   # list[SkillDescriptor]
```

---

## 4. Planned Skills (6 of 8 functional modules have AI-driven skills)

> The 8 functional modules map to **6 AI skills** because Document Management and Study Planner do not require LLM reasoning for their core CRUD — they are Business Logic services that call the agent only for "auto-tag document topics" or similar secondary tasks.

### 4.1 HomeworkHelperSkill

| Property | Value |
|----------|-------|
| Name | `homework_helper` |
| Triggers | homework, problem, solve, stuck, step by step |
| Required tools | none (LLM-only for core; may use `CalculatorTool` later) |
| Input | `HomeworkInput { problem_text, prior_solution_ids?, subject? }` |
| Output | `HomeworkOutput { steps: list[Step], final_answer, confidence }` |
| Flow | 1. Prompt Manager fills homework template with `{problem_text}` + `{prior_solutions}` (from Memory). 2. LLM generates structured response. 3. Response parsed into steps via Pydantic. |

### 4.2 AINotesSkill

| Property | Value |
|----------|-------|
| Name | `ai_notes` |
| Triggers | notes, summarize, outline, key points, study guide |
| Required tools | `PDFParserTool` (if source is document), `ChunkRetrieverTool` (for long docs) |
| Input | `NotesInput { source_text?, document_id?, style: Literal["concise","detailed","exam_focused"] }` |
| Output | `NotesOutput { title, sections: list[Section], key_terms: list[Term], predicted_questions: list[str]? }` |
| Flow | 1. If `document_id`, call `PDFParserTool` to get text. 2. For long docs, chunk and retrieve relevant pieces. 3. Prompt Manager fills notes template with style + source text. 4. LLM generates structured notes. |

### 4.3 FlashcardSkill

| Property | Value |
|----------|-------|
| Name | `flashcards` |
| Triggers | flashcard, flash cards, review cards, active recall |
| Required tools | `SRSCalculatorTool` (update intervals), none for generation |
| Input | `FlashcardInput { source_notes?, document_id?, count: int = 20, types: list[str] = ["QA","cloze"] }` |
| Output | `FlashcardOutput { cards: list[Flashcard], set_title }` |
| Flow | 1. Get source text from notes or document. 2. LLM generates cards with mixed types. 3. Cards validated against schema. 4. Initial SRS interval set via `SRSCalculatorTool`. |

### 4.4 TestPrepSkill

| Property | Value |
|----------|-------|
| Name | `test_prep` |
| Triggers | quiz, practice test, mock exam, exam questions, test myself |
| Required tools | `QuizGraderTool` (grade answers), `MasteryCalculatorTool` (update scores) |
| Input | `QuizInput { document_ids: list[int], num_questions: int, difficulty, question_types: list[str] }` |
| Output | `QuizOutput { questions: list[Question], explainer_per_question }` |
| Flow | 1. Retrieve relevant text chunks from documents. 2. LLM generates questions + distractors + explainers. 3. Grading tool auto-evaluates on submission. 4. Mastery scores updated via calculator. |

### 4.5 StudyPlannerSkill

| Property | Value |
|----------|-------|
| Name | `study_planner` |
| Triggers | plan my study, schedule, daily plan, when should I study |
| Required tools | none for core; may use `SRSAdderTool` to inject review sessions |
| Input | `PlannerInput { exams: list[Exam], daily_hours: int, weak_topics? }` |
| Output | `PlannerOutput { daily_tasks: list[Task], priority_rationale: str }` |
| Flow | 1. Business Logic already computes prioritization — skill adds the natural-language "rationale" paragraph via LLM. 2. Optionally injects due flashcards from Memory Manager. |

### 4.6 TutorSkill (covers AI Tutor + Progress Analysis recommendations)

| Property | Value |
|----------|-------|
| Name | `ai_tutor` |
| Triggers | tutor, explain, why, chat, confused, I don't get it |
| Required tools | `SemanticRetrieverTool` (fetch prior notes), `MasteryCalculatorTool` (record signals) |
| Input | `TutorInput { message, conversation_id?, simplify?: bool, subject? }` |
| Output | `TutorOutput { response, follow_up_question, cited_sources: list[SourceRef] }` |
| Flow | 1. Fetch conversation history from Memory. 2. Semantic retrieval finds relevant prior notes/flashcards/homework. 3. Prompt Manager fills tutor template with conversation + sources + simplify flag. 4. LLM responds. 5. Mastery signal logged (student asked "explain simpler" → weak signal). |

---

## 5. Tool Registry

### Tool Definition

Every tool implements a `BaseTool`:

```python
class BaseTool(ABC):
    name: str                       # e.g., "pdf_parser"
    description: str                # "Extract text from a PDF file"
    input_schema: type[BaseModel]
    output_schema: type[BaseModel]

    @abstractmethod
    async def run(self, input: BaseModel) -> BaseModel: ...
```

### Tool Catalog (planned)

| Tool | Purpose | Input | Output |
|------|---------|-------|--------|
| `pdf_parser` | Extract text from a PDF file stored on disk | `{ file_path }` | `{ pages: list[str], word_count }` |
| `text_chunker` | Split long text into overlapping chunks for retrieval | `{ text, chunk_size=1000, overlap=100 }` | `{ chunks: list[Chunk] }` |
| `semantic_retriever` | Find prior notes/homework/flashcards relevant to a query | `{ query, top_k=5 }` | `{ results: list[RetrievedItem] }` |
| `srs_calculator` | Compute next-review date given current interval and recall | `{ last_interval_days, remembered: bool }` | `{ next_interval_days, next_review_date }` |
| `quiz_grader` | Compare student MCQ/TF answer to correct; compute partial score for short-answer | `{ question_id, student_answer, correct_answer, type }` | `{ correct: bool, score: float, feedback: str }` |
| `mastery_calculator` | Update topic mastery score from quiz, flashcard, or tutor signal | `{ topic, signal_type, signal_value }` | `{ new_mastery: float }` |
| `spaced_repetition_scheduler` | Insert due flashcards into a daily plan | `{ plan_date }` | `{ review_tasks: list[Task] }` |
| `exam_prioritizer` | Rank exams by urgency = days_until_exam × difficulty | `{ exams: list[Exam] }` | `{ ranked: list[RankedExam] }` |
| `disclaimer_injector` | Post-processing: append the AI disclaimer to any generated content | `{ content }` | `{ content_with_disclaimer }` |

All tools are **pure functions** given their inputs — they do not access the database directly (they go through Memory Manager if persistence is needed).

### Mockability

For testing, `ToolRegistry` accepts a `mock_map: dict[str, BaseTool]`. Unit tests pass in fake tools that return canned data, skipping external I/O (PDF parsing, DB calls).

---

## 6. Memory Manager

### Responsibilities

1. Read/write all agent-persistent state via SQLAlchemy.
2. Provide a semantic retrieval function (`get_relevant_context(query, top_k)`) that returns prior notes, flashcards, homework, and quiz results matching a query.
3. Serve as the single **context-injection** source for the Prompt Manager.

### Data Categories it owns

- User profile (one row)
- Conversation history (tutor, homework follow-ups)
- Document metadata
- Generated notes
- Flashcards + review history
- Quiz results
- Topic mastery scores
- Study plan + task state
- Raw agent memory blobs (generic `agent_memories` table for free-form context)

All of these map to tables defined in [database-design.md](database-design.md).

### Semantic Retrieval (P1)

For MVP, semantic retrieval is a **keyword + tag match** against document topic tags and key-terms fields. A proper embedding-based vector store is out of scope (would add a heavy dependency). This is explicitly documented as a known limitation.

---

## 7. Prompt Manager

### Responsibilities

1. **Load templates from disk.** Prompt templates live as `.txt` files (one per skill) in `app/prompts/`. Example: `homework_helper.txt`, `ai_notes.txt`, `tutor.txt`.
2. **Substitute placeholders** like `{problem_text}`, `{prior_solutions}`, `{system_disclaimer}` with actual values.
3. **Inject standard sections** — every prompt gets a system preamble reminding the LLM to show disclaimer, ask Socratic question (for tutor), or output JSON matching a schema.
4. **Support versioning.** Each template file can contain a header comment like `# version: 1.2`; the Orchestrator logs which version was used per execution.

### Example template structure

```
# app/prompts/homework_helper.txt
# version: 1.2
# system: You are a helpful university tutor. Show every step. If uncertain, say so.

User problem:
{problem_text}

Prior solutions that may help:
{prior_solutions}

Required output format (JSON):
{
  "steps": [{"label": "Step 1", "content": "..."}],
  "final_answer": "...",
  "confidence": 0.0-1.0
}

IMPORTANT: Confidence < 0.5 means you should add a caveat at the top.
```

Calling code:
```python
prompt = prompt_manager.render("homework_helper", {
    "problem_text": input.problem_text,
    "prior_solutions": memory_manager.get_relevant_context(input.problem_text)
})
```

---

## 8. LLM Provider Interface

### Abstract contract

```python
class LLMProvider(ABC):
    name: str                       # e.g., "mock", "openai_compatible"

    @abstractmethod
    async def complete(self, prompt: str, *,
                       model: str | None = None,
                       temperature: float = 0.2,
                       max_tokens: int | None = None) -> str: ...

    @abstractmethod
    async def complete_with_system(self, system: str, user: str, *,
                                   model: str | None = None,
                                   temperature: float = 0.2,
                                   max_tokens: int | None = None) -> str: ...
```

### Concrete implementations

| Provider | Purpose | Behavior |
|----------|---------|----------|
| `MockLLMProvider` | Unit tests + offline demo | Deterministic: hash of input → look up in a canned-response dictionary; if not found, return a structured placeholder response. No network calls. |
| `OpenAICompatibleProvider` | Real LLM usage | Calls `{LLM_API_BASE}/chat/completions` with standard OpenAI API schema. Supports any OpenAI-compatible endpoint (OpenAI, Ollama, Together, etc.). |

### Selection

```python
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")

def get_llm_provider() -> LLMProvider:
    if LLM_PROVIDER == "mock":
        return MockLLMProvider()
    if LLM_PROVIDER == "openai_compatible":
        return OpenAICompatibleProvider(
            api_key=os.environ["LLM_API_KEY"],
            base_url=os.environ.get("LLM_API_BASE"),
            model=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
        )
    raise ValueError(f"Unknown LLM provider: {LLM_PROVIDER}")
```

---

## 9. Agent Testability

Every component is designed for isolated unit tests:

| Component | How to test |
|-----------|-------------|
| Skill | Instantiate with fake ToolRegistry, fake MemoryManager, fake LLMProvider (mock). Assert output schema matches Pydantic model. |
| Tool | Direct call with mocked file paths, fake DB sessions. Assert output schema. |
| Orchestrator | Full pipeline with mock LLMProvider; verify intent routing, error handling, logging behavior. |
| Prompt Manager | Given a known template file and context dict, assert exact output string. |
| MockLLMProvider | Assert deterministic output for a given prompt hash. |

Integration tests run against the real SQLite DB and a real (but minimal) LLM endpoint if available.

---

## 10. Known Limitations (explicit design decisions)

| Limitation | Why acceptable for this project |
|------------|----------------------------------|
| No embedding-based vector store for semantic retrieval | Would add a heavy dependency (ChromaDB, FAISS). Keyword + tag match is fine for a single student's corpus. |
| Agent is not goal-driven — one skill per request | A multi-step planner would be fragile and hard to test. The Orchestrator supports only skill-level pipes defined at registration time. |
| Mock LLM returns canned, non-intelligent responses | Enough to test pipeline correctness; real provider is easy to swap for the demo. |
| No streaming responses | FastAPI streaming adds complexity. We wait for the full LLM response and show a loading spinner. |

"""Homework, notes, flashcards, quizzes, planner, progress routers."""
from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models import User
from app.routers.deps import get_current_user
from app.schemas.resource import (
    ExamsUpsertRequest,
    FlashcardGenerateRequest,
    FlashcardReviewRequest,
    FlashcardUpdateRequest,
    HomeworkStartRequest,
    NotesGenerateRequest,
    NotesUpdateRequest,
    QuizAttemptRequest,
    QuizGenerateRequest,
    TaskUpdateRequest,
)
from app.services.resource_services import (
    AgentLogService,
    AgentService,
    FlashcardService,
    HomeworkService,
    NotesService,
    PlannerService,
    ProgressService,
    QuizService,
)


def _deps():
    from app.database.connection import get_db
    from app.routers.deps import get_current_user
    return Depends(get_db), Depends(get_current_user)


# ---------- Homework ----------
homework_router = APIRouter(prefix="/api/homework", tags=["homework"])


@homework_router.post("")
async def start_homework(body: HomeworkStartRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await HomeworkService(db).start(user_id=u.id, body=body)


@homework_router.get("")
async def list_homework(page: int = 1, page_size: int = 20, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await HomeworkService(db).list(user_id=u.id, page=page, page_size=page_size)


@homework_router.get("/{conversation_id}")
async def get_homework(conversation_id: str, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await HomeworkService(db).get(user_id=u.id, conversation_id=conversation_id)


@homework_router.post("/{conversation_id}/follow-up")
async def follow_up_homework(body: HomeworkStartRequest, conversation_id: str, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await HomeworkService(db).follow_up(user_id=u.id, conversation_id=conversation_id, message=body.problem_text)


# ---------- Notes ----------
notes_router = APIRouter(prefix="/api/notes", tags=["notes"])


@notes_router.post("/generate", status_code=status.HTTP_201_CREATED)
async def generate_notes(body: NotesGenerateRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await NotesService(db).generate(user_id=u.id, body=body)


@notes_router.get("")
async def list_notes(page: int = 1, page_size: int = 20, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await NotesService(db).list(user_id=u.id, page=page, page_size=page_size)


@notes_router.get("/{note_id}")
async def get_note(note_id: int, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await NotesService(db).get(user_id=u.id, note_id=note_id)


@notes_router.put("/{note_id}")
async def update_note(note_id: int, body: NotesUpdateRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await NotesService(db).update(user_id=u.id, note_id=note_id, body=body)


@notes_router.delete("/{note_id}")
async def delete_note(note_id: int, db=Depends(get_db), u: User = Depends(get_current_user)):
    await NotesService(db).delete(user_id=u.id, note_id=note_id)
    return {"deleted": True}


# ---------- Flashcards ----------
flashcards_router = APIRouter(prefix="/api/flashcards", tags=["flashcards"])


@flashcards_router.post("/generate", status_code=status.HTTP_201_CREATED)
async def generate_flashcards(body: FlashcardGenerateRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await FlashcardService(db).generate(user_id=u.id, body=body)


@flashcards_router.get("/sets")
async def list_sets(page: int = 1, page_size: int = 20, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await FlashcardService(db).list_sets(user_id=u.id, page=page, page_size=page_size)


@flashcards_router.get("/sets/{set_id}")
async def get_set(set_id: int, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await FlashcardService(db).get_set(user_id=u.id, set_id=set_id)


@flashcards_router.get("/due")
async def list_due(db=Depends(get_db), u: User = Depends(get_current_user)):
    return await FlashcardService(db).list_due(user_id=u.id)


@flashcards_router.post("/{card_id}/review")
async def review_card(card_id: int, body: FlashcardReviewRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await FlashcardService(db).review(user_id=u.id, card_id=card_id, body=body)


@flashcards_router.patch("/{card_id}")
async def update_card(card_id: int, body: FlashcardUpdateRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await FlashcardService(db).update_card(user_id=u.id, card_id=card_id, body=body)


@flashcards_router.delete("/{card_id}")
async def delete_card(card_id: int, db=Depends(get_db), u: User = Depends(get_current_user)):
    await FlashcardService(db).delete_card(user_id=u.id, card_id=card_id)
    return {"deleted": True, "id": card_id}


@flashcards_router.delete("/sets/{set_id}")
async def delete_set(set_id: int, db=Depends(get_db), u: User = Depends(get_current_user)):
    await FlashcardService(db).delete_set(user_id=u.id, set_id=set_id)
    return {"deleted": True}


# ---------- Quizzes ----------
quizzes_router = APIRouter(prefix="/api/quizzes", tags=["quizzes"])


@quizzes_router.post("/generate", status_code=status.HTTP_201_CREATED)
async def generate_quiz(body: QuizGenerateRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await QuizService(db).generate(user_id=u.id, body=body)


@quizzes_router.get("")
async def list_quizzes(page: int = 1, page_size: int = 20, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await QuizService(db).list(user_id=u.id, page=page, page_size=page_size)


# NOTE: /attempts must be registered BEFORE /{quiz_id} so FastAPI's route
# matching prefers the literal "attempts" segment over the path parameter.
@quizzes_router.get("/attempts")
async def list_attempts(quiz_id: int | None = None, page: int = 1, page_size: int = 20, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await QuizService(db).list_attempts(user_id=u.id, quiz_id=quiz_id, page=page, page_size=page_size)


@quizzes_router.get("/{quiz_id}")
async def get_quiz(quiz_id: int, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await QuizService(db).get(user_id=u.id, quiz_id=quiz_id)


@quizzes_router.post("/{quiz_id}/attempt")
async def take_attempt(quiz_id: int, body: QuizAttemptRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await QuizService(db).take_attempt(user_id=u.id, quiz_id=quiz_id, body=body)


# ---------- Planner ----------
planner_router = APIRouter(prefix="/api/planner", tags=["planner"])


@planner_router.post("/exams")
async def upsert_exams(body: ExamsUpsertRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await PlannerService(db).upsert_exams(user_id=u.id, body=body)


@planner_router.get("/today")
async def get_today(db=Depends(get_db), u: User = Depends(get_current_user)):
    return await PlannerService(db).today(user_id=u.id)


@planner_router.get("/week")
async def get_week(db=Depends(get_db), u: User = Depends(get_current_user)):
    return await PlannerService(db).week(user_id=u.id)


@planner_router.patch("/tasks/{task_id}")
async def update_task(task_id: int, body: TaskUpdateRequest, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await PlannerService(db).update_task(user_id=u.id, task_id=task_id, body=body)


@planner_router.delete("/tasks/{task_id}")
async def delete_task(task_id: int, db=Depends(get_db), u: User = Depends(get_current_user)):
    await PlannerService(db).delete_task(user_id=u.id, task_id=task_id)
    return {"deleted": True, "id": task_id}


# ---------- Progress ----------
progress_router = APIRouter(prefix="/api/progress", tags=["progress"])


@progress_router.get("/topics")
async def list_topics(db=Depends(get_db), u: User = Depends(get_current_user)):
    return await ProgressService(db).topics(user_id=u.id)


@progress_router.get("/dashboard")
async def dashboard(db=Depends(get_db), u: User = Depends(get_current_user)):
    return await ProgressService(db).dashboard(user_id=u.id)


# ---------- Agent (invocation + tutor) ----------
agent_router = APIRouter(prefix="/api/agent", tags=["agent"])


@agent_router.get("/skills")
async def list_skills(db=Depends(get_db)):
    return await AgentService(db).list_skills()


@agent_router.post("/invoke")
async def invoke(body: dict, db=Depends(get_db), u: User = Depends(get_current_user)):
    from app.schemas.resource import AgentInvokeRequest
    req = AgentInvokeRequest.model_validate(body)
    return await AgentService(db).invoke(user_id=u.id, skill_name=req.skill_name, skill_input=req.skill_input)


@agent_router.post("/tutor")
async def tutor(body: dict, db=Depends(get_db), u: User = Depends(get_current_user)):
    message = body.get("message") or ""
    conversation_id = body.get("conversation_id")
    return await AgentService(db).tutor(user_id=u.id, message=message, conversation_id=conversation_id)


# ---------- Agent Logs ----------
logs_router = APIRouter(prefix="/api/logs/agent", tags=["logs"])


@logs_router.get("")
async def list_logs(skill_name: str | None = None, status: str | None = None, page: int = 1, page_size: int = 20, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await AgentLogService(db).list(user_id=u.id, skill_name=skill_name, status=status, page=page, page_size=page_size)


@logs_router.get("/{log_id}")
async def get_log(log_id: int, db=Depends(get_db), u: User = Depends(get_current_user)):
    return await AgentLogService(db).get(user_id=u.id, log_id=log_id)

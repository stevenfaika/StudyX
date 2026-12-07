"""ProgressDatabaseTool — read-only access to one student's learning records."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.agent.tool_registry import BaseTool
from app.agent.tools.common import DbToolInput, require_db, require_user_id
from app.repositories.resource_repositories import (
    FlashcardRepository,
    PlannerRepository,
    ProgressRepository,
    QuizRepository,
)


class ProgressInput(DbToolInput):
    action: Literal[
        "collect", "quiz_scores", "completed_tasks", "learning_progress", "activity"
    ] = "collect"
    limit: int = Field(default=200, ge=1, le=500)


class ProgressDatabaseTool(BaseTool):
    name = "progress_db"
    description = (
        "Retrieves the authenticated student's own quiz scores, completed tasks, "
        "mastery records, and study activity, with basic statistics."
    )
    input_schema = ProgressInput
    timeout_seconds = 15.0

    async def run(self, payload: ProgressInput) -> dict:
        db = require_db(payload)
        user_id = require_user_id(payload)

        if payload.action == "quiz_scores":
            attempts, total = await QuizRepository(db).list_attempts(
                user_id, page=1, page_size=payload.limit
            )
            return {
                "total": total,
                "attempts": [
                    {
                        "attempt_id": attempt.id,
                        "quiz_id": attempt.quiz_id,
                        "score_percentage": attempt.score_percentage,
                        "completed_at": attempt.created_at.isoformat()
                        if attempt.created_at
                        else None,
                    }
                    for attempt in attempts
                ],
            }

        tasks = await PlannerRepository(db).list_tasks_for_user(user_id, limit=500)
        if payload.action == "completed_tasks":
            completed = [task for task in tasks if task.status == "completed"]
            return {
                "total_tasks": len(tasks),
                "completed_tasks": len(completed),
                "tasks": [
                    {
                        "task_id": task.id,
                        "date": task.task_date.isoformat(),
                        "title": task.title,
                        "duration_minutes": task.duration_minutes,
                    }
                    for task in completed
                ],
            }

        topics = await ProgressRepository(db).list_for_user(user_id)
        if payload.action == "learning_progress":
            return {
                "topics": [
                    {
                        "topic": row.topic,
                        "mastery_score": row.mastery_score,
                        "total_quizzes_taken": row.total_quizzes_taken,
                        "total_flashcard_reviews": row.total_flashcard_reviews,
                    }
                    for row in topics
                ]
            }

        attempts, attempt_total = await QuizRepository(db).list_attempts(
            user_id, page=1, page_size=payload.limit
        )
        card_sets, set_total = await FlashcardRepository(db).list_sets(
            user_id, page=1, page_size=100
        )

        completed_tasks = sum(1 for task in tasks if task.status == "completed")
        completion_rate = round((completed_tasks / len(tasks)) * 100.0, 1) if tasks else None
        avg_mastery = (
            round(sum(row.mastery_score for row in topics) / len(topics), 1) if topics else None
        )
        avg_quiz = (
            round(sum(attempt.score_percentage for attempt in attempts) / len(attempts), 1)
            if attempts
            else None
        )
        best_quiz = round(max(attempt.score_percentage for attempt in attempts), 1) if attempts else None
        reviews = sum(row.total_flashcard_reviews for row in topics)

        metrics = {
            "average_mastery": avg_mastery,
            "average_quiz_score": avg_quiz,
            "best_quiz_score": best_quiz,
            "composite_indicator": self._composite(avg_mastery, avg_quiz, completion_rate),
            "tasks_completed": completed_tasks,
            "tasks_total": len(tasks),
            "task_completion_rate": completion_rate,
            "flashcard_sets": set_total,
            "flashcard_reviews": reviews,
            "quiz_attempts": attempt_total,
            "topics_tracked": len(topics),
        }
        data_points = len(topics) + attempt_total + len(tasks) + set_total

        if payload.action == "activity":
            return {
                "data_points": data_points,
                "metrics": metrics,
                "study_activity": {
                    "quiz_attempts": attempt_total,
                    "tasks_completed": completed_tasks,
                    "tasks_total": len(tasks),
                    "flashcard_sets": set_total,
                    "flashcard_reviews": reviews,
                },
            }

        return {
            "data_points": data_points,
            "insufficient_data": data_points == 0,
            "metrics": metrics,
            "strong_topics": sorted(row.topic for row in topics if row.mastery_score >= 70),
            "weak_topics": sorted(row.topic for row in topics if row.mastery_score < 50),
            "topics": [
                {
                    "topic": row.topic,
                    "mastery_score": row.mastery_score,
                    "total_quizzes_taken": row.total_quizzes_taken,
                    "total_flashcard_reviews": row.total_flashcard_reviews,
                }
                for row in topics
            ],
            "flashcard_sets": set_total,
            "quiz_attempts": attempt_total,
        }

    @staticmethod
    def _composite(
        avg_mastery: float | None,
        avg_quiz: float | None,
        completion_rate: float | None,
    ) -> float | None:
        components = [(avg_mastery, 0.5), (avg_quiz, 0.3), (completion_rate, 0.2)]
        available = [(value, weight) for value, weight in components if value is not None]
        if not available:
            return None
        total_weight = sum(weight for _, weight in available)
        return round(sum(value * weight for value, weight in available) / total_weight, 1)

"""Skill 6 — learning progress analysis from the student's own records.

Every number in the report is computed from persisted rows belonging to the
authenticated student. When there is not enough data, the skill says so instead
of estimating scores or study hours.
"""
from __future__ import annotations

from app.agent.context import SkillContext
from app.agent.exceptions import LLMProviderError
from app.agent.intent_classifier import Intents
from app.agent.skill_registry import BaseSkill
from app.agent.skills.common import (
    call_llm,
    call_tool,
    memory_source_refs,
    used_tools,
)
from app.agent.state import SkillResult
from app.agent.tools.progress_db import ProgressDatabaseTool


class ProgressAnalysisSkill(BaseSkill):
    name = "progress_analysis"
    description = (
        "Analyses the authenticated student's saved mastery, quiz attempts, "
        "study tasks, and flashcard reviews, then reports strengths, weak "
        "topics, and practical next steps."
    )
    supported_intents = (Intents.ANALYZE_PROGRESS,)

    def validate_input(self, message: str) -> None:
        super().validate_input(message)

    async def execute(self, context: SkillContext) -> SkillResult:
        data = await call_tool(
            context,
            "progress_db",
            {"user_id": context.user_id, "db": context.db, "action": "collect"},
            fallback_tool=ProgressDatabaseTool(),
        )
        topics = data["topics"]
        metrics = data["metrics"]
        data_points = data["data_points"]
        strong_topics = data["strong_topics"]
        weak_topics = data["weak_topics"]
        set_total = data["flashcard_sets"]
        attempt_total = data["quiz_attempts"]

        if data["insufficient_data"]:
            return SkillResult(
                text=(
                    "## Progress analysis\n\n"
                    "**Not enough data yet.** I could not find any mastery records, "
                    "quiz attempts, study tasks, or flashcard sets for your account, "
                    "so I will not estimate a score or invent study hours.\n\n"
                    "To unlock progress analysis:\n"
                    "1. Generate and take a practice quiz (answers are recorded).\n"
                    "2. Create flashcards and review a few cards.\n"
                    "3. Create a study plan and mark tasks complete.\n\n"
                    "Ask me again once you have a little activity."
                ),
                source_refs=memory_source_refs(context),
                metadata={
                    "provider": context.llm.name,
                    "data_points": 0,
                    "insufficient_data": True,
                },
                tools_used=used_tools(context, "progress_db"),
            )

        completed_tasks = metrics["tasks_completed"]
        total_tasks = metrics["tasks_total"]
        completion_rate = metrics["task_completion_rate"]
        avg_mastery = metrics["average_mastery"]
        avg_quiz = metrics["average_quiz_score"]
        best_quiz = metrics["best_quiz_score"]
        reviews = metrics["flashcard_reviews"]
        composite = metrics["composite_indicator"]
        tools_used = used_tools(context, "progress_db")

        lines = [
            "## Progress analysis",
            "_Data source: only your own saved StudyX records. Nothing here is estimated._",
            "",
            "### Headline",
        ]
        if composite is not None:
            lines.append(
                f"- StudyX composite indicator: **{composite}/100** "
                "(defined by StudyX; not an official grade)"
            )
        lines += [
            f"- Topics tracked: {len(topics)}",
            f"- Quiz attempts recorded: {attempt_total}",
            f"- Study tasks: {completed_tasks}/{total_tasks} completed"
            if total_tasks
            else "- Study tasks: none created yet",
            f"- Flashcard sets: {set_total} (reviews recorded: {reviews})",
            "",
            "### Knowledge by topic",
        ]
        if topics:
            for row in topics:
                lines.append(
                    f"- **{row['topic']}**: mastery {row['mastery_score']:.1f}/100, "
                    f"quizzes {row['total_quizzes_taken']}, "
                    f"card reviews {row['total_flashcard_reviews']}"
                )
            lines.append("")
            lines.append(
                f"- Strong topics (>=70): {', '.join(strong_topics) if strong_topics else 'none yet'}"
            )
            lines.append(
                f"- Needs work (<50): {', '.join(weak_topics) if weak_topics else 'none'}"
            )
        else:
            lines.append("- No per-topic mastery records yet.")

        lines += ["", "### Quiz activity"]
        if avg_quiz is None:
            lines.append("- No quiz attempts recorded, so no average score is reported.")
        else:
            lines.append(f"- Average score: **{avg_quiz}%**")
            lines.append(f"- Best score: {best_quiz}%")
            lines.append(f"- Attempts: {attempt_total}")

        lines += ["", "### Recommendations"]
        recommendations = self._recommendations(
            weak_topics=weak_topics,
            attempt_total=attempt_total,
            completion_rate=completion_rate,
            completed_tasks=completed_tasks,
            total_tasks=total_tasks,
            set_total=set_total,
            reviews=reviews,
        )
        lines += [f"{index}. {text}" for index, text in enumerate(recommendations, start=1)]

        preferences = [
            item.content
            for item in context.memory
            if item.memory_type == "learning_preference"
        ]
        if preferences:
            lines += ["", "### How you prefer to study"]
            lines += [f"- {preference}" for preference in preferences[:5]]
            lines += [
                "",
                "_These come from memories you saved. Turn personalization off in "
                "Settings to stop using them._",
            ]

        warnings = []
        if context.llm.name != "mock":
            try:
                _, response = await call_llm(
                    context,
                    extra_instructions=(
                        "Write 2-3 sentences of coaching feedback for the student. "
                        "Use ONLY these exact figures and never invent numbers: "
                        f"average mastery={avg_mastery}, average quiz={avg_quiz}, "
                        f"completed tasks={completed_tasks}/{total_tasks}, "
                        f"weak topics={weak_topics}. If a figure is None, say the data "
                        "is not available."
                    ),
                    temperature=0.3,
                )
                if response.text.strip():
                    lines += ["", "### Coaching notes", response.text.strip()]
            except LLMProviderError:
                warnings.append("The coaching narrative was unavailable; the factual report is shown.")

        return SkillResult(
            text="\n".join(lines),
            source_refs=memory_source_refs(context),
            warnings=warnings,
            metadata={
                "provider": context.llm.name,
                "data_points": data_points,
                "insufficient_data": False,
                "metrics": metrics,
                "strong_topics": strong_topics,
                "weak_topics": weak_topics,
            },
            tools_used=tools_used,
        )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _recommendations(
        *,
        weak_topics: list[str],
        attempt_total: int,
        completion_rate: float | None,
        completed_tasks: int,
        total_tasks: int,
        set_total: int,
        reviews: int,
    ) -> list[str]:
        recommendations: list[str] = []
        if weak_topics:
            recommendations.append(
                f"Schedule extra review for: {', '.join(weak_topics[:3])}."
            )
        if attempt_total == 0:
            recommendations.append(
                "Take a practice quiz so mastery can be measured from real answers."
            )
        if completion_rate is not None and completion_rate < 60:
            recommendations.append(
                f"You have completed {completed_tasks}/{total_tasks} tasks "
                f"({completion_rate}%); try splitting each task into 20-minute blocks."
            )
        if set_total == 0:
            recommendations.append(
                "Create a flashcard set from your notes to start spaced review."
            )
        elif reviews == 0:
            recommendations.append(
                "Your flashcard sets have no reviews yet; start with the cards due today."
            )
        if not recommendations:
            recommendations.append(
                "Keep the current rhythm and re-run this analysis after your next quiz."
            )
        return recommendations[:5]

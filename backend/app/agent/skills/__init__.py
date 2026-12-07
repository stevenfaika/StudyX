"""Concrete study skills and the default skill registry builder.

Step 4 shipped the pipeline plus a single general-question skill. Step 5 adds
the six study skills required by the product requirements. Registering them
here is the only wiring change needed — the orchestrator is untouched.
"""
from __future__ import annotations

from app.agent.skill_registry import SkillRegistry
from app.agent.skills.ai_notes import AINotesSkill
from app.agent.skills.flashcards import FlashcardSkill
from app.agent.skills.general import GeneralQuestionSkill
from app.agent.skills.homework_helper import HomeworkHelperSkill
from app.agent.skills.progress_analysis import ProgressAnalysisSkill
from app.agent.skills.study_planner import StudyPlannerSkill
from app.agent.skills.test_prep import TestPrepSkill

__all__ = [
    "AINotesSkill",
    "FlashcardSkill",
    "GeneralQuestionSkill",
    "HomeworkHelperSkill",
    "ProgressAnalysisSkill",
    "StudyPlannerSkill",
    "TestPrepSkill",
    "build_default_skill_registry",
]


def build_default_skill_registry() -> SkillRegistry:
    """Registry containing every skill available to the orchestrator."""
    registry = SkillRegistry()
    registry.register(HomeworkHelperSkill())
    registry.register(AINotesSkill())
    registry.register(FlashcardSkill())
    registry.register(TestPrepSkill())
    registry.register(StudyPlannerSkill())
    registry.register(ProgressAnalysisSkill())
    # General question remains the safe fallback for tutor/document/general intents.
    registry.register(GeneralQuestionSkill())
    return registry

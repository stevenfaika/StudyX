"""Concrete agent tools and the default registry builder."""
from __future__ import annotations

from app.agent.prompt_manager import PromptManager
from app.agent.providers.base import LLMProvider
from app.agent.tool_registry import BaseTool, ToolInfo, ToolRegistry
from app.agent.tools.calculator import CalculatorTool
from app.agent.tools.document_search import DocumentSearchTool
from app.agent.tools.file_manager import FileManagerTool
from app.agent.tools.flashcard_tool import FlashcardTool
from app.agent.tools.pdf_reader import PDFReaderTool
from app.agent.tools.progress_db import ProgressDatabaseTool
from app.agent.tools.quiz_generator import QuizGeneratorTool
from app.agent.tools.study_plan_tool import StudyPlanTool
from app.agent.tools.web_search import (
    SearchProvider,
    UnavailableSearchProvider,
    WebSearchTool,
    build_search_provider,
)

__all__ = [
    "BaseTool",
    "CalculatorTool",
    "DocumentSearchTool",
    "FileManagerTool",
    "FlashcardTool",
    "PDFReaderTool",
    "ProgressDatabaseTool",
    "QuizGeneratorTool",
    "SearchProvider",
    "StudyPlanTool",
    "ToolInfo",
    "ToolRegistry",
    "WebSearchTool",
    "build_default_tool_registry",
]


def build_default_tool_registry(
    *,
    provider: LLMProvider | None = None,
    prompt_manager: PromptManager | None = None,
    search_provider: SearchProvider | None = None,
) -> ToolRegistry:
    """Register all nine tools. Duplicate names are rejected by the registry."""
    registry = ToolRegistry()
    registry.register(PDFReaderTool())
    registry.register(DocumentSearchTool())
    registry.register(CalculatorTool())
    registry.register(
        WebSearchTool(
            provider=search_provider
            or build_search_provider()
            or UnavailableSearchProvider()
        )
    )
    registry.register(FlashcardTool())
    registry.register(
        QuizGeneratorTool(provider=provider, prompt_manager=prompt_manager)
    )
    registry.register(StudyPlanTool())
    registry.register(ProgressDatabaseTool())
    registry.register(FileManagerTool())
    return registry

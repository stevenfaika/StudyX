"""Skill 1 — step-by-step homework help.

The skill never presents an uncertain answer as verified. It labels heuristic
subject detection, separates assumptions from facts, and refuses to invent a
worked solution when no real model is configured.
"""
from __future__ import annotations

import logging
import re

from app.agent.context import MemoryItem, SkillContext
from app.agent.exceptions import AgentValidationError
from app.agent.intent_classifier import Intents
from app.agent.skill_registry import BaseSkill
from app.agent.skills.common import (
    MOCK_BANNER,
    call_llm,
    call_tool,
    fallback_warnings,
    memory_source_refs,
    one_line,
    require_db,
    used_tools,
)
from app.agent.state import SkillResult
from app.agent.tools.calculator import CalculatorTool
from app.agent.tools.document_search import DocumentSearchTool
from app.agent.tools.web_search import WebSearchTool
from app.repositories.resource_repositories import HomeworkRepository

logger = logging.getLogger("studyx.agent.skills.homework")

_HINT_ONLY_RE = re.compile(
    r"hint only|just a hint|only hints?|don'?t (?:give|tell|show) me the answer|"
    r"without (?:the |a )?(?:full )?solution|guide me",
    re.IGNORECASE,
)
_CALC_HINT_RE = re.compile(r"\b(calculate|compute|evaluate|what is|solve)\b", re.IGNORECASE)
_BASIC_EXPR_RE = re.compile(
    r"[-+]?\d+(?:\.\d+)?(?:\s*[+\-*/%^]\s*[-+]?\d+(?:\.\d+)?)+"
)
_PERCENT_OF_RE = re.compile(r"\d+(?:\.\d+)?\s*%\s*of\s+\d+(?:\.\d+)?", re.IGNORECASE)
_WEB_RE = re.compile(
    r"\b(search the web|web search|look (?:it |this )?up online|search online)\b",
    re.IGNORECASE,
)

_SUBJECT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Mathematics": (
        "derivative", "integral", "equation", "algebra", "calculus", "geometry",
        "matrix", "probability", "solve for", "theorem", "polynomial", "limit",
    ),
    "Programming": (
        "code", "python", "java", "javascript", "function", "algorithm", "bug",
        "recursion", "complexity", "c++", "compile", "array", "loop",
    ),
    "Science": (
        "physics", "chemistry", "biology", "force", "velocity", "cell", "atom",
        "reaction", "photosynthesis", "energy", "circuit", "molecule",
    ),
}

_HOMEWORK_INSTRUCTIONS = (
    "Answer as a homework coach. Use this structure:\n"
    "1. Restate the problem in your own words.\n"
    "2. List what is given and what must be found.\n"
    "3. Give a step-by-step solution and explain the reasoning for each step.\n"
    "4. Label every assumption as 'Assumption:' and every verified given as 'Fact:'.\n"
    "5. If something is uncertain, write 'I am not certain about ...' instead of guessing.\n"
    "6. Never call an answer 'verified' unless the student supplied a way to verify it.\n"
    "Support mathematics, programming, science, and general academic questions."
)


class HomeworkHelperSkill(BaseSkill):
    name = "homework_helper"
    description = (
        "Explains homework problems step by step, offering hints first when "
        "requested and separating assumptions from facts."
    )
    supported_intents = (Intents.HOMEWORK_HELP,)

    def validate_input(self, message: str) -> None:
        super().validate_input(message)
        if len(message.strip()) < 5:
            raise AgentValidationError(
                "Please describe the homework problem in a little more detail."
            )

    async def execute(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        hint_only = bool(options.get("hint_only")) or bool(
            _HINT_ONLY_RE.search(context.message)
        )
        subject = self._detect_subject(context.message)
        warnings = fallback_warnings(context)
        invoked: list[str] = []
        extra_context: list[MemoryItem] = []

        calculation = await self._maybe_calculate(context, options, warnings, invoked)
        await self._maybe_search_documents(context, options, extra_context, warnings, invoked)
        web_sources = await self._maybe_search_web(
            context, options, extra_context, warnings, invoked
        )

        session_id = await self._record_session(context, subject)
        if session_id is None and context.db is not None:
            warnings.append("The homework session could not be saved, but the answer is still shown.")

        if context.llm.name == "mock":
            text = self._fallback_text(context.message, subject, hint_only, calculation)
            return SkillResult(
                text=text,
                source_refs=memory_source_refs(context),
                warnings=warnings,
                metadata={
                    "provider": context.llm.name,
                    "subject": subject,
                    "hint_only": hint_only,
                    "homework_session_id": session_id,
                    "fallback": True,
                    "calculation": calculation,
                },
                tools_used=invoked,
            )

        instructions = _HOMEWORK_INSTRUCTIONS
        if hint_only:
            instructions += (
                "\n7. The student explicitly asked for hints only: give 1–3 progressive "
                "hints and stop before the final answer."
            )
        instructions += f"\nHeuristic subject detection (may be wrong): {subject}."
        if calculation:
            instructions += (
                "\nA local calculator verified this arithmetic (treat it as a Fact and "
                f"do not contradict it): {calculation['expression']} = {calculation['result']}."
            )

        bundle, response = await call_llm(
            context,
            extra_instructions=instructions,
            temperature=0.2,
            extra_context=extra_context,
        )

        return SkillResult(
            text=response.text,
            source_refs=memory_source_refs(context),
            warnings=warnings,
            metadata={
                "prompt_sent": bundle.user,
                "prompt_version": bundle.version,
                "raw_llm_output": response.text,
                "llm_model": response.model,
                "llm_latency_ms": response.latency_ms,
                "provider": context.llm.name,
                "subject": subject,
                "hint_only": hint_only,
                "homework_session_id": session_id,
                "fallback": False,
                "calculation": calculation,
                "web_sources": web_sources,
            },
            tools_used=invoked,
        )

    # ------------------------------------------------------------------
    # Tool use (only when the request needs it)
    # ------------------------------------------------------------------
    async def _maybe_calculate(self, context, options, warnings, invoked):
        expression = str(options.get("expression") or "").strip()
        if not expression and _CALC_HINT_RE.search(context.message):
            match = _PERCENT_OF_RE.search(context.message) or _BASIC_EXPR_RE.search(
                context.message
            )
            expression = match.group(0) if match else ""
        if not expression:
            return None
        try:
            result = await call_tool(
                context,
                "calculator",
                {"expression": expression},
                fallback_tool=CalculatorTool(),
            )
        except Exception:  # noqa: BLE001 — invalid arithmetic must not break the answer
            warnings.append("The calculator could not evaluate the arithmetic in the request.")
            return None
        if "calculator" in context.tools:
            invoked.append("calculator")
        return result

    async def _maybe_search_documents(self, context, options, extra_context, warnings, invoked):
        query = str(options.get("document_query") or "").strip()
        if not query:
            return
        try:
            found = await call_tool(
                context,
                "document_search",
                {
                    "user_id": context.user_id,
                    "db": context.db,
                    "query": query,
                    "limit": 3,
                },
                fallback_tool=DocumentSearchTool(),
            )
        except Exception:  # noqa: BLE001
            warnings.append("Your documents could not be searched for this request.")
            return
        if "document_search" in context.tools:
            invoked.append("document_search")
        results = found.get("results", [])
        if not results:
            warnings.append("No matching passages were found in your documents.")
            return
        for index, item in enumerate(results):
            extra_context.append(
                MemoryItem(
                    id=-(index + 1),
                    category="document_excerpt",
                    content=(
                        f"{item['document_name']} (page {item['page'] or 'n/a'}): "
                        f"{item['snippet']}"
                    ),
                    topic_tags=[],
                    importance=2,
                )
            )

    async def _maybe_search_web(self, context, options, extra_context, warnings, invoked) -> list[str]:
        wants_web = bool(options.get("use_web")) or bool(_WEB_RE.search(context.message))
        if not wants_web:
            return []
        query = str(options.get("web_query") or context.message).strip()[:300]
        try:
            found = await call_tool(
                context,
                "web_search",
                {"query": query, "max_results": 3},
                fallback_tool=WebSearchTool(),
            )
        except Exception:  # noqa: BLE001
            warnings.append("Web search failed; no external results were used.")
            return []
        if not found.get("available"):
            warnings.append(found.get("message") or "Web search is not configured.")
            return []
        if "web_search" in context.tools:
            invoked.append("web_search")
        sources: list[str] = []
        for index, item in enumerate(found.get("results", [])):
            sources.append(item["url"])
            extra_context.append(
                MemoryItem(
                    id=-(100 + index),
                    category="web_result",
                    content=f"{item['title']} ({item['url']}): {item['snippet']}",
                    topic_tags=[],
                    importance=1,
                )
            )
        if not sources:
            warnings.append("The web search provider returned no results.")
        return sources

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _detect_subject(message: str) -> str:
        lowered = (message or "").lower()
        scores: dict[str, int] = {}
        for subject, words in _SUBJECT_KEYWORDS.items():
            scores[subject] = sum(1 for word in words if word in lowered)
        best = max(scores.items(), key=lambda pair: pair[1])
        return best[0] if best[1] > 0 else "General academic"

    def _fallback_text(self, message: str, subject: str, hint_only: bool, calculation=None) -> str:
        mode = "hints only" if hint_only else "a full worked solution"
        calc_line = ""
        if calculation:
            calc_line = (
                f"\n**Calculator (verified locally):** "
                f"{calculation['expression']} = {calculation['result']}\n"
            )
        return (
            "## Homework help\n\n"
            f"{MOCK_BANNER}\n\n"
            f"**Detected subject (heuristic):** {subject}\n"
            f"{calc_line}\n"
            "**What I can do without a real AI model**\n"
            f"- Restate the problem: \"{one_line(message, 200)}\"\n"
            "- Split the problem into given information, unknowns, and constraints.\n"
            "- Suggest a solving strategy from the detected subject area.\n\n"
            f"I did **not** generate {mode}. Producing an actual solution requires a real "
            "LLM provider; returning a plausible-looking answer without one would be "
            "fabrication.\n\n"
            "**To get a full explanation:** configure `LLM_PROVIDER=openai_compatible` "
            "(with `LLM_API_KEY` and `LLM_API_BASE`) and ask again."
        )

    async def _record_session(self, context: SkillContext, subject: str) -> int | None:
        """Persist the homework session for the authenticated student."""
        if context.db is None:
            return None
        conversation_id = (context.conversation_id or context.request_id)[:64]
        try:
            session = await HomeworkRepository(require_db(context)).create(
                user_id=context.user_id,
                conversation_id=conversation_id,
                problem_text=context.message,
                subject=subject,
            )
            return session.id
        except Exception:  # noqa: BLE001 — session tracking must not break the answer
            logger.warning(
                "Could not persist homework session for user %s",
                context.user_id,
                exc_info=True,
            )
            try:
                await context.db.rollback()
            except Exception:  # noqa: BLE001
                logger.debug("Rollback after failed homework session also failed", exc_info=True)
            return None

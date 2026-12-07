"""Minimal general-question skill.

This is intentionally the ONLY concrete skill shipped in Step 4. It exists to
prove the orchestrator pipeline (intent → skill → prompt → provider → validate
→ log) end to end. The six full study skills arrive in a later step.
"""
from __future__ import annotations

from app.agent.context import SkillContext
from app.agent.intent_classifier import Intents
from app.agent.skill_registry import BaseSkill
from app.agent.state import SkillResult


class GeneralQuestionSkill(BaseSkill):
    name = "general_question"
    description = "Answers general, tutoring, and document-grounded questions using the LLM provider."
    supported_intents = (
        Intents.GENERAL_QUESTION,
        Intents.TUTOR_QUESTION,
        Intents.DOCUMENT_QUESTION,
    )

    async def execute(self, context: SkillContext) -> SkillResult:
        bundle = context.prompts.build_prompt(
            intent=context.intent,
            user_message=context.message,
            context_items=context.memory,
        )

        llm_response = await context.llm.generate(
            prompt=bundle.user,
            system=bundle.system,
            temperature=0.2,
        )

        warnings: list[str] = []
        if context.llm.name == "mock":
            warnings.append("Response produced by MockProvider — no real LLM was called.")

        source_refs = [f"memory:{item.id}" for item in context.memory]

        return SkillResult(
            text=llm_response.text,
            tools_used=[],
            source_refs=source_refs,
            # Document-grounded answers should cite sources; for this step the
            # general skill only cites memory, so we do not hard-require them.
            requires_sources=False,
            warnings=warnings,
            metadata={
                "prompt_sent": bundle.user,
                "prompt_version": bundle.version,
                "raw_llm_output": llm_response.text,
                "llm_model": llm_response.model,
                "llm_latency_ms": llm_response.latency_ms,
                "memory_items_used": len(context.memory),
            },
        )

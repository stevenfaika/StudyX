"""Skill 2 — structured study notes from supplied material.

Notes are generated only from material the student supplies (plain text or an
uploaded document's extracted chunks). When only the deterministic mock
provider is configured, the skill builds a mechanical outline that quotes the
source instead of inventing content.
"""
from __future__ import annotations

import logging
import math
import re

from app.agent.context import SkillContext
from app.agent.exceptions import AgentError, AgentValidationError, SkillUnavailableError
from app.agent.intent_classifier import Intents
from app.agent.skill_registry import BaseSkill
from app.agent.skills.common import (
    MOCK_BANNER,
    call_llm,
    call_tool,
    fallback_warnings,
    keywords,
    memory_source_refs,
    one_line,
    require_db,
    sentences,
    strip_command_prefix,
    used_tools,
)
from app.agent.state import SkillResult
from app.agent.tools.document_search import DocumentSearchTool
from app.agent.tools.pdf_reader import PDFReaderTool
from app.repositories.document_repository import DocumentRepository
from app.repositories.resource_repositories import NotesRepository

logger = logging.getLogger("studyx.agent.skills.notes")

_PREFIX_RE = re.compile(
    r"^\s*(?:please\s+)?(?:generate|make|create|write|produce|summarise|summarize)\s+"
    r"(?:me\s+)?(?:some\s+)?(?:study\s+)?notes?\s*(?:from|on|about|for)?\s*",
    re.IGNORECASE,
)

_NOTE_INSTRUCTIONS = (
    "Write study notes using ONLY the supplied source material. "
    "Return markdown with: a clear `# Title`, `## Overview`, "
    "`## Key concepts and definitions`, `## Structured outline` (use ### "
    "subheadings), `## Summary`, and `## Revision points`. "
    "Highlight important definitions. Preserve important facts from the source. "
    "Never add facts that are not supported by the source; omit anything you "
    "cannot support."
)


class AINotesSkill(BaseSkill):
    name = "ai_notes"
    description = (
        "Generates organized study notes (title, key concepts, headings, "
        "summary, revision points) from supplied text or an uploaded document."
    )
    supported_intents = (Intents.GENERATE_NOTES,)

    def validate_input(self, message: str) -> None:
        super().validate_input(message)

    async def execute(self, context: SkillContext) -> SkillResult:
        options = context.options or {}
        source, document_id, topic, source_kind, tools_used = await self._resolve_source(context)
        if len(source.strip()) < 60:
            raise SkillUnavailableError(
                "Notes need real study material. Paste at least a short passage "
                "(60+ characters) or use an uploaded document that has extracted text."
            )

        title = (options.get("title") or topic or "Study Notes").strip()[:200]
        warnings = fallback_warnings(context)

        if context.llm.name == "mock":
            content = self._deterministic_notes(source, title, topic)
            metadata = {
                "provider": context.llm.name,
                "source_kind": source_kind,
                "fallback": True,
                "key_terms": keywords(source, 8),
            }
        else:
            bundle, response = await call_llm(
                context, extra_instructions=_NOTE_INSTRUCTIONS, temperature=0.2
            )
            content = response.text
            title = self._title_from_markdown(content, title)
            metadata = {
                "prompt_sent": bundle.user,
                "prompt_version": bundle.version,
                "raw_llm_output": response.text,
                "llm_model": response.model,
                "llm_latency_ms": response.latency_ms,
                "provider": context.llm.name,
                "source_kind": source_kind,
                "fallback": False,
                "key_terms": keywords(source, 8),
            }

        key_terms = ", ".join(keywords(source, 8))
        note = await self._persist_note(
            context,
            title=title,
            content=content,
            document_id=document_id,
            key_terms=key_terms,
            topic_tags=topic or ", ".join(keywords(source, 3)),
        )
        metadata["note_id"] = note.id

        refs = memory_source_refs(context)
        refs.append(f"document:{document_id}" if document_id else "source:student_message")

        return SkillResult(
            text=f"{content}\n\n---\n_Saved as note #{note.id}._",
            source_refs=refs,
            requires_sources=True,
            warnings=warnings,
            metadata=metadata,
            tools_used=tools_used,
        )

    # ------------------------------------------------------------------
    # Source resolution
    # ------------------------------------------------------------------
    async def _resolve_source(
        self, context: SkillContext
    ) -> tuple[str, int | None, str, str, list[str]]:
        options = context.options or {}

        if options.get("source_text"):
            text = str(options["source_text"]).strip()
            return text, None, str(options.get("topic") or ""), "options.source_text", []

        document_id = options.get("document_id")
        if document_id is not None:
            doc = await DocumentRepository(require_db(context)).get_by_id(
                int(document_id), user_id=context.user_id
            )
            if doc is None:
                raise AgentValidationError(
                    "That document does not exist for the authenticated student."
                )
            chunks = sorted(doc.chunks, key=lambda chunk: chunk.chunk_index)
            text = "\n".join(chunk.content for chunk in chunks).strip()
            tools: list[str] = []
            if not text:
                try:
                    extracted = await call_tool(
                        context,
                        "pdf_reader",
                        {
                            "user_id": context.user_id,
                            "db": context.db,
                            "document_id": doc.id,
                        },
                        fallback_tool=PDFReaderTool(),
                    )
                    text = (extracted.get("text") or "").strip()
                    tools = used_tools(context, "pdf_reader")
                except Exception:  # noqa: BLE001 — fall through to the clear error
                    text = ""
                if not text:
                    raise AgentValidationError(
                        "That document has no extractable text. Paste the text "
                        "directly or upload a text-based document."
                    )
            topic = options.get("topic") or doc.course_tag or doc.filename
            return text, doc.id, str(topic), "document", tools

        if options.get("search_query"):
            query = str(options["search_query"]).strip()[:200]
            found = await call_tool(
                context,
                "document_search",
                {
                    "user_id": context.user_id,
                    "db": context.db,
                    "query": query,
                    "limit": 5,
                },
                fallback_tool=DocumentSearchTool(),
            )
            snippets = [item["snippet"] for item in found.get("results", [])]
            if not snippets:
                raise AgentValidationError(
                    "No matching passages were found in your documents. "
                    "Paste the text instead or upload a different document."
                )
            return (
                "\n\n".join(snippets),
                None,
                query,
                "document_search",
                used_tools(context, "document_search"),
            )

        if options.get("topic"):
            return "", None, str(options["topic"]), "options.topic", []

        # Natural-language request: use the text after a colon when present,
        # otherwise treat the cleaned sentence as the source/topic.
        message = context.message
        if ":" in message:
            head, tail = message.split(":", 1)
            if len(tail.strip()) >= 40:
                return tail.strip(), None, head.strip(), "message", []

        cleaned = strip_command_prefix(message, _PREFIX_RE.pattern)
        return cleaned, None, cleaned[:100], "message", []

    # ------------------------------------------------------------------
    # Deterministic fallback (quotes the source, adds nothing)
    # ------------------------------------------------------------------
    def _deterministic_notes(self, source: str, title: str, topic: str) -> str:
        fragments = sentences(source, min_length=25)
        terms = keywords(source, 8)
        definitions = [
            fragment
            for fragment in fragments
            if re.search(r"\b(is|are|means|refers to|defined as)\b", fragment, re.IGNORECASE)
        ][:5]

        lines: list[str] = [f"# {title}", "", MOCK_BANNER, "", "## Overview", ""]
        lines.append(f"- Source length: {len(source.split())} words, {len(fragments)} extractable statements.")
        lines.append(
            f"- Key terms detected: {', '.join(terms) if terms else 'none'}"
        )

        lines += ["", "## Key concepts and definitions", ""]
        if definitions:
            for definition in definitions:
                lines.append(f"- {definition}")
        elif terms:
            for term in terms[:5]:
                lines.append(
                    f"- **{term}** — appears in the source; no explicit definition was detected."
                )
        else:
            lines.append("- No key terms detected in the supplied material.")

        lines += ["", "## Structured outline", ""]
        if fragments:
            group_size = max(1, math.ceil(len(fragments) / 5))
            for start in range(0, len(fragments), group_size):
                group = fragments[start : start + group_size]
                lines.append(f"### {one_line(group[0], 70)}")
                for fragment in group:
                    lines.append(f"- {fragment}")
                lines.append("")
                if len(lines) > 120:  # keep the response bounded
                    break
        else:
            lines.append("- Not enough complete sentences to build an outline.")

        lines += ["## Summary", ""]
        lines.append(
            f"- {' '.join(fragments[:2])[:600]}" if fragments else "- Not enough source text to summarise."
        )

        lines += ["", "## Revision points", ""]
        if terms:
            for term in terms[:5]:
                lines.append(f"- Re-read the source passages that mention **{term}**.")
        else:
            lines.append("- Re-read the supplied material and identify key terms yourself.")

        return "\n".join(lines).strip()

    @staticmethod
    def _title_from_markdown(text: str, fallback: str) -> str:
        match = re.search(r"^\s*#\s+(.+)$", text, re.MULTILINE)
        return match.group(1).strip()[:200] if match else fallback

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    async def _persist_note(
        self,
        context: SkillContext,
        *,
        title: str,
        content: str,
        document_id: int | None,
        key_terms: str,
        topic_tags: str,
    ):
        try:
            return await NotesRepository(require_db(context)).create(
                user_id=context.user_id,
                title=title or "Study Notes",
                content=content,
                style=str((context.options or {}).get("style") or "concise"),
                source_document_id=document_id,
                key_terms=key_terms,
                topic_tags=topic_tags,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Failed to save generated note for user %s", context.user_id)
            try:
                await context.db.rollback()  # type: ignore[union-attr]
            except Exception:  # noqa: BLE001
                pass
            raise AgentError("The generated note could not be saved. Please try again.") from exc

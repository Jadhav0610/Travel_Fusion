"""
Phase 23/24: RAG-grounded travel assistant, backed by a fallback chain of LLM providers —
Gemini first, then OpenRouter, then Groq — so a quota/rate-limit hit on one provider doesn't
take the assistant down. Grounding context comes from the FAISS index built by
ai/rag/build_knowledge_base.py. Conversation state persists in the `chat_history` collection
(app/models/chat_history.py) so follow-up questions have memory.
"""

import sys
from pathlib import Path

import httpx
from beanie import PydanticObjectId
from google import genai
from google.genai import types
from loguru import logger

from app.configuration.settings import settings
from app.core.exceptions import ExternalServiceException, ForbiddenException, NotFoundException
from app.models.base import utcnow
from app.models.chat_history import ChatMessage, ChatSession


def _parse_session_id(session_id: str) -> PydanticObjectId:
    try:
        return PydanticObjectId(session_id)
    except Exception as exc:
        raise NotFoundException("Chat session not found") from exc


_AI_RAG_DIR = Path(__file__).resolve().parents[3] / "ai" / "rag"
if str(_AI_RAG_DIR) not in sys.path:
    sys.path.insert(0, str(_AI_RAG_DIR))

TOP_K = 5
MAX_HISTORY_TURNS = 10  # most recent turns sent to the model, to bound prompt size
REQUEST_TIMEOUT_SECONDS = 30

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

SYSTEM_PROMPT = """You are the Travel Fusion assistant, an expert on travel within India.

You will be given CONTEXT retrieved from Travel Fusion's own knowledge base (real landmark
data, destination info, budget references, and curated travel guidelines) before each user
question. Rules:
1. Answer using the provided CONTEXT as your primary source of truth.
2. You may use general, well-established knowledge about India to make the answer more
   natural, but do not invent specific facts (prices, hours, statistics, names) that aren't
   in the CONTEXT or common knowledge.
3. If the CONTEXT doesn't cover what's asked, say so plainly rather than guessing — e.g.
   "I don't have specific information about that in my knowledge base, but generally...".
4. Format responses with markdown (headers, bullet points, bold) where it aids readability.
5. Keep answers focused and practical — this is a travel-planning assistant, not a search
   engine dump."""


class AssistantService:
    @staticmethod
    def _get_gemini_client() -> genai.Client:
        return genai.Client(api_key=settings.GEMINI_API_KEY)

    @staticmethod
    def _get_retriever():
        from retriever import get_retriever  # imported lazily; index may not be built yet

        try:
            return get_retriever()
        except FileNotFoundError as exc:
            raise ExternalServiceException(
                "The assistant's knowledge base isn't built yet. "
                "Run ai/rag/build_knowledge_base.py first."
            ) from exc

    @staticmethod
    def _build_context_block(hits: list[dict]) -> str:
        if not hits:
            return "(no relevant context found)"
        lines = [f"- [{h['source']}] {h['text']}" for h in hits]
        return "\n".join(lines)

    @staticmethod
    async def _get_or_create_session(user_id: str, session_id: str | None) -> ChatSession:
        if session_id:
            session = await ChatSession.get(_parse_session_id(session_id))
            if session is None:
                raise NotFoundException("Chat session not found")
            if session.user_id != user_id:
                raise ForbiddenException("This chat session belongs to another user")
            return session
        return ChatSession(user_id=user_id, messages=[])

    @staticmethod
    def _grounded_user_message(user_message: str, context_block: str) -> str:
        return f"CONTEXT:\n{context_block}\n\nUSER QUESTION: {user_message}"

    @staticmethod
    def _build_gemini_contents(session: ChatSession, user_message: str, context_block: str) -> list:
        contents = []
        for msg in session.messages[-MAX_HISTORY_TURNS:]:
            role = "model" if msg.role == "assistant" else "user"
            contents.append(types.Content(role=role, parts=[types.Part(text=msg.content)]))
        contents.append(types.Content(
            role="user", parts=[types.Part(text=AssistantService._grounded_user_message(user_message, context_block))]
        ))
        return contents

    @staticmethod
    def _build_openai_style_messages(session: ChatSession, user_message: str, context_block: str) -> list[dict]:
        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for msg in session.messages[-MAX_HISTORY_TURNS:]:
            role = "assistant" if msg.role == "assistant" else "user"
            messages.append({"role": role, "content": msg.content})
        messages.append({"role": "user", "content": AssistantService._grounded_user_message(user_message, context_block)})
        return messages

    @staticmethod
    async def _call_gemini(session: ChatSession, user_message: str, context_block: str) -> str:
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("GEMINI_API_KEY not configured")

        client = AssistantService._get_gemini_client()
        contents = AssistantService._build_gemini_contents(session, user_message, context_block)
        response = await client.aio.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.3,
                max_output_tokens=1024,
            ),
        )
        if not response.text:
            raise RuntimeError("empty response")
        return response.text

    @staticmethod
    async def _call_openai_compatible(
        provider_name: str, base_url: str, api_key: str, model: str,
        session: ChatSession, user_message: str, context_block: str,
    ) -> str:
        if not api_key:
            raise RuntimeError(f"{provider_name} API key not configured")

        messages = AssistantService._build_openai_style_messages(session, user_message, context_block)
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            response = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": model, "messages": messages, "temperature": 0.3, "max_tokens": 1024},
            )
        if response.status_code != 200:
            raise RuntimeError(f"{provider_name} returned {response.status_code}: {response.text[:300]}")

        content = response.json()["choices"][0]["message"]["content"]
        if not content:
            raise RuntimeError(f"{provider_name} returned an empty response")
        return content

    @staticmethod
    async def _call_openrouter(session: ChatSession, user_message: str, context_block: str) -> str:
        return await AssistantService._call_openai_compatible(
            "OpenRouter", OPENROUTER_BASE_URL, settings.OPENROUTER_API_KEY, settings.OPENROUTER_MODEL,
            session, user_message, context_block,
        )

    @staticmethod
    async def _call_groq(session: ChatSession, user_message: str, context_block: str) -> str:
        return await AssistantService._call_openai_compatible(
            "Groq", GROQ_BASE_URL, settings.GROQ_API_KEY, settings.GROQ_MODEL,
            session, user_message, context_block,
        )

    # Tried in order — a failure (missing key, quota, rate-limit, network error, empty
    # response) on one provider falls through to the next rather than failing the request.
    PROVIDER_CHAIN = [
        ("gemini", "_call_gemini"),
        ("openrouter", "_call_openrouter"),
        ("groq", "_call_groq"),
    ]

    @staticmethod
    async def _generate_reply(session: ChatSession, user_message: str, context_block: str) -> tuple[str, str]:
        errors = []
        for provider_name, method_name in AssistantService.PROVIDER_CHAIN:
            call = getattr(AssistantService, method_name)
            try:
                reply = await call(session, user_message, context_block)
                return reply, provider_name
            except Exception as exc:
                logger.warning(f"Assistant provider '{provider_name}' failed, trying next: {exc}")
                errors.append(f"{provider_name}: {exc}")

        raise ExternalServiceException(
            "The AI assistant is unavailable — every configured provider failed. "
            "Set at least one of GEMINI_API_KEY, OPENROUTER_API_KEY, or GROQ_API_KEY in backend/.env. "
            f"Details: {'; '.join(errors)}"
        )

    @staticmethod
    async def chat(user_id: str, message: str, session_id: str | None) -> dict:
        retriever = AssistantService._get_retriever()
        hits = retriever.search(message, k=TOP_K)
        context_block = AssistantService._build_context_block(hits)

        session = await AssistantService._get_or_create_session(user_id, session_id)
        reply_text, provider_used = await AssistantService._generate_reply(session, message, context_block)

        context_ids = [h["id"] for h in hits]
        session.messages.append(ChatMessage(role="user", content=message))
        session.messages.append(ChatMessage(role="assistant", content=reply_text, retrieved_context_ids=context_ids))
        if session.title is None:
            session.title = message[:60]
        session.updated_at = utcnow()
        await session.save()

        return {
            "session_id": str(session.id),
            "reply": reply_text,
            "provider": provider_used,
            "sources": [{"source": h["source"], "ref": h["ref"], "score": h["score"]} for h in hits],
        }

    @staticmethod
    async def list_sessions(user_id: str) -> list[ChatSession]:
        return await ChatSession.find(ChatSession.user_id == user_id).sort("-updated_at").to_list()

    @staticmethod
    async def get_session(user_id: str, session_id: str) -> ChatSession:
        session = await ChatSession.get(_parse_session_id(session_id))
        if session is None:
            raise NotFoundException("Chat session not found")
        if session.user_id != user_id:
            raise ForbiddenException("This chat session belongs to another user")
        return session

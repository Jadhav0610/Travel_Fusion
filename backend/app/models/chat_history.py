from typing import List, Optional

import pymongo
from pydantic import BaseModel, Field

from app.models.base import TimestampedDocument


class ChatMessage(BaseModel):
    role: str  # user | assistant
    content: str
    retrieved_context_ids: List[str] = Field(default_factory=list)  # RAG source chunks, for traceability


class ChatSession(TimestampedDocument):
    user_id: str
    title: Optional[str] = None
    messages: List[ChatMessage] = Field(default_factory=list)
    is_active: bool = True

    class Settings:
        name = "chat_history"
        indexes = [
            [("user_id", pymongo.ASCENDING)],
            [("updated_at", pymongo.DESCENDING)],
        ]

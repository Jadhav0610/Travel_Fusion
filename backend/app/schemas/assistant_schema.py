from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = None


class ChatSessionSummary(BaseModel):
    id: str
    title: str | None
    message_count: int
    updated_at: str

    @staticmethod
    def from_document(doc) -> "ChatSessionSummary":
        return ChatSessionSummary(
            id=str(doc.id),
            title=doc.title,
            message_count=len(doc.messages),
            updated_at=doc.updated_at.isoformat(),
        )

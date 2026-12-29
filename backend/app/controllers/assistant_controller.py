from app.schemas.assistant_schema import ChatSessionSummary
from app.services.assistant_service import AssistantService
from app.utils.response import success_response


class AssistantController:
    @staticmethod
    async def chat(user_id: str, message: str, session_id: str | None) -> dict:
        result = await AssistantService.chat(user_id, message, session_id)
        return success_response(result)

    @staticmethod
    async def list_sessions(user_id: str) -> dict:
        sessions = await AssistantService.list_sessions(user_id)
        return success_response([ChatSessionSummary.from_document(s).model_dump() for s in sessions])

    @staticmethod
    async def get_session(user_id: str, session_id: str) -> dict:
        session = await AssistantService.get_session(user_id, session_id)
        return success_response(session.model_dump(mode="json"))

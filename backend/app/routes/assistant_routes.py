from fastapi import APIRouter, Depends

from app.authentication.dependencies import get_current_user
from app.controllers.assistant_controller import AssistantController
from app.models.user import User
from app.schemas.assistant_schema import ChatRequest

router = APIRouter(prefix="/assistant", tags=["AI Assistant"])


@router.post("/chat", summary="Send a message to the RAG-grounded Gemini travel assistant")
async def chat(request: ChatRequest, current_user: User = Depends(get_current_user)):
    return await AssistantController.chat(str(current_user.id), request.message, request.session_id)


@router.get("/sessions", summary="List a user's chat sessions")
async def list_sessions(current_user: User = Depends(get_current_user)):
    return await AssistantController.list_sessions(str(current_user.id))


@router.get("/sessions/{session_id}", summary="Get full message history for a chat session")
async def get_session(session_id: str, current_user: User = Depends(get_current_user)):
    return await AssistantController.get_session(str(current_user.id), session_id)

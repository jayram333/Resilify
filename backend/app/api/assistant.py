from fastapi import APIRouter, Depends
from backend.app.schemas.assistant import ChatRequest, ChatResponse
from backend.app.services.auth_service import auth_service
from backend.app.services.assistant_service import assistant_service

router = APIRouter(prefix="/assistant", tags=["Digital Wellness Assistant"])

@router.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(req: ChatRequest, current_user: dict = Depends(auth_service.get_current_user)):
    res = await assistant_service.get_reply(req.message)
    return res


@router.get("/status")
async def get_assistant_status(current_user: dict = Depends(auth_service.get_current_user)):
    """Safe Gemini configuration health check without exposing API keys."""
    return assistant_service.get_configuration_status()

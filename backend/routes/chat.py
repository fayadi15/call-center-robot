"""
Chat routes for AI Ticket Bot
"""
from fastapi import APIRouter, HTTPException
from typing import Optional

from ..models import ChatRequest, ChatResponse, ConversationHistory
from ..llm_service import process_chat_message, reset_session, conversation_manager
from ..database import get_conversation, log_event

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a message to the chatbot and receive a response.
    
    - **message**: The user's message
    - **session_id**: Optional session ID for conversation continuity
    
    Returns the bot's response, detected intent, and any generated ticket.
    """
    try:
        response = await process_chat_message(request)
        return response
    except Exception as e:
        log_event(request.session_id, "chat_error", {"error": str(e)})
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")


@router.get("/session/{session_id}", response_model=ConversationHistory)
async def get_session_history(session_id: str):
    """
    Get the conversation history for a specific session.
    
    - **session_id**: The session ID to retrieve
    
    Returns the full conversation history including all messages.
    """
    history = get_conversation(session_id)
    
    if not history:
        # Check in-memory sessions
        if session_id in conversation_manager.sessions:
            return conversation_manager.sessions[session_id]
        raise HTTPException(status_code=404, detail="Session not found")
    
    return history


@router.post("/reset")
async def reset_chat(session_id: Optional[str] = None):
    """
    Reset a conversation session or create a new one.
    
    - **session_id**: Optional session ID to reset
    
    Returns confirmation of the reset.
    """
    if session_id:
        reset_session(session_id)
        log_event(session_id, "session_reset", {})
        return {"message": "Session reset successfully", "session_id": session_id}
    
    return {"message": "Ready for new session"}

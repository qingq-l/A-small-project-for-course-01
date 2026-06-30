from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from ..services import chat_service

router = APIRouter()


class ChatSendRequest(BaseModel):
    query: str
    session_id: Optional[int] = None


@router.post("/send")
def send_message(req: ChatSendRequest, db: Session = Depends(get_db)):
    result = chat_service.process_chat(db, req.query, req.session_id)
    return result


@router.get("/sessions")
def get_sessions(db: Session = Depends(get_db)):
    return chat_service.get_sessions(db)


@router.get("/sessions/{session_id}")
def get_session_messages(session_id: int, db: Session = Depends(get_db)):
    messages = chat_service.get_session_messages(db, session_id)
    if not messages:
        raise HTTPException(status_code=404, detail="会话不存在")
    return messages


@router.delete("/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db)):
    chat_service.delete_session(db, session_id)
    return {"message": "会话已删除"}


@router.patch("/sessions/{session_id}/star")
def toggle_star(session_id: int, db: Session = Depends(get_db)):
    starred = chat_service.toggle_star(db, session_id)
    return {"starred": starred}

import asyncio

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import SessionLocal, get_db
from ..services import agent_service, chat_service, memory_service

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


@router.websocket("/stream")
async def stream_message(websocket: WebSocket):
    await websocket.accept()
    db = SessionLocal()
    try:
        req = await websocket.receive_json()
        query = (req.get("query") or "").strip()
        session_id = req.get("session_id")
        if not query:
            await websocket.send_json({"type": "error", "message": "请输入要分析的问题。"})
            return

        session_id = chat_service.create_user_message(db, query, session_id)
        await websocket.send_json({"type": "session", "session_id": session_id})

        final_reply = None
        for item in agent_service.run_agent_stream(db, query, session_id=session_id):
            if item["type"] == "event":
                await websocket.send_json({"type": "event", "event": item["event"]})
                # 轻微停顿让前端形成“逐步分析”的可见节奏。
                await asyncio.sleep(0.12)
            elif item["type"] == "complete":
                final_reply = item["reply"]

        if final_reply is None:
            await websocket.send_json({"type": "error", "message": "分析过程未能生成有效结果。"})
            return

        ai_msg = chat_service.save_ai_reply(db, session_id, final_reply)
        memory_service.index_agent_reply(db, session_id, ai_msg, final_reply)
        await websocket.send_json({
            "type": "complete",
            "session_id": session_id,
            "reply": chat_service.format_chat_reply(ai_msg),
        })
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({"type": "error", "message": f"流式分析失败：{exc}"})
    finally:
        db.close()

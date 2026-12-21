from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Business, Chatbot, Conversation, Message
from app.schemas import ChatRequest, ChatResponse
from app.services.cache import get_cached, set_cached
from app.services.metrics import record_usage
from app.services.rag import ask_question
from app.services.rate_limit import get_wait_time, is_allowed


router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse)
def chat(
    data: ChatRequest,
    db: Session = Depends(get_db),
    x_public_key: Optional[str] = Header(default=None),
    x_api_key: Optional[str] = Header(default=None),
):
    chatbot = None
    business = None
    if x_public_key:
        chatbot = db.query(Chatbot).filter(Chatbot.public_key == x_public_key, Chatbot.is_active == True).first()
        if chatbot:
            business = db.query(Business).filter(Business.id == chatbot.business_id).first()
    if not business and x_api_key:
        business = db.query(Business).filter(Business.api_key == x_api_key).first()
    if not business:
        raise HTTPException(status_code=401, detail="Valid X-Public-Key or X-API-Key header is required.")
    chatbot_id = chatbot.id if chatbot else None
    if chatbot:
        limit = chatbot.rate_limit_per_minute
        window = chatbot.rate_limit_window
    else:
        limit = 20
        window = 60
    key = str(business.id) + ":" + str(chatbot_id)
    if not is_allowed(key, limit, window):
        wait = get_wait_time(key, limit, window)
        raise HTTPException(status_code=429, detail="Too many requests. Try again in " + str(wait) + " seconds.")
    session_id = (getattr(data, "session_id", None) or "").strip() or None
    if session_id:
        session_id = session_id[:128]
    history = []
    if session_id:
        rows = (
            db.query(Conversation)
            .filter(
                Conversation.business_id == business.id,
                Conversation.chatbot_id == chatbot_id,
                Conversation.session_id == session_id,
            )
            .order_by(Conversation.created_at.desc(), Conversation.id.desc())
            .limit(6)
            .all()
        )
        history = [
            {"question": row.question, "answer": row.answer}
            for row in reversed(rows)
        ]
    cached = None if history else get_cached(business.id, data.question, chatbot_id)
    if cached:
        if session_id:
            db.add(
                Conversation(
                    business_id=business.id,
                    chatbot_id=chatbot_id,
                    session_id=session_id,
                    question=data.question,
                    answer=cached["answer"],
                    results=cached["results"],
                )
            )
            db.commit()
        return ChatResponse(
            question=cached["question"],
            answer=cached["answer"],
            match_count=cached["match_count"],
            results=[] if x_public_key else cached["results"],
            sources=cached["sources"],
            chatbot_id=chatbot_id,
            chatbot_name=chatbot.name if chatbot else None,
        )
    result = ask_question(data.question, business.id, chatbot, data.top_k, history=history)
    conv = Conversation(
        business_id=business.id,
        chatbot_id=chatbot_id,
        session_id=session_id,
        question=data.question,
        answer=result["answer"],
        results=result["results"],
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    db.add(Message(conversation_id=conv.id, role="user", content=data.question))
    db.add(Message(conversation_id=conv.id, role="assistant", content=result["answer"]))
    db.commit()
    record_usage(db, business.id, conv.id, result["model"], result["input_tokens"], result["output_tokens"], result["total_tokens"])
    if not history:
        set_cached(business.id, data.question, result, chatbot_id)
    return ChatResponse(
        question=result["question"],
        answer=result["answer"],
        match_count=result["match_count"],
        results=[] if x_public_key else result["results"],
        sources=result["sources"],
        chatbot_id=chatbot_id,
        chatbot_name=chatbot.name if chatbot else None,
    )
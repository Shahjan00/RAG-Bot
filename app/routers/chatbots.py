import html

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.config import settings
from app.database import get_db
from app.models import Business, Chatbot, User
from app.schemas import ChatbotCreate, ChatbotOut, ChatbotUpdate
from app.services.llm import normalize_model


router = APIRouter(prefix="/chatbots", tags=["chatbots"])


@router.post("/", response_model=ChatbotOut)
def create_chatbot(data: ChatbotCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    business = db.query(Business).filter(Business.id == user.business_id).first()
    if not business:
        raise HTTPException(status_code=400, detail="No business associated with user.")
    count = db.query(Chatbot).filter(Chatbot.business_id == business.id).count()
    if count >= business.max_chatbots:
        raise HTTPException(status_code=400, detail="Chatbot limit reached for your plan.")
    bot = Chatbot(
        business_id=business.id,
        name=data.name,
        description=data.description,
        welcome_message=data.welcome_message,
        system_instructions=data.system_instructions,
        fallback_response=data.fallback_response,
        model=normalize_model(data.model),
        temperature=data.temperature,
        max_response_length=data.max_response_length,
        rate_limit_per_minute=data.rate_limit_per_minute,
        rate_limit_window=data.rate_limit_window,
        show_sources=data.show_sources,
    )
    db.add(bot)
    db.commit()
    db.refresh(bot)
    return bot


@router.get("/", response_model=list[ChatbotOut])
def list_chatbots(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bots = db.query(Chatbot).filter(Chatbot.business_id == user.business_id).all()
    return bots


@router.get("/{chatbot_id}", response_model=ChatbotOut)
def get_chatbot(chatbot_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Chatbot).filter(Chatbot.id == chatbot_id, Chatbot.business_id == user.business_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    return bot


@router.put("/{chatbot_id}", response_model=ChatbotOut)
def update_chatbot(chatbot_id: int, data: ChatbotUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Chatbot).filter(Chatbot.id == chatbot_id, Chatbot.business_id == user.business_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    values = data.model_dump(exclude_unset=True)
    if "model" in values and values["model"]:
        values["model"] = normalize_model(values["model"])
    for key, value in values.items():
        setattr(bot, key, value)
    db.commit()
    db.refresh(bot)
    return bot


@router.delete("/{chatbot_id}")
def delete_chatbot(chatbot_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Chatbot).filter(Chatbot.id == chatbot_id, Chatbot.business_id == user.business_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    db.delete(bot)
    db.commit()
    return {"detail": "Chatbot deleted."}


@router.get("/{chatbot_id}/snippet")
def get_snippet(chatbot_id: int, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bot = db.query(Chatbot).filter(Chatbot.id == chatbot_id, Chatbot.business_id == user.business_id).first()
    if not bot:
        raise HTTPException(status_code=404, detail="Chatbot not found.")
    base_url = (settings.public_base_url or str(request.base_url)).rstrip("/")
    src_url = html.escape(base_url + "/static/chat-widget.js", quote=True)
    chat_url = html.escape(base_url + "/api/chat/", quote=True)
    public_key = html.escape(bot.public_key or "", quote=True)
    bot_name = html.escape(bot.name or "", quote=True)
    welcome = html.escape(bot.welcome_message or "", quote=True)
    q = chr(34)
    script = (
        f"<script src={q}{src_url}{q} data-public-key={q}{public_key}{q} "
        f"data-chat-url={q}{chat_url}{q} data-chatbot-name={q}{bot_name}{q} "
        f"data-chatbot-welcome={q}{welcome}{q}></script>"
    )
    return {"chatbot_id": bot.id, "chatbot_name": bot.name, "public_key": bot.public_key, "script_tag": script}
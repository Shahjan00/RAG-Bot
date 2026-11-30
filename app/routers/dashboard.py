from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import AIUsage, Business, Conversation, Document, User
from app.schemas import ConversationOut, DocumentOut
from app.services.metrics import get_business_stats


router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/stats")
def get_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    business = db.query(Business).filter(Business.id == user.business_id).first()
    stats = get_business_stats(db, user.business_id)
    remaining = business.max_tokens_per_month - stats["monthly_tokens"]
    recent_conversations = db.query(Conversation).filter(Conversation.business_id == user.business_id).order_by(Conversation.created_at.desc()).limit(5).all()
    recent_documents = db.query(Document).filter(Document.business_id == user.business_id).order_by(Document.uploaded_at.desc()).limit(5).all()
    return {
        "business_id": user.business_id,
        "stats": stats,
        "remaining_tokens": remaining,
        "recent_conversations": [ConversationOut.model_validate(c) for c in recent_conversations],
        "recent_documents": [DocumentOut.model_validate(d) for d in recent_documents],
    }


@router.get("/usage")
def get_usage(days: int = 30, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from datetime import datetime, timedelta
    start = datetime.now() - timedelta(days=days)
    rows = db.query(
        AIUsage.model,
        func.count(AIUsage.id).label("requests"),
        func.sum(AIUsage.total_tokens).label("total_tokens"),
        func.sum(AIUsage.input_tokens).label("input_tokens"),
        func.sum(AIUsage.output_tokens).label("output_tokens"),
    ).filter(AIUsage.business_id == user.business_id, AIUsage.created_at >= start).group_by(AIUsage.model).order_by(func.count(AIUsage.id).desc()).all()
    usage_by_model = []
    for row in rows:
        usage_by_model.append({
            "model": row.model or "Unknown",
            "requests": row.requests or 0,
            "total_tokens": row.total_tokens or 0,
            "input_tokens": row.input_tokens or 0,
            "output_tokens": row.output_tokens or 0,
        })
    return {"usage_by_model": usage_by_model, "days": days}


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    convs = db.query(Conversation).filter(Conversation.business_id == user.business_id).order_by(Conversation.created_at.desc()).all()
    return convs
from datetime import datetime, timedelta

from sqlalchemy import func

from app.models import AIUsage, Conversation, Document


def record_usage(db, business_id, conversation_id, model, input_tokens, output_tokens, total_tokens):
    usage = AIUsage(
        business_id=business_id,
        conversation_id=conversation_id,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
    )
    db.add(usage)
    db.commit()
    return usage


def get_business_stats(db, business_id):
    total_documents = db.query(func.count(Document.id)).filter(Document.business_id == business_id).scalar() or 0
    processed_documents = db.query(func.count(Document.id)).filter(Document.business_id == business_id, Document.status == "completed").scalar() or 0
    total_conversations = db.query(func.count(Conversation.id)).filter(Conversation.business_id == business_id).scalar() or 0
    total_tokens = db.query(func.sum(AIUsage.total_tokens)).filter(AIUsage.business_id == business_id).scalar() or 0
    input_tokens = db.query(func.sum(AIUsage.input_tokens)).filter(AIUsage.business_id == business_id).scalar() or 0
    output_tokens = db.query(func.sum(AIUsage.output_tokens)).filter(AIUsage.business_id == business_id).scalar() or 0
    month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_tokens = db.query(func.sum(AIUsage.total_tokens)).filter(AIUsage.business_id == business_id, AIUsage.created_at >= month_start).scalar() or 0
    monthly_requests = db.query(func.count(AIUsage.id)).filter(AIUsage.business_id == business_id, AIUsage.created_at >= month_start).scalar() or 0
    return {
        "total_documents": total_documents,
        "processed_documents": processed_documents,
        "total_conversations": total_conversations,
        "total_tokens": total_tokens,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "monthly_tokens": monthly_tokens,
        "monthly_requests": monthly_requests,
    }
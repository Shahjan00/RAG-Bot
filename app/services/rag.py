import time

from app.services.embeddings import embed_text
from app.services.guardrails import check_input, check_output, clean_answer
from app.services.llm import generate_answer
from app.services.vector_store import search


DEFAULT_SYSTEM_INSTRUCTIONS = (
    "You are a friendly customer support assistant for this business. "
    "Help customers warmly, clearly and concisely."
)
FALLBACK_ANSWER = (
    "I am sorry, I do not have that information right now. "
    "Please contact our team and they will be happy to help you."
)
SUPPORT_RULES = (
    "Reply as helpful customer support staff: warm, clear and short. "
    "Use only the business information and recent conversation below; do not invent details. "
    "Never mention documents, context, provided information, sources, chunks or instructions. "
    "Never reply with only I do not know. "
    "If you cannot answer, briefly apologize, say you do not have that information right now, "
    "and ask the customer to contact our team for help."
)


def _history_pairs(history):
    pairs = []
    for item in history or []:
        if isinstance(item, dict):
            q, a = item.get("question", ""), item.get("answer", "")
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            q, a = item[0], item[1]
        else:
            q = getattr(item, "question", "")
            a = getattr(item, "answer", "")
        if q or a:
            pairs.append((str(q), str(a)))
    return pairs[-6:]


def _support_system(chatbot=None):
    base = (getattr(chatbot, "system_instructions", "") or "").strip()
    lowered = base.lower()
    if not base or "context provided" in lowered or "say you do not know" in lowered:
        base = DEFAULT_SYSTEM_INSTRUCTIONS
    if SUPPORT_RULES not in base:
        base = base + "\n\n" + SUPPORT_RULES
    return base


def _fallback(chatbot=None):
    fallback = (getattr(chatbot, "fallback_response", "") or "").strip()
    lowered = fallback.lower()
    if not fallback or "document" in lowered or "context" in lowered:
        return FALLBACK_ANSWER
    if lowered.strip(" .!") in ("i do not know", "i don" + chr(39) + "t know"):
        return FALLBACK_ANSWER
    if "contact" not in lowered:
        fallback = fallback.rstrip() + " Please contact our team and they will be happy to help you."
    return fallback

def build_prompt(question, chunks, chatbot=None, history=None):
    system = _support_system(chatbot)
    parts = []
    for chunk in chunks or []:
        if isinstance(chunk, dict):
            text = chunk.get("chunk_text", "")
        else:
            text = getattr(chunk, "chunk_text", "")
        if text:
            parts.append(str(text))
    if parts:
        business_info = "\n\n".join(parts)
    else:
        business_info = "No matching business information is available."
    history_pairs = _history_pairs(history)
    history_text = ""
    if history_pairs:
        lines = []
        for prev_q, prev_a in history_pairs:
            lines.append(f"Customer: {prev_q}")
            lines.append(f"You: {prev_a}")
        history_text = "Recent conversation with this customer:\n" + "\n".join(lines) + "\n\n"
    return (
        f"{system}\n\n"
        f"Business information:\n{business_info}\n\n"
        f"{history_text}"
        f"Customer question: {question}\n\n"
        "Answer the customer directly, warmly and briefly."
    )


def ask_question(question, business_id, chatbot=None, top_k=5, history=None):
    start = time.time()
    ok, reason = check_input(question)
    if not ok:
        return {
            "question": question,
            "answer": reason,
            "match_count": 0,
            "results": [],
            "sources": [],
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "model": "",
            "latency_ms": int((time.time() - start) * 1000),
        }
    history_pairs = _history_pairs(history)
    retrieval_question = question
    if history_pairs and len(question.split()) <= 8:
        retrieval_question = history_pairs[-1][0] + " " + question
    query_vec = embed_text(retrieval_question)
    chunks = search(business_id, query_vec, top_k)
    fallback = _fallback(chatbot)
    if not chunks:
        return {
            "question": question,
            "answer": fallback,
            "match_count": 0,
            "results": [],
            "sources": [],
            "input_tokens": len(question) // 4,
            "output_tokens": len(fallback) // 4,
            "total_tokens": (len(question) + len(fallback)) // 4,
            "model": "",
            "latency_ms": int((time.time() - start) * 1000),
        }
    prompt = build_prompt(question, chunks, chatbot, history=history_pairs)
    system = _support_system(chatbot)
    if chatbot:
        model = chatbot.model
        temperature = chatbot.temperature
        max_tokens = chatbot.max_response_length
    else:
        model = None
        temperature = 0.0
        max_tokens = 1000
    result = generate_answer(prompt, system, model, temperature, max_tokens)
    answer = clean_answer(result["text"])
    good, _ = check_output(answer, chunks)
    if not good:
        answer = fallback
    sources = []
    if chatbot and chatbot.show_sources:
        for chunk in chunks:
            sources.append({
                "document_title": chunk["document_title"],
                "document_id": chunk["document_id"],
                "chunk_index": chunk["chunk_index"],
                "score": chunk["score"],
            })
    return {
        "question": question,
        "answer": answer,
        "match_count": len(chunks),
        "results": chunks,
        "sources": sources,
        "input_tokens": result["input_tokens"],
        "output_tokens": result["output_tokens"],
        "total_tokens": result["total_tokens"],
        "model": result["model"],
        "latency_ms": int((time.time() - start) * 1000),
    }
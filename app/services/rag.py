import time

from app.services.embeddings import embed_text
from app.services.guardrails import check_input, check_output, clean_answer
from app.services.llm import generate_answer
from app.services.vector_store import search


def build_prompt(question, chunks, chatbot=None):
    if chatbot:
        system = chatbot.system_instructions
    else:
        system = "You are a helpful assistant for question answering over business documents. Answer the question using only the context provided. If the context does not contain the answer, say you do not know."
    if not chunks:
        context = "No relevant document chunks were found."
    else:
        parts = []
        for chunk in chunks:
            parts.append(
                "Document: " + chunk["document_title"] + "\n"
                + "Chunk #" + str(chunk["chunk_index"]) + "\n"
                + "Content: " + chunk["chunk_text"]
            )
        context = "\n\n".join(parts)
    return system + "\n\nContext:\n" + context + "\n\nQuestion: " + question


def ask_question(question, business_id, chatbot=None, top_k=5):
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
    query_vec = embed_text(question)
    chunks = search(business_id, query_vec, top_k)
    if chatbot:
        fallback = chatbot.fallback_response
    else:
        fallback = "I'm sorry, I couldn't find information about that in the documents."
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
    prompt = build_prompt(question, chunks, chatbot)
    if chatbot:
        system = chatbot.system_instructions
        model = chatbot.model
        temperature = chatbot.temperature
        max_tokens = chatbot.max_response_length
    else:
        system = "You are a helpful assistant for question answering over business documents. Answer the question using only the context provided. If the context does not contain the answer, say you do not know."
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
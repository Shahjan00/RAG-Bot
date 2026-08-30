from django.conf import settings

from openai import OpenAI
from rag.models import Conversation, Message, AIUsage, Chatbot

from rag.services.vector_store import search_similar_chunks


def build_chat_prompt(question, chunks, chatbot=None):
    system_instructions = chatbot.system_instructions if chatbot else (
        "You are a helpful assistant for question answering over business documents. "
        "Answer the question using only the context provided. "
        "If the context does not contain the answer, say you do not know."
    )
    
    if not chunks:
        context_text = "No relevant document chunks were found."
    else:
        context_parts = []
        for chunk in chunks:
            context_parts.append(
                f"Document: {chunk['document_title']}\n"
                f"Chunk #{chunk['chunk_index']}\n"
                f"Content: {chunk['chunk_text']}"
            )
        context_text = "\n\n".join(context_parts)

    return (
        f"{system_instructions}\n\n"
        f"Context:\n{context_text}\n\n"
        f"Question: {question}"
    )


def generate_chat_answer(question, business, top_k=5, chatbot=None):
    # Retrieve relevant chunks from tenant-scoped vector store
    chunks = search_similar_chunks(question, limit=top_k, business=business)
    
    # Use fallback response if no chunks found
    if not chunks:
        fallback = chatbot.fallback_response if chatbot else "I'm sorry, I couldn't find information about that in the documents."
        return {
            "question": question,
            "answer": fallback,
            "match_count": 0,
            "results": [],
            "sources": []
        }
    
    # Build prompt with chatbot instructions
    prompt = build_chat_prompt(question, chunks, chatbot)
    
    # Get model settings from chatbot or defaults
    model = chatbot.model if chatbot else settings.OPENAI_CHAT_MODEL
    temperature = chatbot.temperature if chatbot else 0.0
    max_tokens = chatbot.max_response_length if chatbot else 1000

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": question}
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )

    answer_text = response.choices[0].message.content

    # Create conversation and messages
    try:
        conv = Conversation.objects.create(
            business=business,
            chatbot=chatbot,
            question=question,
            answer=answer_text,
            results=chunks,
        )

        Message.objects.create(conversation=conv, role=Message.ROLE_USER, content=question)
        Message.objects.create(conversation=conv, role=Message.ROLE_ASSISTANT, content=answer_text)

        # Record usage
        usage_info = response.usage
        input_tokens = usage_info.prompt_tokens if usage_info else None
        output_tokens = usage_info.completion_tokens if usage_info else None
        total_tokens = usage_info.total_tokens if usage_info else None

        AIUsage.objects.create(
            business=business,
            conversation=conv,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            raw_response=response.model_dump() if hasattr(response, 'model_dump') else None,
        )
    except Exception as e:
        # Log error but don't break response
        print(f"Error saving conversation: {e}")
        conv = None

    # Prepare sources for response
    sources = []
    if chatbot and chatbot.show_sources:
        for chunk in chunks:
            sources.append({
                "document_title": chunk['document_title'],
                "document_id": chunk['document_id'],
                "chunk_index": chunk['chunk_index'],
                "score": chunk['score'],
            })

    return {
        "question": question,
        "answer": answer_text,
        "match_count": len(chunks),
        "results": chunks,
        "sources": sources if chatbot and chatbot.show_sources else [],
    }

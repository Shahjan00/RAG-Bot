from django.conf import settings

from rag.models import Conversation, Message, AIUsage, Chatbot

from rag.services.vector_store import search_similar_chunks
import re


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


def _resolve_model_name(model_name=None):
    preferred = (model_name or settings.GEMINI_CHAT_MODEL or "gemini-3.6-flash").strip()
    preferred = preferred.replace("models/", "", 1)

    if preferred.startswith("gemini-3"):
        return preferred
    if preferred.startswith("gemini-"):
        return "gemini-3.6-flash"
    return "gemini-3.6-flash"


def generate_chat_answer(question, business, top_k=5, chatbot=None):
    try:
        from google import genai
        from google.genai import types
    except Exception as exc:
        raise ImportError("google-genai is required for Gemini chat generation") from exc

    chunks = search_similar_chunks(question, limit=top_k, business=business)
    print(f"Found {len(chunks) if chunks else 0} chunks")

    if not chunks:
        fallback = chatbot.fallback_response if chatbot else "I'm sorry, I couldn't find information about that in the documents."
        # Still create conversation even with no chunks
        try:
            conv = Conversation.objects.create(
                business=business,
                chatbot=chatbot,
                question=question,
                answer=fallback,
                results=[],
            )
            Message.objects.create(conversation=conv, role=Message.ROLE_USER, content=question)
            Message.objects.create(conversation=conv, role=Message.ROLE_ASSISTANT, content=fallback)
            
            # Create AIUsage record for fallback response
            input_tokens = len(question) // 4
            output_tokens = len(fallback) // 4
            total_tokens = input_tokens + output_tokens
            
            AIUsage.objects.create(
                business=business,
                conversation=conv,
                model="fallback",
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
            )
            print(f"Created fallback conversation and usage record")
        except Exception as e:
            print(f"Error creating fallback conversation: {e}")
        
        return {
            "question": question,
            "answer": fallback,
            "match_count": 0,
            "results": [],
            "sources": []
        }

    # Continue with normal flow if chunks exist

    system_instruction = chatbot.system_instructions if chatbot else (
        "You are a helpful assistant for question answering over business documents. "
        "Answer the question using only the context provided. "
        "If the context does not contain the answer, say you do not know."
    )
    prompt = build_chat_prompt(question, chunks, chatbot)

    model = _resolve_model_name(chatbot.model if chatbot else settings.GEMINI_CHAT_MODEL)
    temperature = chatbot.temperature if chatbot else 0.0
    max_tokens = chatbot.max_response_length if chatbot else 1000

    client = genai.Client(api_key=settings.GEMINI_API_KEY)

    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=temperature,
                max_output_tokens=max_tokens,
            ),
        )
    except Exception as exc:
        if "not available" not in str(exc) and "404" not in str(exc):
            raise
        fallback_model = _resolve_model_name(settings.GEMINI_CHAT_MODEL)
        response = client.models.generate_content(
            model=fallback_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=temperature,
                max_output_tokens=max_tokens,
            ),
        )

    # Extract tokens from response - multiple possible locations
    input_tokens = 0
    output_tokens = 0
    total_tokens = 0

    # Try different ways to get token usage
    try:
        # Method 1: usage_metadata
        if hasattr(response, 'usage_metadata'):
            usage = response.usage_metadata
            input_tokens = getattr(usage, 'prompt_token_count', 0) or 0
            output_tokens = getattr(usage, 'candidates_token_count', 0) or 0
            total_tokens = getattr(usage, 'total_token_count', 0) or 0
            print(f"Token usage from metadata: input={input_tokens}, output={output_tokens}, total={total_tokens}")
    except Exception as e:
        print(f"Error extracting usage_metadata: {e}")

    # Method 2: If metadata not available, estimate from response
    if total_tokens == 0:
        # We'll estimate after we get the answer text
        print("No token metadata found, will estimate after getting answer")

    answer_text = getattr(response, "text", None)
    if not answer_text:
        candidates = getattr(response, "candidates", None) or []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            parts = getattr(content, "parts", None) or []
            text_parts = []
            for part in parts:
                part_text = getattr(part, "text", None)
                if part_text:
                    text_parts.append(part_text)
            if text_parts:
                answer_text = "".join(text_parts)
                break

    if not answer_text:
        answer_text = (
            chatbot.fallback_response
            if chatbot
            else "I'm sorry, I couldn't find information about that in the documents."
        )

    # Estimate tokens if we don't have them from metadata
    if total_tokens == 0:
        input_tokens = len(prompt) // 4  # Rough estimation
        output_tokens = len(answer_text) // 4
        total_tokens = input_tokens + output_tokens
        print(f"Estimated token usage: input={input_tokens}, output={output_tokens}, total={total_tokens}")

    # Sanitize LLM formatting for a cleaner assistant response. Remove
    # markdown bold/italic markers and trim excessive whitespace.
    try:
        # Remove ** and * markers
        answer_text = re.sub(r"\*{1,2}", "", str(answer_text))
        # Collapse multiple blank lines
        answer_text = re.sub(r"\n{3,}", "\n\n", answer_text).strip()
    except Exception:
        pass

    # Create conversation and messages
    print("About to create conversation and usage records...")
    conv = None
    try:
        conv = Conversation.objects.create(
            business=business,
            chatbot=chatbot,
            question=question,
            answer=answer_text,
            results=chunks,
        )
        print(f"Conversation created with ID: {conv.id}")

        Message.objects.create(conversation=conv, role=Message.ROLE_USER, content=question)
        Message.objects.create(conversation=conv, role=Message.ROLE_ASSISTANT, content=answer_text)
        print("Messages created")

    except Exception as e:
        # Log error but don't break response
        print(f"ERROR saving conversation: {e}")
        import traceback
        traceback.print_exc()
        conv = None

    # Always try to create AIUsage record, even if conversation failed
    try:
        print(f"Creating AIUsage record with tokens: input={input_tokens}, output={output_tokens}, total={total_tokens}")
        usage_record = AIUsage.objects.create(
            business=business,
            conversation=conv,  # Can be None if conversation creation failed
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            raw_response=str(response)[:1000] if hasattr(response, '__str__') else None,  # Limit size
        )
        print(f"AIUsage record created successfully with ID: {usage_record.id}")
    except Exception as e:
        # Log error but don't break response
        print(f"ERROR saving AIUsage: {e}")
        import traceback
        traceback.print_exc()

    # Prepare sources for response
    sources = []
    if chatbot and getattr(chatbot, "show_sources", False):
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
        "assistant_name": chatbot.name if chatbot else "Assistant",
        "match_count": len(chunks),
        "results": chunks,
        "sources": sources if chatbot and chatbot.show_sources else [],
    }
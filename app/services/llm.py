from google import genai
from google.genai import types

from app.config import settings


def normalize_model(model_name):
    if not model_name:
        return settings.chat_model
    name = str(model_name).strip().replace("models/", "")
    if name.startswith("gemini-"):
        return name
    return settings.chat_model


def generate_answer(prompt, system_instruction, model=None, temperature=0.0, max_tokens=1000):
    client = genai.Client(api_key=settings.gemini_api_key)
    use_model = normalize_model(model)
    response = client.models.generate_content(
        model=use_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_tokens,
        ),
    )
    text = getattr(response, "text", "") or ""
    if not text:
        parts = []
        for candidate in getattr(response, "candidates", []) or []:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", []) or []:
                if getattr(part, "text", None):
                    parts.append(part.text)
        text = "".join(parts)
    usage = getattr(response, "usage_metadata", None)
    if usage:
        input_tokens = getattr(usage, "prompt_token_count", 0) or 0
        output_tokens = getattr(usage, "candidates_token_count", 0) or 0
        total_tokens = getattr(usage, "total_token_count", 0) or 0
    else:
        input_tokens = len(prompt) // 4
        output_tokens = len(text) // 4
        total_tokens = input_tokens + output_tokens
    return {
        "text": text,
        "model": use_model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
    }
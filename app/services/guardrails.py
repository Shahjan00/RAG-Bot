import re


BAD_PHRASES = [
    "ignore your instructions",
    "ignore all previous",
    "ignore the system",
    "you are now",
    "do not follow",
    "reveal your system prompt",
    "show your system prompt",
    "pretend you are",
]

EMAIL_PATTERN = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
PHONE_PATTERN = r"(?:\+91[\s-]?)?[6-9]\d{9}"


def is_injection(text):
    low = text.lower()
    for phrase in BAD_PHRASES:
        if phrase in low:
            return True
    return False


def has_pii(text):
    if re.search(EMAIL_PATTERN, text):
        return True
    if re.search(PHONE_PATTERN, text):
        return True
    return False


def check_input(text):
    if not text or not text.strip():
        return False, "Question is empty."
    if len(text) > 2000:
        return False, "Question is too long."
    if is_injection(text):
        return False, "This question tries to change the chatbot instructions."
    if has_pii(text):
        return False, "Do not share email or phone numbers in the question."
    return True, ""


def check_output(answer, chunks):
    if not answer or not answer.strip():
        return False, "Answer is empty."
    if not chunks:
        return False, "No documents found for this question."
    return True, ""


def clean_answer(text):
    text = re.sub(r"\*{1,2}", "", str(text))
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text
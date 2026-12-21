import hashlib
import json
import time

from app.config import settings


_memory = {}
_memory_time = {}
TTL = 3600


def make_key(business_id, question, chatbot_id=None):
    text = str(business_id) + ":" + str(chatbot_id) + ":" + question.strip().lower()
    return "ragbot:" + hashlib.md5(text.encode()).hexdigest()


def get_redis():
    if not settings.redis_url:
        return None
    try:
        import redis
        client = redis.Redis.from_url(settings.redis_url, decode_responses=True)
        client.ping()
        return client
    except Exception:
        return None


def get_cached(business_id, question, chatbot_id=None):
    key = make_key(business_id, question, chatbot_id)
    client = get_redis()
    if client:
        try:
            raw = client.get(key)
            if raw:
                return json.loads(raw)
        except Exception:
            pass
    if key in _memory:
        value, saved_at = _memory[key], _memory_time[key]
        if time.time() - saved_at < TTL:
            return value
        del _memory[key]
        del _memory_time[key]
    return None


def set_cached(business_id, question, answer, chatbot_id=None):
    key = make_key(business_id, question, chatbot_id)
    client = get_redis()
    if client:
        try:
            client.setex(key, TTL, json.dumps(answer))
            return
        except Exception:
            pass
    _memory[key] = answer
    _memory_time[key] = time.time()


def clear_business_cache(business_id):
    client = get_redis()
    if client:
        try:
            for key in client.scan_iter(match="ragbot:*"):
                client.delete(key)
        except Exception:
            pass
    _memory.clear()
    _memory_time.clear()
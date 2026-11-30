import time


_hits = {}


def is_allowed(key, limit=20, window=60):
    now = time.time()
    times = _hits.get(key, [])
    times = [t for t in times if now - t < window]
    if len(times) >= limit:
        _hits[key] = times
        return False
    times.append(now)
    _hits[key] = times
    return True


def get_wait_time(key, limit=20, window=60):
    now = time.time()
    times = _hits.get(key, [])
    times = [t for t in times if now - t < window]
    if len(times) < limit:
        return 0
    return int(window - (now - times[0])) + 1
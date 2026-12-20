import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


class RateLimiter:
    def __init__(self, max_calls: int, period_seconds: int):
        self.max_calls = max_calls
        self.period_seconds = period_seconds
        self.calls = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        recent = self.calls[key]
        while recent and now - recent[0] > self.period_seconds:
            recent.popleft()
        if len(recent) >= self.max_calls:
            raise HTTPException(
                status_code=429,
                detail="Too many questions. Please wait a minute and try again.",
            )
        recent.append(now)


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
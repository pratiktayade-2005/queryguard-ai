import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app import main, rate_limit
from app.rate_limit import RateLimiter

client = TestClient(main.app)

FAKE_RESULT = {"status": "ok", "attempts": 1, "row_count": 0, "error": ""}


def test_allows_calls_up_to_the_limit_then_blocks():
    limiter = RateLimiter(max_calls=2, period_seconds=60)
    limiter.check("visitor")
    limiter.check("visitor")

    with pytest.raises(HTTPException) as error:
        limiter.check("visitor")

    assert error.value.status_code == 429


def test_each_visitor_has_their_own_limit():
    limiter = RateLimiter(max_calls=1, period_seconds=60)
    limiter.check("visitor-a")
    limiter.check("visitor-b")


def test_old_calls_expire(monkeypatch):
    class FakeTime:
        now = 1000.0

        @staticmethod
        def monotonic():
            return FakeTime.now

    monkeypatch.setattr(rate_limit, "time", FakeTime)
    limiter = RateLimiter(max_calls=1, period_seconds=60)
    limiter.check("visitor")

    FakeTime.now += 61

    limiter.check("visitor")


def test_ask_endpoint_returns_429_when_the_limit_is_passed(monkeypatch):
    monkeypatch.setattr(main, "ask", lambda question: FAKE_RESULT)
    monkeypatch.setattr(main, "ask_limiter", RateLimiter(max_calls=2, period_seconds=60))

    first = client.post("/api/ask", json={"question": "how many orders"})
    second = client.post("/api/ask", json={"question": "how many orders"})
    third = client.post("/api/ask", json={"question": "how many orders"})

    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert "Too many questions" in third.json()["detail"]


def test_forwarded_header_gives_each_real_visitor_their_own_limit(monkeypatch):
    monkeypatch.setattr(main, "ask", lambda question: FAKE_RESULT)
    monkeypatch.setattr(main, "ask_limiter", RateLimiter(max_calls=1, period_seconds=60))

    a = client.post("/api/ask", json={"question": "how many orders"}, headers={"X-Forwarded-For": "1.1.1.1"})
    b = client.post("/api/ask", json={"question": "how many orders"}, headers={"X-Forwarded-For": "2.2.2.2"})

    assert a.status_code == 200
    assert b.status_code == 200
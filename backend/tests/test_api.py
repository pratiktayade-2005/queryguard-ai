from decimal import Decimal
import pytest 
from app.rate_limit import RateLimiter
import psycopg
from fastapi.testclient import TestClient

from app import main
from app.llm import LLMError

client = TestClient(main.app)
@pytest.fixture(autouse=True)
def fresh_limiter(monkeypatch):
    monkeypatch.setattr(main, "ask_limiter", RateLimiter(max_calls=1000, period_seconds=60))
    
FAKE_RESULT = {
    "question": "",
    "status": "ok",
    "sql": "SELECT 1 LIMIT 100",
    "chart_type": "bar",
    "summary": "One number",
    "error": "",
    "attempts": 1,
    "columns": ["name", "revenue"],
    "rows": [("Nakul Bhandari", Decimal("135941.00"))],
    "row_count": 1,
    "latency_ms": 4,
    "trace": [{"attempt": 1, "sql": "SELECT 1 LIMIT 100", "outcome": "ok", "message": ""}],
}


def fake_ask(question):
    return {**FAKE_RESULT, "question": question}


def test_ask_returns_the_agent_result(monkeypatch):
    monkeypatch.setattr(main, "ask", fake_ask)

    response = client.post("/api/ask", json={"question": "Top 5 customers by revenue"})

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["question"] == "Top 5 customers by revenue"
    assert body["rows"] == [["Nakul Bhandari", 135941.0]]


def test_question_is_trimmed_before_it_reaches_the_agent(monkeypatch):
    monkeypatch.setattr(main, "ask", fake_ask)

    response = client.post("/api/ask", json={"question": "   Top 5 customers   "})

    assert response.json()["question"] == "Top 5 customers"


def test_blocked_outcome_is_still_http_200(monkeypatch):
    monkeypatch.setattr(main, "ask", lambda q: {**FAKE_RESULT, "status": "blocked", "rows": []})

    response = client.post("/api/ask", json={"question": "delete every order"})

    assert response.status_code == 200
    assert response.json()["status"] == "blocked"


def test_ai_problem_gives_503_with_a_clear_message(monkeypatch):
    def broken(question):
        raise LLMError("The AI service is busy or the free limit is reached.")

    monkeypatch.setattr(main, "ask", broken)

    response = client.post("/api/ask", json={"question": "anything at all"})

    assert response.status_code == 503
    assert "busy" in response.json()["detail"]


def test_database_down_gives_503(monkeypatch):
    def broken(question):
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setattr(main, "ask", broken)

    response = client.post("/api/ask", json={"question": "anything at all"})

    assert response.status_code == 503
    assert response.json()["detail"] == "Database is not reachable"


def test_too_short_or_empty_questions_are_rejected():
    assert client.post("/api/ask", json={"question": "hi"}).status_code == 422
    assert client.post("/api/ask", json={"question": "     "}).status_code == 422


def test_too_long_question_is_rejected():
    assert client.post("/api/ask", json={"question": "a" * 501}).status_code == 422


def test_missing_question_is_rejected():
    assert client.post("/api/ask", json={}).status_code == 422


def test_run_sql_blocks_a_delete_before_the_database():
    response = client.post("/api/run-sql", json={"sql": "DELETE FROM orders"})

    assert response.status_code == 403
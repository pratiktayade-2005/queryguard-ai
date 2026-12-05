import psycopg
import pytest

from app import agent
from app.security import SQLSecurityError
from app.sql_generator import SQLPlan


def plan(sql, chart="table", summary="test"):
    return SQLPlan(sql=sql, chart_type=chart, summary=summary)


def ok_result(sql="SELECT 1 LIMIT 100"):
    return {
        "sql": sql,
        "columns": ["n"],
        "rows": [(1,)],
        "row_count": 1,
        "latency_ms": 3,
    }


@pytest.fixture
def fakes(monkeypatch):
    """Replace the AI, the schema and the database so tests need none of them."""
    state = {"plans": [], "runs": [], "generate_calls": [], "run_calls": []}

    def fake_generate(question, schema, previous_sql="", error=""):
        state["generate_calls"].append({"previous_sql": previous_sql, "error": error})
        return state["plans"].pop(0)

    def fake_run(sql):
        state["run_calls"].append(sql)
        outcome = state["runs"].pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(agent, "get_schema", lambda: {})
    monkeypatch.setattr(agent, "generate_sql", fake_generate)
    monkeypatch.setattr(agent, "run_safe_query", fake_run)
    return state


def test_success_on_first_try(fakes):
    fakes["plans"] = [plan("SELECT 1", "bar", "One number")]
    fakes["runs"] = [ok_result()]

    result = agent.ask("anything")

    assert result["status"] == "ok"
    assert result["attempts"] == 1
    assert result["chart_type"] == "bar"
    assert result["rows"] == [(1,)]
    assert result["trace"][0]["outcome"] == "ok"


def test_database_error_is_fixed_on_second_try(fakes):
    fakes["plans"] = [plan("SELECT town FROM customers"), plan("SELECT city FROM customers")]
    fakes["runs"] = [
        psycopg.errors.UndefinedColumn('column "town" does not exist\nLINE 1: SELECT town'),
        ok_result("SELECT city FROM customers LIMIT 100"),
    ]

    result = agent.ask("customers per town")

    assert result["status"] == "ok"
    assert result["attempts"] == 2
    second_call = fakes["generate_calls"][1]
    assert second_call["previous_sql"] == "SELECT town FROM customers"
    assert second_call["error"] == 'column "town" does not exist'
    assert [t["outcome"] for t in result["trace"]] == ["error", "ok"]


def test_gives_up_after_three_attempts(fakes):
    fakes["plans"] = [plan("SELECT a"), plan("SELECT b"), plan("SELECT c")]
    fakes["runs"] = [psycopg.errors.UndefinedColumn("column x does not exist")] * 3

    result = agent.ask("bad question")

    assert result["status"] == "failed"
    assert result["attempts"] == 3
    assert "does not exist" in result["error"]
    assert len(fakes["run_calls"]) == 3


def test_security_block_is_never_retried(fakes):
    fakes["plans"] = [plan("DELETE FROM orders")]
    fakes["runs"] = [SQLSecurityError("Security Block: Only a single read-only SELECT query is allowed.")]

    result = agent.ask("delete everything")

    assert result["status"] == "blocked"
    assert result["attempts"] == 1
    assert len(fakes["generate_calls"]) == 1
    assert result["trace"][0]["outcome"] == "blocked"


def test_unanswerable_question_never_touches_the_database(fakes):
    fakes["plans"] = [plan("", summary="The tables have no weather data.")]

    result = agent.ask("weather in Pune?")

    assert result["status"] == "unanswerable"
    assert result["summary"] == "The tables have no weather data."
    assert fakes["run_calls"] == []


def test_database_down_is_not_retried(fakes):
    fakes["plans"] = [plan("SELECT 1")]
    fakes["runs"] = [psycopg.OperationalError("connection refused")]

    result = agent.ask("anything")

    assert result["status"] == "failed"
    assert result["attempts"] == 1
    assert result["error"] == "Database is not reachable"


def test_timeout_is_retried_with_a_hint(fakes):
    fakes["plans"] = [plan("SELECT heavy"), plan("SELECT light")]
    fakes["runs"] = [
        psycopg.errors.QueryCanceled("canceling statement due to statement timeout"),
        ok_result(),
    ]

    result = agent.ask("something heavy")

    assert result["status"] == "ok"
    assert result["attempts"] == 2
    assert "5 seconds" in fakes["generate_calls"][1]["error"]
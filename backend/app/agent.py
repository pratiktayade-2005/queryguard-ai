from typing import TypedDict

import psycopg
from langgraph.graph import StateGraph, START, END

from app.database import run_safe_query
from app.schema_loader import get_schema
from app.security import SQLSecurityError
from app.sql_generator import generate_sql

MAX_ATTEMPTS = 3


class AgentState(TypedDict):
    question: str
    schema: dict
    sql: str
    chart_type: str
    summary: str
    error: str
    attempts: int
    status: str
    columns: list
    rows: list
    row_count: int
    latency_ms: int
    trace: list


def load_schema_node(state: AgentState) -> dict:
    return {"schema": get_schema()}


def generate_node(state: AgentState) -> dict:
    plan = generate_sql(
        state["question"],
        state["schema"],
        previous_sql=state["sql"],
        error=state["error"],
    )
    update = {
        "sql": plan.sql,
        "chart_type": plan.chart_type,
        "summary": plan.summary,
        "attempts": state["attempts"] + 1,
    }
    if not plan.sql.strip():
        update["status"] = "unanswerable"
    return update


def execute_node(state: AgentState) -> dict:
    attempt_sql = state["sql"]

    def failure(status: str, message: str, outcome: str) -> dict:
        entry = {
            "attempt": state["attempts"],
            "sql": attempt_sql,
            "outcome": outcome,
            "message": message,
        }
        return {"status": status, "error": message, "trace": state["trace"] + [entry]}

    def retry_or_fail(message: str, outcome: str) -> dict:
        status = "retry" if state["attempts"] < MAX_ATTEMPTS else "failed"
        return failure(status, message, outcome)

    try:
        result = run_safe_query(attempt_sql)
    except SQLSecurityError as e:
        return failure("blocked", str(e), "blocked")
    except psycopg.errors.QueryCanceled:
        return retry_or_fail(
            "The query took longer than 5 seconds. Write a simpler or more selective query.",
            "timeout",
        )
    except psycopg.OperationalError:
        return failure("failed", "Database is not reachable", "database_down")
    except psycopg.Error as e:
        return retry_or_fail(str(e).splitlines()[0], "error")

    entry = {
        "attempt": state["attempts"],
        "sql": result["sql"],
        "outcome": "ok",
        "message": "",
    }
    return {
        "status": "ok",
        "error": "",
        "sql": result["sql"],
        "columns": result["columns"],
        "rows": result["rows"],
        "row_count": result["row_count"],
        "latency_ms": result["latency_ms"],
        "trace": state["trace"] + [entry],
    }


def route_after_generate(state: AgentState) -> str:
    return "end" if state["status"] == "unanswerable" else "execute"


def route_after_execute(state: AgentState) -> str:
    return "generate" if state["status"] == "retry" else "end"


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("load_schema", load_schema_node)
    graph.add_node("generate", generate_node)
    graph.add_node("execute", execute_node)

    graph.add_edge(START, "load_schema")
    graph.add_edge("load_schema", "generate")
    graph.add_conditional_edges(
        "generate", route_after_generate, {"execute": "execute", "end": END}
    )
    graph.add_conditional_edges(
        "execute", route_after_execute, {"generate": "generate", "end": END}
    )
    return graph.compile()


agent_graph = build_graph()

RESULT_KEYS = [
    "question", "status", "sql", "chart_type", "summary", "error",
    "attempts", "columns", "rows", "row_count", "latency_ms", "trace",
]


def ask(question: str) -> dict:
    initial = {
        "question": question,
        "schema": {},
        "sql": "",
        "chart_type": "table",
        "summary": "",
        "error": "",
        "attempts": 0,
        "status": "",
        "columns": [],
        "rows": [],
        "row_count": 0,
        "latency_ms": 0,
        "trace": [],
    }
    final = agent_graph.invoke(initial)
    return {key: final[key] for key in RESULT_KEYS}
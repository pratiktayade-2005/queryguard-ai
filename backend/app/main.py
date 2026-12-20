import logging
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, StringConstraints
import psycopg

from app.agent import ask
from app.database import run_safe_query
from app.llm import LLMError
from app.rate_limit import RateLimiter, client_key
from app.schema_loader import get_schema
from app.security import validate_and_sanitize_sql, SQLSecurityError

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("queryguard")

app = FastAPI(title="QueryGuard AI")

ask_limiter = RateLimiter(max_calls=10, period_seconds=60)


def limit_asks(request: Request):
    ask_limiter.check(client_key(request))


class SQLRequest(BaseModel):
    sql: str


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)]


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/schema")
def schema():
    try:
        return get_schema()
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail="Database is not reachable")


@app.post("/api/validate-sql")
def validate_sql(request: SQLRequest):
    try:
        clean_sql = validate_and_sanitize_sql(request.sql)
        return {"allowed": True, "sql": clean_sql}
    except SQLSecurityError as e:
        return {"allowed": False, "reason": str(e)}


@app.post("/api/run-sql")
def run_sql(request: SQLRequest):
    try:
        return run_safe_query(request.sql)
    except SQLSecurityError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except psycopg.errors.QueryCanceled:
        raise HTTPException(
            status_code=408,
            detail="The query took longer than 5 seconds and was stopped",
        )
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail="Database is not reachable")
    except psycopg.Error as e:
        raise HTTPException(status_code=400, detail=str(e).splitlines()[0])


@app.post("/api/ask", dependencies=[Depends(limit_asks)])
def ask_question(request: AskRequest):
    try:
        result = ask(request.question)
    except LLMError as e:
        logger.error("ask failed, AI service problem: %s", e)
        raise HTTPException(status_code=503, detail=str(e))
    except psycopg.OperationalError:
        logger.error("ask failed, database is not reachable")
        raise HTTPException(status_code=503, detail="Database is not reachable")

    logger.info(
        "ask status=%s attempts=%s rows=%s",
        result["status"], result["attempts"], result["row_count"],
    )
    if result["status"] == "blocked":
        logger.warning("blocked question=%r reason=%s", request.question, result["error"])
    return result
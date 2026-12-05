from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import psycopg

from app.database import run_safe_query
from app.schema_loader import get_schema
from app.security import validate_and_sanitize_sql, SQLSecurityError

app = FastAPI(title="QueryGuard AI")


class SQLRequest(BaseModel):
    sql: str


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
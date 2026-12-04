from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import psycopg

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
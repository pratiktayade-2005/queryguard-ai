from fastapi import FastAPI, HTTPException
import psycopg

from app.schema_loader import get_schema

app = FastAPI(title="QueryGuard AI")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/schema")
def schema():
    try:
        return get_schema()
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail="Database is not reachable")
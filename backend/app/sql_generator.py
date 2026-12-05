from typing import Literal
from pydantic import BaseModel, Field

from app.llm import ask_llm_structured
from app.prompts import SYSTEM_PROMPT, schema_to_text, build_user_prompt


class SQLPlan(BaseModel):
    sql: str = Field(description="One PostgreSQL SELECT query, or an empty string if the question cannot be answered")
    chart_type: Literal["bar", "line", "pie", "table"]
    summary: str = Field(description="One plain sentence that says what the query shows")


def generate_sql(question: str, schema: dict, previous_sql: str = "", error: str = "") -> SQLPlan:
    prompt = build_user_prompt(question, schema_to_text(schema), previous_sql, error)
    return ask_llm_structured(prompt, SQLPlan, system=SYSTEM_PROMPT)
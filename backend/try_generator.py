import time

from app.llm import LLMError
from app.schema_loader import get_schema
from app.sql_generator import generate_sql
from app.database import run_safe_query
from app.security import SQLSecurityError

QUESTIONS = [
    "Top 5 customers by revenue",
    "Monthly sales for 2026",
    "What is the weather in Pune?",
]


def show(plan):
    print("  chart:  ", plan.chart_type)
    print("  summary:", plan.summary)
    print("  sql:    ", plan.sql or "(empty)")


schema = get_schema()

try:
    for question in QUESTIONS:
        print("\nQUESTION:", question)
        plan = generate_sql(question, schema)
        show(plan)

        if plan.sql:
            try:
                result = run_safe_query(plan.sql)
                print("  RAN OK:", result["row_count"], "rows, first row:", result["rows"][0] if result["rows"] else None)
            except SQLSecurityError as e:
                print("  BLOCKED BY GUARD:", e)
            except Exception as e:
                print("  DATABASE ERROR:", str(e).splitlines()[0])
        time.sleep(4)

    print("\nRETRY TEST: the AI sees its own mistake")
    fixed = generate_sql(
        "How many customers are in each town?",
        schema,
        previous_sql="SELECT town, COUNT(*) FROM customers GROUP BY town",
        error='column "town" does not exist',
    )
    show(fixed)
except LLMError as e:
    print("LLM problem:", e)
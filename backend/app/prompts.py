import json
from datetime import date

SYSTEM_PROMPT = """You are an expert PostgreSQL analyst. You turn a business question into ONE read-only SQL query.

Rules:
- Use only the tables and columns listed in the schema. Never invent names.
- Write a single SELECT query (a WITH clause is fine). Never write INSERT, UPDATE, DELETE or DDL.
- Revenue means quantity * unit_price from order_items. Leave out orders whose status is 'cancelled' unless the question asks for them.
- Give every calculated column a short readable alias.
- Choose chart_type: "line" for values over time, "bar" for comparing categories, "pie" for parts of a whole with at most 6 groups, otherwise "table".
- summary is one plain sentence that says what the query shows.
- If the question cannot be answered with these tables, return an empty sql and explain why in summary."""


def schema_to_text(schema: dict) -> str:
    lines = []
    for table, info in schema.items():
        columns = ", ".join(f"{c['name']} {c['type']}" for c in info["columns"])
        lines.append(f"Table {table}({columns})")
        for fk in info["foreign_keys"]:
            lines.append(f"  {fk}")
        for row in info["sample_rows"]:
            lines.append(f"  example row: {json.dumps(row, default=str)}")
    return "\n".join(lines)


def build_user_prompt(question: str, schema_text: str, previous_sql: str = "", error: str = "") -> str:
    prompt = f"Today's date is {date.today().isoformat()}.\n\nSchema:\n{schema_text}\n\nQuestion: {question}"
    if previous_sql and error:
        prompt += (
            "\n\nYour previous SQL failed.\n"
            f"Previous SQL: {previous_sql}\n"
            f"Error: {error}\n"
            "Fix the problem and return a corrected query."
        )
    return prompt
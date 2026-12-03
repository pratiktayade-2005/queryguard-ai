import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

ALLOWED_TABLES = {"customers", "products", "orders", "order_items"}

FORBIDDEN_NAMES = [
    "Insert", "Update", "Delete", "Drop", "Alter", "AlterTable", "Create",
    "Command", "Merge", "TruncateTable", "Copy", "Set", "Into",
]
FORBIDDEN_NODES = tuple(getattr(exp, n) for n in FORBIDDEN_NAMES if hasattr(exp, n))

BLOCKED_FUNCTION_PREFIXES = ("pg_", "lo_", "dblink", "set_config", "current_setting")


class SQLSecurityError(Exception):
    pass







def validate_and_sanitize_sql(raw_sql: str, max_limit: int = 100) -> str:
    if not raw_sql or not raw_sql.strip():
        raise SQLSecurityError("Security Block: The query is empty.")

    try:
        statements = [s for s in sqlglot.parse(raw_sql, dialect="postgres") if s is not None]
    except ParseError as e:
        raise SQLSecurityError(f"Security Block: The SQL could not be parsed. {e}")

    if len(statements) != 1:
        raise SQLSecurityError("Security Block: Exactly one SQL statement is allowed.")

    ast = statements[0]



    if not isinstance(ast, exp.Select):
        raise SQLSecurityError("Security Block: Only a single read-only SELECT query is allowed.")

    if ast.args.get("into") is not None or ast.args.get("locks"):
        raise SQLSecurityError("Security Block: SELECT INTO and row locking are not allowed.")

    for node in ast.walk():
        if isinstance(node, FORBIDDEN_NODES):
            raise SQLSecurityError(
                f"Security Block: Forbidden SQL operation detected ({type(node).__name__})."
            )
        







    for node in ast.find_all(exp.Anonymous):
        if node.name.lower().startswith(BLOCKED_FUNCTION_PREFIXES):
            raise SQLSecurityError(f"Security Block: Function '{node.name}' is not allowed.")
        



    cte_names = {cte.alias.lower() for cte in ast.find_all(exp.CTE)}
    for table in ast.find_all(exp.Table):
        name = table.name.lower()
        if name in cte_names and not table.db:
            continue
        if table.db and table.db.lower() != "public":
            raise SQLSecurityError(f"Security Block: Schema '{table.db}' is not allowed.")
        if name not in ALLOWED_TABLES:
           raise SQLSecurityError(f"Security Block: Table '{table.name}' is not allowed.")


    limit = ast.args.get("limit")
    current = None
    if limit is not None and isinstance(limit.expression, exp.Literal) and limit.expression.is_int:
        current = int(limit.expression.name)
    if current is None or current > max_limit:
        ast = ast.limit(max_limit)

    return ast.sql(dialect="postgres", comments=False)
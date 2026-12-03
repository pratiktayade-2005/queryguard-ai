from psycopg import sql
from app.database import get_readonly_connection

ALLOWED_TABLES = ["customers","products","orders","order_items"]


def get_schema():
    with get_readonly_connection() as conn:
        columns = conn.execute(
            """
            SELECT table_name, column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = ANY(%s)
            ORDER BY table_name, ordinal_position
            """,
            (ALLOWED_TABLES,),
        ).fetchall()




        foreign_keys = conn.execute(
            """
            SELECT conrelid::regclass::text, pg_get_constraintdef(oid)
            FROM pg_constraint
            WHERE contype = 'f' AND connamespace = 'public'::regnamespace
            """
        ).fetchall()




        schema = {
            table: {"columns": [], "foreign_keys": [], "sample_rows": []}
            for table in ALLOWED_TABLES
        }

        for table, column, data_type, nullable in columns:
            schema[table]["columns"].append(
                {"name": column, "type": data_type, "nullable": nullable == "YES"}
            )

        for table, definition in foreign_keys:
            if table in schema:
                schema[table]["foreign_keys"].append(definition)




        for table in ALLOWED_TABLES:
            cursor = conn.execute(
                sql.SQL("SELECT * FROM {} LIMIT 2").format(sql.Identifier(table))
            )
            names = [d.name for d in cursor.description]
            schema[table]["sample_rows"] = [
                dict(zip(names, row)) for row in cursor.fetchall()
            ]

    return schema



if __name__ == "__main__":
    import json

    print(json.dumps(get_schema(), indent=2, default=str))
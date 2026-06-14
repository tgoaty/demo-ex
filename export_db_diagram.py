import sqlite3

from app.paths import DB_PATH


def main():
    if not DB_PATH.exists():
        raise SystemExit("База данных не найдена. Сначала выполните: python import_data.py")

    with sqlite3.connect(DB_PATH) as conn:
        tables = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            )
        ]

        print("erDiagram")
        for table in tables:
            print(f"    {table} {{")
            for col in conn.execute(f"PRAGMA table_info({table})"):
                col_name = col[1]
                col_type = col[2] or "TEXT"
                pk = " PK" if col[5] else ""
                print(f"        {col_type} {col_name}{pk}")
            print("    }")

        for table in tables:
            for fk in conn.execute(f"PRAGMA foreign_key_list({table})"):
                ref_table = fk[2]
                from_col = fk[3]
                to_col = fk[4]
                print(f"    {ref_table} ||--o{{ {table} : \"{to_col} to {from_col}\"")


if __name__ == "__main__":
    main()

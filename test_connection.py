import argparse
import os
import sys

import oracledb

from database import get_connection, oracle_identifier


def main() -> int:
    parser = argparse.ArgumentParser(description="Check access to Oracle reporting views.")
    parser.add_argument("--view", help="Preview one DBA-approved view in ORACLE_SCHEMA.")
    parser.add_argument("--limit", type=int, default=5, choices=range(1, 101), metavar="1-100")
    args = parser.parse_args()

    try:
        schema = oracle_identifier(os.getenv("ORACLE_SCHEMA", ""), "ORACLE_SCHEMA in .env")
        view = oracle_identifier(args.view, "--view") if args.view is not None else None

        with get_connection() as connection:
            connection.call_timeout = 15_000
            print(f"Connected to Oracle {connection.version}.")

            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT view_name FROM all_views WHERE owner = :owner ORDER BY view_name",
                    owner=schema,
                )
                views = [name for (name,) in cursor]
                if not views:
                    raise ValueError(f"No views are visible in {schema}. Confirm the schema and grants.")

                for name in views:
                    print(f"{schema}.{name}")

                if view is not None:
                    if view not in views:
                        raise ValueError(f"{schema}.{view} is not visible to this Oracle account.")
                    cursor.execute(
                        f'SELECT * FROM "{schema}"."{view}" WHERE ROWNUM <= :row_limit',
                        row_limit=args.limit,
                    )
                    print(f"\nPreview of {schema}.{view}")
                    print(", ".join(column.name for column in cursor.description))
                    rows = cursor.fetchall()
                    for row in rows:
                        print(row)
                    print(f"Fetched {len(rows)} row(s).")
    except (ValueError, oracledb.Error) as error:
        print(f"Oracle check failed. {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

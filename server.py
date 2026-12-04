import os
from typing import Literal, TypedDict

import oracledb
from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from mcp.types import ToolAnnotations

from database import get_connection, oracle_identifier

mcp = FastMCP("Oracle ERP")


class ViewPreview(TypedDict):
    columns: list[str]
    rows: list[list[str | None]]
    preview: Literal[True]


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def list_views() -> list[str]:
    """List Oracle reporting views approved for use with Claude."""
    entries = os.getenv("ORACLE_ALLOWED_VIEWS", "").split(",")
    try:
        names = [
            oracle_identifier(entry, "ORACLE_ALLOWED_VIEWS")
            for entry in map(str.strip, entries)
            if entry
        ]
    except ValueError as error:
        raise ToolError(str(error)) from None
    return list(dict.fromkeys(names))


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def read_view(view_name: str, limit: int = 20) -> ViewPreview:
    """Return column names and up to 100 sample rows from an approved view."""
    view = view_name.strip().upper()
    if view not in list_views():
        raise ToolError("Choose an approved view from list_views.")
    limit = max(1, min(limit, 100))

    try:
        schema = oracle_identifier(os.getenv("ORACLE_SCHEMA", ""), "ORACLE_SCHEMA in .env")
        with get_connection() as connection:
            connection.call_timeout = 15_000
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT 1 FROM all_views WHERE owner = :owner AND view_name = :view_name",
                    owner=schema,
                    view_name=view,
                )
                if cursor.fetchone() is None:
                    raise ToolError(
                        "The configured view is not visible to the Oracle account. Check the schema and grants."
                    )
                cursor.execute(
                    f'SELECT * FROM "{schema}"."{view}" WHERE ROWNUM <= :row_limit',
                    row_limit=limit,
                )
                return {
                    "columns": [column.name for column in cursor.description],
                    "rows": [
                        [str(value) if value is not None else None for value in row]
                        for row in cursor.fetchall()
                    ],
                    "preview": True,
                }
    except ValueError as error:
        raise ToolError(str(error)) from None
    except oracledb.Error as error:
        details = error.args[0] if error.args else None
        code = getattr(details, "full_code", "Oracle error")
        raise ToolError(f"Oracle preview failed ({code}). Run test_connection.py for local diagnostics.") from None


if __name__ == "__main__":
    mcp.run(transport="stdio")

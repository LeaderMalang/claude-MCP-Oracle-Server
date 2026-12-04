import os
import re
from pathlib import Path

import oracledb
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"), interpolate=False)


def oracle_identifier(value: str, label: str) -> str:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_$#]{0,127}", value):
        raise ValueError(f"{label} must be a standard unquoted Oracle identifier.")
    return value.upper()


def get_connection() -> oracledb.Connection:
    """Connect using the DBA-provided service name and read-only account."""
    keys = ("ORACLE_HOST", "ORACLE_SERVICE", "ORACLE_USER", "ORACLE_PASSWORD")
    settings = {key: os.getenv(key, "") for key in keys}
    missing = [key for key, value in settings.items() if not value]
    if missing:
        raise ValueError(f"Set {', '.join(missing)} in .env.")

    try:
        port = int(os.getenv("ORACLE_PORT", "1521"))
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        raise ValueError("ORACLE_PORT must be an integer from 1 to 65535.")

    return oracledb.connect(
        host=settings["ORACLE_HOST"],
        port=port,
        service_name=settings["ORACLE_SERVICE"],
        user=settings["ORACLE_USER"],
        password=settings["ORACLE_PASSWORD"],
        tcp_connect_timeout=10,
    )

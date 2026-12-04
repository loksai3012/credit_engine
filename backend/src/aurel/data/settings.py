from __future__ import annotations

import os
import re


def configure_duckdb(connection) -> None:
    threads = int(os.getenv("AUREL_DUCKDB_THREADS", "2"))
    if not 1 <= threads <= 4:
        raise ValueError("AUREL_DUCKDB_THREADS must be between 1 and 4.")
    memory_limit = os.getenv("AUREL_DUCKDB_MEMORY_LIMIT", "3GB").upper()
    if not re.fullmatch(r"\d+(?:\.\d+)?(?:KB|MB|GB)", memory_limit):
        raise ValueError("AUREL_DUCKDB_MEMORY_LIMIT must be a size such as 3GB or 3500MB.")
    connection.execute(f"SET memory_limit='{memory_limit}'")
    connection.execute(f"SET threads={threads}")

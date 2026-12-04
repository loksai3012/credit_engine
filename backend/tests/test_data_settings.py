import pytest

from aurel.data.settings import configure_duckdb


def test_duckdb_threads_are_bounded(monkeypatch):
    class Connection:
        def __init__(self):
            self.statements = []

        def execute(self, statement):
            self.statements.append(statement)

    connection = Connection()
    monkeypatch.setenv("AUREL_DUCKDB_THREADS", "4")
    monkeypatch.setenv("AUREL_DUCKDB_MEMORY_LIMIT", "3500MB")
    configure_duckdb(connection)
    assert connection.statements == ["SET memory_limit='3500MB'", "SET threads=4"]
    monkeypatch.setenv("AUREL_DUCKDB_THREADS", "5")
    with pytest.raises(ValueError):
        configure_duckdb(connection)


def test_duckdb_memory_limit_rejects_sql_fragments(monkeypatch):
    monkeypatch.setenv("AUREL_DUCKDB_MEMORY_LIMIT", "3GB'; DROP TABLE x; --")
    with pytest.raises(ValueError):
        configure_duckdb(object())

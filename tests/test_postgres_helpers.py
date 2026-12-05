"""Postgres'ga o'girish yordamchilari (Postgres serverining o'zi bu yerda sinalmaydi)."""
from backend import database


def test_placeholders_are_translated():
    assert database._to_postgres("SELECT * FROM t WHERE a = ? AND b = ?") == "SELECT * FROM t WHERE a = %s AND b = %s"


def test_every_table_is_translated_to_postgres_types():
    import inspect
    source = inspect.getsource(database.init_db)
    assert source.count("create(") >= 5
    ddl = database._ddl_for_postgres("id INTEGER PRIMARY KEY AUTOINCREMENT, salt BLOB NOT NULL, x REAL NOT NULL, n INTEGER")
    assert "BIGSERIAL PRIMARY KEY" in ddl and "BYTEA" in ddl and "DOUBLE PRECISION" in ddl
    assert "AUTOINCREMENT" not in ddl and "BLOB" not in ddl and "REAL " not in ddl and "INTEGER" in ddl


def test_no_sqlite_only_sql_is_left():
    import inspect
    text = inspect.getsource(database)
    assert "INSERT OR IGNORE" not in text and "lastrowid" not in text

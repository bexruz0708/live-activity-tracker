import pytest

from backend import config, database


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    """Har test o'zining bo'sh bazasida ishlaydi, haqiqiy data.db ga tegmaydi."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    database.init_db()


def add_user(username="Ali_01", user_id="u_TEST000001"):
    database.create_user(user_id, username, b"salt", b"hash")
    return user_id


def test_init_db_can_run_twice():
    database.init_db()
    database.init_db()


def test_username_is_unique_ignoring_case():
    add_user("Ali_01")
    with pytest.raises(database.UsernameTaken):
        database.create_user("u_TEST000002", "ali_01", b"s", b"h")


def test_find_user_ignores_case():
    add_user("Ali_01")
    assert database.find_user("ALI_01")["username"] == "Ali_01"
    assert database.find_user("nobody") is None


def test_token_lifecycle():
    uid = add_user()
    database.save_token("hash-abc", uid)
    assert database.find_user_by_token("hash-abc")["user_id"] == uid
    assert database.find_user_by_token("other-hash") is None
    database.delete_token("hash-abc")
    assert database.find_user_by_token("hash-abc") is None


def test_expired_token_is_rejected(monkeypatch):
    uid = add_user()
    database.save_token("hash-abc", uid)
    monkeypatch.setattr(config, "TOKEN_TTL_DAYS", -1)  # "eskirish chegarasi kelajakda" = hamma token eskirgan
    assert database.find_user_by_token("hash-abc") is None


def test_sessions_are_grouped_and_separated_per_user():
    samples = [[i * 20.0, 0.1, 0.2, 9.8] for i in range(100)]
    database.insert_window("u_A", "session-0001", "walking", samples, 50.0, "ua", "Pixel 6")
    database.insert_window("u_A", "session-0001", "walking", samples, 50.0, "ua", "Pixel 6")
    database.insert_window("u_B", "session-0002", "sitting", samples, 50.0, "ub", "unknown")

    mine = database.user_sessions("u_A")
    assert len(mine) == 1
    assert mine[0]["label"] == "walking"
    assert mine[0]["windows"] == 2

    stats = database.dataset_stats()
    assert stats["users"] == 2
    assert stats["by_label"]["walking"] == {"windows": 2, "sessions": 1}
    assert stats["by_label"]["sitting"] == {"windows": 1, "sessions": 1}

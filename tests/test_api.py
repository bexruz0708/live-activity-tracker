"""API sinovi: haqiqiy HTTP so'rovlar (server ishga tushirmasdan). Uchun: pip install -r requirements-dev.txt"""
import math
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from backend import config  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "test.db"))
    from app import app

    with TestClient(app) as c:  # 'with' lifespan'ni ishga tushiradi (jadvallar yaratiladi)
        yield c


def good_window(n=100, shake=1.5):
    """To'g'ri oyna. shake=0 bo'lsa telefon qimirlamaydi (stol ustida)."""
    return [[i * 20.0, 0.1, 0.2, 9.8 + shake * math.sin(i / 4)] for i in range(n)]


def register(client, username="Ali_01", password="secret123"):
    r = client.post("/api/register", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def post_window(client, headers, **overrides):
    body = {"session_id": "session-0001", "label": "walking", "samples": good_window(), "user_agent": "test"}
    body.update(overrides)
    return client.post("/api/windows", json=body, headers=headers)


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_duplicate_username_is_rejected_ignoring_case(client):
    register(client, "Ali_01")
    r = client.post("/api/register", json={"username": "ali_01", "password": "another123"})
    assert r.status_code == 409
    assert r.json()["detail"] == "username_taken"


def test_login_wrong_and_right_password(client):
    register(client, "Ali_01", "secret123")
    bad = client.post("/api/login", json={"username": "Ali_01", "password": "wrong-pass"})
    assert bad.status_code == 401
    assert bad.json()["detail"] == "bad_credentials"
    good = client.post("/api/login", json={"username": "ali_01", "password": "secret123"})
    assert good.status_code == 200
    assert "token" in good.json()


def test_protected_endpoints_need_a_token(client):
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/my/sessions").status_code == 401
    assert client.post("/api/windows", json={}).status_code == 401


def test_logout_invalidates_token(client):
    headers = register(client)
    assert client.get("/api/me", headers=headers).status_code == 200
    client.post("/api/logout", headers=headers)
    assert client.get("/api/me", headers=headers).status_code == 401


def test_save_window_and_see_it_in_history(client):
    headers = register(client)
    r = post_window(client, headers)
    assert r.status_code == 200
    assert r.json()["saved"] is True

    sessions = client.get("/api/my/sessions", headers=headers).json()["sessions"]
    assert len(sessions) == 1
    assert sessions[0]["label"] == "walking"


def test_each_user_sees_only_own_history(client):
    a = register(client, "User_A")
    b = register(client, "User_B")
    post_window(client, a)
    assert len(client.get("/api/my/sessions", headers=a).json()["sessions"]) == 1
    assert client.get("/api/my/sessions", headers=b).json()["sessions"] == []


def test_bad_window_gets_a_clear_code_not_a_crash(client):
    headers = register(client)
    r = post_window(client, headers, samples=good_window(20))  # juda qisqa oyna
    assert r.status_code == 400
    assert r.json()["detail"] == "bad_duration"


def test_unknown_activity_is_rejected(client):
    headers = register(client)
    assert post_window(client, headers, label="flying").status_code == 422


# ---------- jonli aniqlash ----------

@pytest.fixture
def trained_client(client, tmp_path, monkeypatch):
    """Sun'iy ma'lumotda o'qitilgan model bilan ishlaydigan mijoz."""
    import train
    from backend.model_service import service
    from tests import synthetic

    fake = tmp_path / "fake.db"
    synthetic.write_db(fake, n_people=6, sessions=2, windows_per_session=6, seed=2)
    models = tmp_path / "models"
    train.run(db_path=fake, models_dir=models, write_logs=False, quiet=True)
    live_db = str(tmp_path / "test.db")
    monkeypatch.setattr(config, "DB_PATH", live_db)
    monkeypatch.setattr(config, "MODELS_DIR", models)
    service.load()
    yield client, synthetic.make_windows(n_people=1, sessions=1, windows_per_session=2, seed=5)
    service.load()


def test_predict_without_model_is_503(client, tmp_path, monkeypatch):
    from backend.model_service import service
    monkeypatch.setattr(config, "MODELS_DIR", tmp_path / "none")
    service.load()
    h = register(client)
    r = client.post("/api/predict", json={"session_id": "session-0001", "samples": good_window()}, headers=h)
    assert r.status_code == 503 and r.json()["detail"] == "model_not_ready"
    assert client.get("/api/model").json()["ready"] is False


def test_predict_logs_and_labels(trained_client):
    client, windows = trained_client
    h = register(client)
    ids = []
    for w in windows:
        r = client.post("/api/predict", json={"session_id": "session-0001", "samples": w["samples"],
                                              "user_agent": w["user_agent"]}, headers=h)
        assert r.status_code == 200, r.text
        body = r.json()
        assert abs(sum(body["probabilities"].values()) - 1) < 1e-6 and body["model_version"] == "v1"
        ids.append(body["id"])
    ok = client.post("/api/predictions/label", json={"ids": ids, "label": "walking"}, headers=h)
    assert ok.json()["updated"] == len(ids)
    other = register(client, "Bobur_02")
    steal = client.post("/api/predictions/label", json={"ids": ids, "label": "sitting"}, headers=other)
    assert steal.json()["updated"] == 0                      # boshqaning bashoratini belgilab bo'lmaydi
    assert client.post("/api/predict", json={"session_id": "session-0001", "samples": good_window()}).status_code == 401


def test_my_summary_uses_corrected_label(trained_client):
    client, windows = trained_client
    h = register(client, "Summ_01")
    ids = []
    for w in windows[:3]:
        r = client.post("/api/predict", json={"session_id": "session-0002", "samples": w["samples"]}, headers=h)
        ids.append(r.json()["id"])
    client.post("/api/predictions/label", json={"ids": ids, "label": "walking"}, headers=h)
    days = client.get("/api/my/summary", headers=h).json()["days"]
    assert len(days) == 1 and days[0]["seconds"] == {"walking": 6}      # 3 oyna x 2 soniya, tuzatilgan label
    assert client.get("/api/my/summary").status_code == 401


def test_still_phone_cannot_be_saved_as_stairs(client):
    h = register(client, "Still_01")
    r = post_window(client, h, label="stairs_up", samples=good_window(shake=0.0))
    assert r.status_code == 400 and r.json()["detail"] == "no_movement"
    assert client.get("/api/my/sessions", headers=h).json()["sessions"] == []     # hech narsa saqlanmadi


def test_shaking_phone_cannot_be_saved_as_sitting(client):
    h = register(client, "Shake_01")
    r = post_window(client, h, label="sitting", samples=good_window(shake=8.0))
    assert r.status_code == 400 and r.json()["detail"] == "too_much_movement"
    assert post_window(client, h, label="sitting", samples=good_window(shake=0.0)).status_code == 200

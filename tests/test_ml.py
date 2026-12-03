"""ML sinovlari: feature'lar, bo'linish, o'qitish (sun'iy ma'lumot bilan), model xizmati."""
import json

import numpy as np
import pytest

from backend import config, database, devices
from ml import features, registry, split
from tests import synthetic


@pytest.fixture(scope="module")
def fake_db(tmp_path_factory):
    path = tmp_path_factory.mktemp("ml") / "fake.db"
    old = config.DB_PATH
    synthetic.write_db(path, n_people=6, sessions=2, windows_per_session=8, seed=1)
    yield path
    config.DB_PATH = old


def test_features_have_fixed_length_and_are_finite():
    row = synthetic.make_windows(n_people=1, sessions=1, windows_per_session=1)[0]
    x = features.WindowFeatures().transform([row["samples"]])
    assert x.shape == (1, len(features.FEATURE_NAMES))
    assert np.isfinite(x).all()


def test_features_do_not_depend_much_on_sample_rate():
    """Bir xil harakat 30 yoki 100 Hz da yozilsa, feature'lar deyarli bir xil bo'lishi kerak."""
    from tests.synthetic import _person, _signal
    rng = np.random.default_rng(0)
    person = _person(rng)
    out = []
    for rate in (30, 100):
        t = np.arange(int(2 * rate)) / rate
        xyz = _signal("walking", t, person, 0.0, np.random.default_rng(1))
        out.append(features.window_features(np.column_stack([t * 1000, xyz])))
    a, b = out
    i = features.FEATURE_NAMES.index("vert_std")
    assert abs(a[i] - b[i]) / a[i] < 0.1


def test_split_is_stable_and_never_changes_old_roles():
    users = [f"u_{i}" for i in range(8)]
    first = split.assign_new_roles(users, {})
    assert list(first.values()).count("test") >= 1 and list(first.values()).count("train") >= 2
    more = split.assign_new_roles(users + ["u_new"], first)
    assert set(more) == {"u_new"}


def test_split_waits_for_enough_people():
    assert split.assign_new_roles(["a", "b"], {}) == {}


def test_phone_model():
    ua = "Mozilla/5.0 (Linux; Android 13; SM-S918B) Chrome/120 Mobile"
    assert devices.phone_model(ua) == "SM-S918B"
    assert devices.phone_model(ua, "Pixel 7") == "Pixel 7"
    assert devices.phone_model("Mozilla/5.0 (Linux; Android 10; K) Chrome", "K") == "Android"
    assert devices.phone_model("Mozilla/5.0 (iPhone; CPU iPhone OS 17_1)") == "iPhone"


def test_train_dev_then_release(fake_db, tmp_path):
    import train
    models = tmp_path / "models"
    dev = train.run(db_path=fake_db, models_dir=models, log_dir=tmp_path / "docs", quiet=True)
    assert dev["status"] == "dev" and dev["test"] is None          # dev rejimida test ko'rilmaydi
    assert registry.current_version(models) == 1
    rel = train.run(db_path=fake_db, models_dir=models, log_dir=tmp_path / "docs", release=True, quiet=True)
    assert rel["version"] == 2 and rel["test"]["macro_f1"] > 0.5
    assert registry.current_version(models) == 1                    # yangi versiya o'zi jonliga chiqmaydi
    log = (tmp_path / "docs" / "experiment_log.csv").read_text().splitlines()
    assert len(log) == 1 + 14                                       # sarlavha + 2 marta 7 qator
    pipeline, meta = registry.load(models, 1)
    assert [n for n, _ in pipeline.steps][0] == "features"
    row = synthetic.make_windows(n_people=1, sessions=1, windows_per_session=1)[0]
    assert pipeline.predict([row["samples"]])[0] in meta["model"]["classes"]


def test_train_refuses_to_overwrite_a_version(fake_db, tmp_path):
    import train
    train.run(db_path=fake_db, models_dir=tmp_path, write_logs=False, quiet=True)
    with pytest.raises(train.TrainingError):
        train.run(db_path=fake_db, models_dir=tmp_path, version=1, write_logs=False, quiet=True)


def test_train_needs_data(tmp_path):
    import train
    with pytest.raises(train.TrainingError):
        train.run(db_path=tmp_path / "empty.db", models_dir=tmp_path / "m", write_logs=False, quiet=True)

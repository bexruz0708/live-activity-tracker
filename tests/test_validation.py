import pytest

from backend import validation


def make_window(n=100, step_ms=20.0, value=9.8):
    """n ta o'lchov, har step_ms da bittadan. 100 ta * 20 ms = 2 soniya (50 Hz)."""
    return [[i * step_ms, 0.1, 0.2, value] for i in range(n)]


def code_of(samples):
    with pytest.raises(validation.InvalidWindow) as e:
        validation.check_window(samples)
    return e.value.code


def test_valid_window_returns_sample_rate():
    assert validation.check_window(make_window()) == pytest.approx(50.0, rel=0.05)


def test_wrong_shape():
    samples = make_window()
    samples[3] = [60.0, 0.1, 0.2]  # z yo'q
    assert code_of(samples) == "bad_sample_shape"


def test_value_out_of_range():
    assert code_of(make_window(value=500.0)) == "value_out_of_range"


def test_nan_is_rejected():
    samples = make_window()
    samples[5][1] = float("nan")
    assert code_of(samples) == "value_out_of_range"


def test_timestamps_must_not_go_backwards():
    samples = make_window()
    samples[10][0] = 0.0
    assert code_of(samples) == "bad_timestamps"


def test_window_too_short():
    # 20 ta o'lchov * 20 ms = 0.38 soniya
    assert code_of(make_window(n=20, step_ms=20.0)) == "bad_duration"


def test_window_too_long():
    assert code_of(make_window(n=100, step_ms=100.0)) == "bad_duration"


def test_sensor_too_slow():
    # 20 ta o'lchov 4.9 soniyada = taxminan 3.9 Hz
    assert code_of(make_window(n=20, step_ms=257.0)) == "rate_too_low"

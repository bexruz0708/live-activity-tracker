from backend import summary


def test_summary_counts_time_steps_and_distance():
    days = summary.summarize([
        {"day": "2026-12-01", "activity": "walking", "windows": 30},     # 60 soniya
        {"day": "2026-12-01", "activity": "sitting", "windows": 150},    # 300 soniya
        {"day": "2026-12-02", "activity": "standing", "windows": 5},
    ])
    assert [d["day"] for d in days] == ["2026-12-02", "2026-12-01"]     # yangisi birinchi
    d = days[1]
    assert d["seconds"] == {"walking": 60, "sitting": 300}
    assert d["steps"] == 108 and d["distance_m"] == 76                  # 60*1.8 ; 108*0.7
    assert days[0]["steps"] == 0 and days[0]["distance_m"] == 0         # turib turish qadam emas

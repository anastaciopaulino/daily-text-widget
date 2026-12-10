from datetime import date, timedelta

from daily_text_widget.state import ReadTracker

DAY = date(2026, 12, 10)


def test_unread_by_default(tmp_path):
    assert ReadTracker(tmp_path / "state.json").is_read(DAY) is False


def test_mark_read_is_per_day(tmp_path):
    tracker = ReadTracker(tmp_path / "state.json")

    tracker.mark_read(DAY)

    assert tracker.is_read(DAY) is True
    assert tracker.is_read(DAY + timedelta(days=1)) is False


def test_state_survives_restart(tmp_path):
    path = tmp_path / "state.json"
    ReadTracker(path).mark_read(DAY)

    assert ReadTracker(path).is_read(DAY) is True


def test_mark_unread(tmp_path):
    tracker = ReadTracker(tmp_path / "state.json")
    tracker.mark_read(DAY)

    tracker.mark_unread()

    assert tracker.is_read(DAY) is False


def test_corrupted_state_means_unread(tmp_path):
    path = tmp_path / "state.json"
    path.write_text("lixo", encoding="utf-8")

    assert ReadTracker(path).is_read(DAY) is False

from datetime import date, timedelta

import pytest

from daily_text_widget.cache import JsonCache
from daily_text_widget.errors import NetworkError
from daily_text_widget.models import DailyText
from daily_text_widget.service import DailyTextService


class CountingFetcher:
    def __init__(self, error: Exception | None = None):
        self.calls = 0
        self.error = error

    def __call__(self, day: date) -> DailyText:
        self.calls += 1
        if self.error:
            raise self.error
        return DailyText(day, f"Dia {day}", "versículo", "comentário")


def make_service(tmp_path, fetcher):
    cache = JsonCache(tmp_path / "cache.json")
    return DailyTextService(fetcher, cache), cache


def test_fetches_and_stores_when_cache_is_empty(tmp_path):
    fetcher = CountingFetcher()
    service, cache = make_service(tmp_path, fetcher)

    text = service.get(date(2026, 12, 10))

    assert fetcher.calls == 1
    assert cache.load() == text


def test_uses_cache_when_it_has_the_day(tmp_path, sample_text):
    fetcher = CountingFetcher()
    service, cache = make_service(tmp_path, fetcher)
    cache.save(sample_text)

    assert service.get(sample_text.day) == sample_text
    assert fetcher.calls == 0


def test_force_ignores_cache(tmp_path, sample_text):
    fetcher = CountingFetcher()
    service, cache = make_service(tmp_path, fetcher)
    cache.save(sample_text)

    service.get(sample_text.day, force=True)

    assert fetcher.calls == 1


def test_new_day_fetches_again(tmp_path, sample_text):
    fetcher = CountingFetcher()
    service, cache = make_service(tmp_path, fetcher)
    cache.save(sample_text)

    service.get(sample_text.day + timedelta(days=1))

    assert fetcher.calls == 1


def test_falls_back_to_stale_cache_when_offline(tmp_path, sample_text):
    fetcher = CountingFetcher(error=NetworkError("offline"))
    service, cache = make_service(tmp_path, fetcher)
    cache.save(sample_text)

    result = service.get(sample_text.day + timedelta(days=1))

    assert result == sample_text


def test_raises_when_offline_and_no_cache(tmp_path):
    service, _ = make_service(tmp_path, CountingFetcher(error=NetworkError("offline")))

    with pytest.raises(NetworkError):
        service.get(date(2026, 12, 10))

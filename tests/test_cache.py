import json

from daily_text_widget.cache import JsonCache


def test_roundtrip(tmp_path, sample_text):
    cache = JsonCache(tmp_path / "sub" / "cache.json")

    cache.save(sample_text)

    assert cache.load() == sample_text


def test_missing_file_returns_none(tmp_path):
    assert JsonCache(tmp_path / "nao_existe.json").load() is None


def test_corrupted_file_returns_none(tmp_path):
    path = tmp_path / "cache.json"
    path.write_text("{ isto não é json", encoding="utf-8")

    assert JsonCache(path).load() is None


def test_incomplete_file_returns_none(tmp_path):
    path = tmp_path / "cache.json"
    path.write_text('{"day": "2026-12-10"}', encoding="utf-8")

    assert JsonCache(path).load() is None


def test_old_cache_without_fingerprint_is_ignored(tmp_path, sample_text):
    path = tmp_path / "cache.json"
    path.write_text(json.dumps(sample_text.to_dict()), encoding="utf-8")  # formato antigo

    assert JsonCache(path).load() is None


def test_cache_with_different_fingerprint_is_ignored(tmp_path, sample_text):
    path = tmp_path / "cache.json"
    JsonCache(path, fingerprint="a").save(sample_text)

    assert JsonCache(path, fingerprint="b").load() is None
    assert JsonCache(path, fingerprint="a").load() == sample_text

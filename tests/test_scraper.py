from datetime import date

import pytest
import requests

from daily_text_widget.errors import NetworkError, ParseError
from daily_text_widget.scraper import fetch_daily_text, parse_daily_text, url_for


def test_url_has_no_leading_zeros():
    assert url_for(date(2026, 1, 5)).endswith("/2026/1/5")


def test_parses_the_requested_day(sample_html):
    text = parse_daily_text(sample_html, date(2026, 12, 10))

    assert text.heading == "Quinta-feira, 10 de dezembro"
    assert text.scripture == "Versículo de exemplo do dia 10. — Ex. 10:10."
    assert text.commentary == (
        "Primeira parte do comentário do dia 10.\n\n"
        "Segunda parte do comentário do dia 10. xx 2 §§ 3-4"
    )


def test_does_not_leak_into_neighbouring_days(sample_html):
    text = parse_daily_text(sample_html, date(2026, 12, 9))

    assert "dia 10" not in text.commentary
    assert "Examine as Escrituras" not in text.commentary


def test_last_day_stops_before_footer(sample_html):
    text = parse_daily_text(sample_html, date(2026, 12, 11))

    assert "Rodapé" not in text.commentary


def test_day_1_does_not_match_day_11(sample_html):
    with pytest.raises(ParseError):
        parse_daily_text(sample_html, date(2026, 12, 1))


def test_missing_day_raises_parse_error(sample_html):
    with pytest.raises(ParseError):
        parse_daily_text(sample_html, date(2026, 3, 15))


class FakeResponse:
    def __init__(self, text: str, error: Exception | None = None):
        self.text = text
        self.encoding = None
        self._error = error

    def raise_for_status(self):
        if self._error:
            raise self._error


class FakeSession:
    def __init__(self, response: FakeResponse | None = None, error: Exception | None = None):
        self._response, self._error = response, error
        self.requested_url: str | None = None

    def get(self, url, **kwargs):
        self.requested_url = url
        if self._error:
            raise self._error
        return self._response


def test_fetch_requests_the_url_for_the_day(sample_html):
    session = FakeSession(FakeResponse(sample_html))

    text = fetch_daily_text(date(2026, 12, 10), session=session)

    assert session.requested_url == url_for(date(2026, 12, 10))
    assert text.day == date(2026, 12, 10)


def test_connection_error_becomes_network_error():
    session = FakeSession(error=requests.ConnectionError("sem internet"))

    with pytest.raises(NetworkError):
        fetch_daily_text(date(2026, 12, 10), session=session)


def test_http_error_becomes_network_error():
    response = FakeResponse("", error=requests.HTTPError("500"))

    with pytest.raises(NetworkError):
        fetch_daily_text(date(2026, 12, 10), session=FakeSession(response))


def test_strips_invisible_and_private_use_characters():
    html = (
        "<h2>Quinta-feira,\u00a010 de dezembro</h2>"
        "<p>Ele disse:\ue000\u200b \u2018apega-te\u2019 \ue001.</p>"
        "<p>Comen\u00adtário.</p>"
    )

    text = parse_daily_text(html, date(2026, 12, 10), ascii_quotes=False)

    assert text.scripture == "Ele disse: \u2018apega-te\u2019 ."
    assert text.commentary == "Comentário."
    assert text.heading == "Quinta-feira, 10 de dezembro"


def test_normalize_false_keeps_raw_characters():
    html = "<h2>10 de dezembro</h2><p>a\ue000b</p>"

    assert parse_daily_text(html, date(2026, 12, 10), normalize=False).scripture == "a\ue000b"


def test_ascii_quotes_option_replaces_curly_quotes():
    html = "<h2>10 de dezembro</h2><p>Ele \u2018apega-te\u2019 e \u201cvive\u201d.</p>"

    text = parse_daily_text(html, date(2026, 12, 10), ascii_quotes=True)

    assert text.scripture == "Ele 'apega-te' e \"vive\"."
    
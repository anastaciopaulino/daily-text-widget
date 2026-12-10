from datetime import date
from pathlib import Path

import pytest

from daily_text_widget.models import DailyText

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_html() -> str:
    return (FIXTURES / "sample_page.html").read_text(encoding="utf-8")


@pytest.fixture
def sample_text() -> DailyText:
    return DailyText(
        day=date(2026, 12, 10),
        heading="Quinta-feira, 10 de dezembro",
        scripture="Versículo de exemplo.",
        commentary="Comentário de exemplo.",
    )

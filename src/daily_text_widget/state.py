"""
Estado "já li o texto de hoje" (persistido para sobreviver a reinícios).
"""

from __future__ import annotations

import json
import logging
from datetime import date
from pathlib import Path

from .config import STATE_FILE
from .jsonio import write_json_atomic

log = logging.getLogger(__name__)


class ReadTracker:
    """Guarda o último dia marcado como lido.

    O estado é por dia: quando o dia muda, o texto novo volta a estar "por ler".
    """

    def __init__(self, path: Path = STATE_FILE) -> None:
        self.path = path

    def is_read(self, day: date) -> bool:
        return self._load() == day

    def mark_read(self, day: date) -> None:
        self._save(day.isoformat())

    def mark_unread(self) -> None:
        self._save(None)

    def _load(self) -> date | None:
        try:
            value = json.loads(self.path.read_text(encoding="utf-8")).get("read_day")
            return date.fromisoformat(value) if value else None
        except FileNotFoundError:
            return None
        except (OSError, ValueError, AttributeError, TypeError) as exc:
            log.warning("Estado ilegível (%s): %s", self.path, exc)
            return None

    def _save(self, value: str | None) -> None:
        try:
            write_json_atomic(self.path, {"read_day": value})
        except OSError as exc:
            log.warning("Não consegui gravar o estado: %s", exc)

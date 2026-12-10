"""
Modelos de dados.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class DailyText:
    """O texto de um determinado dia."""

    day: date
    heading: str  # ex.: "Quinta-feira, 10 de dezembro"
    scripture: str  # o versículo do dia
    commentary: str  # o comentário

    def to_dict(self) -> dict[str, str]:
        return {
            "day": self.day.isoformat(),
            "heading": self.heading,
            "scripture": self.scripture,
            "commentary": self.commentary,
        }

    @classmethod
    def from_dict(cls, data: dict[str, str]) -> DailyText:
        return cls(
            day=date.fromisoformat(data["day"]),
            heading=data["heading"],
            scripture=data["scripture"],
            commentary=data["commentary"],
        )

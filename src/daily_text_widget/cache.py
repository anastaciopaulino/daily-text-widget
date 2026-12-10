"""
Cache em disco do último texto obtido.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from .config import CACHE_FILE, CACHE_FINGERPRINT
from .jsonio import write_json_atomic
from .models import DailyText

log = logging.getLogger(__name__)


class JsonCache:
    """Guarda um único `DailyText` num ficheiro JSON."""

    def __init__(self, path: Path = CACHE_FILE, fingerprint: str = CACHE_FINGERPRINT) -> None:
        self.path = path
        # Identifica "como" o texto foi processado. Se mudar (nova versão do programa,
        # ASCII_QUOTES alterado...), o cache antigo é ignorado e o texto volta a ser pedido.
        self.fingerprint = fingerprint

    def load(self) -> DailyText | None:
        """Devolve o texto em cache, ou None se não existir ou estiver corrompido."""
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if data.get("fingerprint") != self.fingerprint:
                log.info("Cache de versão/configuração antiga; a ignorar.")
                return None
            return DailyText.from_dict(data)
        except FileNotFoundError:
            return None
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            log.warning("Cache ilegível (%s): %s", self.path, exc)
            return None

    def save(self, text: DailyText) -> None:
        """Uma falha de escrita não é fatal: o widget continua a funcionar."""
        try:
            write_json_atomic(self.path, {**text.to_dict(), "fingerprint": self.fingerprint})
        except OSError as exc:
            log.warning("Não consegui gravar o cache: %s", exc)

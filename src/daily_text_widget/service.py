"""
Lógica de negócio: decide entre cache e rede.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date

from .cache import JsonCache
from .errors import DailyTextError
from .models import DailyText

log = logging.getLogger(__name__)

Fetcher = Callable[[date], DailyText]


class DailyTextService:
    """Obtém o texto do dia, usando o cache sempre que possível."""

    def __init__(self, fetcher: Fetcher, cache: JsonCache) -> None:
        self._fetch = fetcher
        self._cache = cache

    def get(self, day: date, force: bool = False) -> DailyText:
        """Devolve o texto de `day`.

        - Se o cache já tem esse dia (e `force` é falso), não faz pedidos à rede.
        - Se a rede falhar, mostra o último texto guardado, se existir.
        """
        cached = self._cache.load()
        if cached is not None and cached.day == day and not force:
            return cached

        try:
            text = self._fetch(day)
        except DailyTextError as exc:
            if cached is not None:
                log.warning("Falha ao atualizar (%s); a usar o cache de %s.", exc, cached.day)
                return cached
            raise

        self._cache.save(text)
        return text

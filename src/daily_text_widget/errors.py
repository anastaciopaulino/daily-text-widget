"""
Exceções do projeto.
"""

from __future__ import annotations


class DailyTextError(Exception):
    """Erro base: qualquer falha ao obter o texto do dia."""


class NetworkError(DailyTextError):
    """Falha de rede (sem internet, timeout, resposta HTTP de erro...)."""


class ParseError(DailyTextError):
    """A página foi descarregada, mas o texto do dia não foi encontrado nela."""

"""
Download e extração do texto do dia a partir do site.
"""

from __future__ import annotations

import logging
import re
from datetime import date

import requests
from bs4 import BeautifulSoup

from . import config
from .config import BASE_URL, MONTHS_PT, REQUEST_TIMEOUT, USER_AGENT
from .errors import NetworkError, ParseError
from .models import DailyText
from .text_utils import normalize_text

log = logging.getLogger(__name__)

HEADING_TAGS = ["h1", "h2", "h3", "h4"]
# Linha de ligação que fecha o bloco de cada dia: marca o fim do texto.
END_MARKERS = ("Examine as Escrituras",)


def url_for(day: date) -> str:
    """URL da página que contém o texto do dia indicado (sem zeros à esquerda)."""
    return f"{BASE_URL}/{day.year}/{day.month}/{day.day}"


def _collapse_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def parse_daily_text(
    html: str,
    day: date,
    *,
    normalize: bool = True,
    ascii_quotes: bool | None = None,
) -> DailyText:
    """Extrai o texto de `day` do HTML da página.

    A página mostra vários dias seguidos (ontem, hoje, amanhã), cada um com um
    título do tipo "Quinta-feira, 10 de dezembro". Procuramos o título do dia
    pedido e juntamos os parágrafos que vêm depois dele, até ao título seguinte
    ou até à linha que fecha o bloco do dia.

    `ascii_quotes=None` usa a opção global de `config.ASCII_QUOTES`.
    """
    if ascii_quotes is None:
        ascii_quotes = config.ASCII_QUOTES
    clean = (
        (lambda t: normalize_text(t, ascii_quotes=ascii_quotes)) if normalize else _collapse_spaces
    )
    soup = BeautifulSoup(html, "html.parser")

    # \b evita que "1 de dezembro" corresponda a "11 de dezembro".
    pattern = re.compile(rf"\b{day.day} de {MONTHS_PT[day.month - 1]}\b", re.IGNORECASE)
    heading = next(
        (h for h in soup.find_all(HEADING_TAGS) if pattern.search(normalize_text(h.get_text()))),
        None,
    )
    if heading is None:
        raise ParseError(
            f"Não encontrei o texto de {day:%d/%m/%Y}. O HTML do site pode ter mudado."
        )

    paragraphs: list[str] = []
    for element in heading.find_all_next(["p", *HEADING_TAGS]):
        if element.name in HEADING_TAGS:  # chegámos ao dia seguinte
            break
        text = clean(element.get_text())
        if text.startswith(END_MARKERS):  # fim do bloco deste dia
            break
        if text:
            paragraphs.append(text)

    if not paragraphs:
        raise ParseError(f"Encontrei o título de {day:%d/%m/%Y}, mas sem conteúdo.")

    return DailyText(
        day=day,
        heading=clean(heading.get_text()),
        scripture=paragraphs[0],
        commentary="\n\n".join(paragraphs[1:]),  # um parágrafo por bloco
    )


def fetch_html(day: date, session: requests.Session | None = None) -> str:
    """Descarrega a página que contém o texto de `day`."""
    client = session or requests
    url = url_for(day)
    log.info("A pedir %s", url)
    try:
        response = client.get(url, headers={"User-Agent": USER_AGENT}, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise NetworkError(f"Não foi possível aceder ao site: {exc}") from exc

    response.encoding = "utf-8"
    return response.text


def fetch_daily_text(day: date, session: requests.Session | None = None) -> DailyText:
    """Descarrega e interpreta o texto de `day`."""
    return parse_daily_text(fetch_html(day, session), day)

"""
Limpeza de texto e diagnóstico de caracteres.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter

# Categorias Unicode que nunca queremos ver no ecrã:
# Cf = formatação invisível (zero-width, soft hyphen...), Co = uso privado (ícones de fontes
# especiais), Cs = surrogates, Cn = não atribuídos.
_DROP_CATEGORIES = {"Cf", "Co", "Cs", "Cn"}
_SPACE_CATEGORIES = {"Zs", "Zl", "Zp"}  # NBSP, espaços finos, separadores de linha...

_ASCII_QUOTES = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201a": "'",
        "\u201b": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u201e": '"',
    }
)


def normalize_text(text: str, *, ascii_quotes: bool = False) -> str:
    """Devolve `text` numa forma segura para mostrar em qualquer fonte.

    - normaliza para NFC (acentos "compostos");
    - remove caracteres invisíveis e de uso privado;
    - troca espaços "especiais" (NBSP, espaços finos) por espaços normais;
    - colapsa espaços repetidos;
    - opcionalmente troca aspas tipográficas por aspas simples/duplas ASCII.
    """
    out: list[str] = []
    for ch in unicodedata.normalize("NFC", text):
        category = unicodedata.category(ch)
        if category in _DROP_CATEGORIES:
            continue
        if category == "Cc" or category in _SPACE_CATEGORIES:
            out.append(" ")
        else:
            out.append(ch)
    cleaned = "".join(out)
    if ascii_quotes:
        cleaned = cleaned.translate(_ASCII_QUOTES)
    return re.sub(r"\s+", " ", cleaned).strip()


def describe_special_chars(text: str) -> list[tuple[str, int, str, str, int]]:
    """Lista os caracteres "estranhos" de `text`.

    Devolve tuplos (carácter, código Unicode, categoria, nome, ocorrências), ignorando letras
    (acentuadas ou não). Serve para descobrir de onde vêm caracteres mal desenhados.
    """
    counts = Counter(ch for ch in text if ord(ch) > 127 or unicodedata.category(ch) in {"Cc", "Cf"})
    rows = []
    for ch, count in counts.items():
        category = unicodedata.category(ch)
        if category.startswith("L"):
            continue
        rows.append((ch, ord(ch), category, unicodedata.name(ch, "<sem nome>"), count))
    return sorted(rows, key=lambda r: (-r[4], r[1]))

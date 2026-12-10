"""
Ponto de entrada: `python -m daily_text_widget` ou `daily-text-widget`.
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from datetime import date

from . import __version__
from .cache import JsonCache
from .errors import DailyTextError
from .scraper import fetch_daily_text, fetch_html, parse_daily_text
from .service import DailyTextService
from .state import ReadTracker
from .text_utils import describe_special_chars


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="daily-text-widget",
        description="Widget de desktop com o texto do dia.",
    )
    parser.add_argument(
        "--print",
        dest="print_only",
        action="store_true",
        help="mostra o texto no terminal em vez de abrir o widget",
    )
    parser.add_argument(
        "--refresh", action="store_true", help="ignora o cache e vai buscar o texto ao site"
    )
    parser.add_argument(
        "--inspect",
        action="store_true",
        help="lista os caracteres especiais do texto de hoje (diagnóstico de símbolos estranhos)",
    )
    parser.add_argument("-v", "--verbose", action="store_true", help="mensagens de diagnóstico")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args(argv)


def build_service() -> DailyTextService:
    return DailyTextService(fetcher=fetch_daily_text, cache=JsonCache())


def _print_rows(title: str, text: str) -> None:
    print(f"\n{title}")
    rows = describe_special_chars(text)
    if not rows:
        print("  (nenhum carácter especial)")
    for char, code, category, name, count in rows:
        print(f"  U+{code:04X}  {category}  x{count:<3}  {name}  {ascii(char)}")


def inspect_characters(day: date) -> int:
    """Compara os caracteres que o site devolve com os que o widget acaba por mostrar."""
    try:
        html = fetch_html(day)
        raw = parse_daily_text(html, day, normalize=False)
        shown = parse_daily_text(html, day)
    except DailyTextError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1

    def join(t):
        return f"{t.heading}\n{t.scripture}\n{t.commentary}"

    _print_rows("Site (sem qualquer limpeza):", join(raw))
    _print_rows("Mostrado no widget (depois da limpeza):", join(shown))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if args.inspect:
        return inspect_characters(date.today())

    service = build_service()

    if args.print_only:
        try:
            text = service.get(date.today(), force=args.refresh)
        except DailyTextError as exc:
            print(f"Erro: {exc}", file=sys.stderr)
            return 1
        print(f"{text.heading}\n\n{text.scripture}\n\n{text.commentary}")
        return 0

    try:
        from .ui import run  # import tardio: --print funciona sem Tkinter
    except ImportError:
        print(
            "Tkinter não está instalado. No Linux: sudo apt install python3-tk",
            file=sys.stderr,
        )
        return 1

    run(service, ReadTracker(), force_first_load=args.refresh)
    return 0


if __name__ == "__main__":
    sys.exit(main())

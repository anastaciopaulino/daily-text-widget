"""
Constantes e configurações do projeto.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# --- Fonte dos dados ---------------------------------------------------------
BASE_URL = "https://wol.jw.org/pt/wol/h/r5/lp-t"
REQUEST_TIMEOUT = 15  # segundos
USER_AGENT = "daily-text-widget/0.1 (widget pessoal de desktop)"

MONTHS_PT = (
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
)  # fmt: skip


def _env_flag(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    return default if value is None else value.strip().lower() in {"1", "true", "yes", "sim"}


# --- Opções (também configuráveis por variáveis de ambiente) -------------------
# Troca as aspas tipográficas “ ” ‘ ’ por " e ' (útil se a tua fonte as desenha mal).
ASCII_QUOTES = _env_flag("DAILY_TEXT_ASCII_QUOTES", default=True)
# Força uma família de fonte (ex.: DAILY_TEXT_FONT="DejaVu Sans").
FONT_OVERRIDE = os.environ.get("DAILY_TEXT_FONT")
# Janela "sem moldura" por override-redirect (Windows/macOS). No Linux usamos uma janela
# gerida pelo gestor de janelas (tipo "splash"), que respeita a ordem normal das janelas.
USE_OVERRIDE_REDIRECT = _env_flag(
    "DAILY_TEXT_OVERRIDE_REDIRECT", default=not sys.platform.startswith("linux")
)


# --- Cache -------------------------------------------------------------------
def cache_dir() -> Path:
    """Pasta de cache adequada ao sistema operativo."""
    if sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    elif sys.platform == "darwin":
        root = Path.home() / "Library" / "Caches"
    else:
        root = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return root / "daily-text-widget"


CACHE_FILE = cache_dir() / "daily_text.json"
# Muda quando a forma como o texto é limpo muda: caches antigos deixam de ser usados.
CACHE_FINGERPRINT = f"schema2;ascii_quotes={int(ASCII_QUOTES)}"
STATE_FILE = cache_dir() / "state.json"  # dia marcado como lido

# --- Interface ---------------------------------------------------------------
WINDOW_WIDTH = 400
WINDOW_MIN_HEIGHT = 140
WINDOW_MAX_HEIGHT_RATIO = 0.8  # fração da altura do ecrã; acima disto o texto tem scroll
WINDOW_MARGIN = 30  # distância ao canto superior direito do ecrã
WINDOW_ALPHA = 0.95

# Fontes por ordem de preferência: usa-se a primeira que existir no sistema.
FONT_PREFERENCES = (
    "Inter", "Noto Sans", "Segoe UI", "SF Pro Text", "Helvetica Neue",
    "Cantarell", "Ubuntu", "DejaVu Sans", "Liberation Sans", "Arial",
)  # fmt: skip

COLOR_BG = "#1b212d"
COLOR_DIVIDER = "#2d3649"
COLOR_HEADING = "#7fb0ff"
COLOR_SCRIPTURE = "#f1f4f9"
COLOR_BODY = "#c9d1e0"
COLOR_MUTED = "#7c879b"
COLOR_SUCCESS = "#3ecf8e"

QUEUE_POLL_MS = 200  # de quanto em quanto tempo a UI verifica o resultado do download
DAY_CHECK_MS = 60_000  # de quanto em quanto tempo verifica se o dia mudou
KEEP_ON_TOP_MS = 2_000  # enquanto "por ler", volta a pôr a janela por cima neste intervalo

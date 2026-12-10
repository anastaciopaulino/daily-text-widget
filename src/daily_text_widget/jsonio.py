"""
Leitura e escrita atómica de ficheiros JSON.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_json_atomic(path: Path, data: Any) -> None:
    """Escreve num ficheiro temporário e só depois substitui o destino.

    Evita deixar o ficheiro a meio se o programa fechar durante a escrita.
    Pode levantar OSError.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)

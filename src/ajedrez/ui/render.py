"""Render de texto del tablero (HU-01). Sin lógica de reglas."""

from __future__ import annotations

from ajedrez.domain.position import Position
from ajedrez.domain.types import Color, square


def render_board(position: Position, perspective: Color = Color.WHITE) -> str:
    ranks = range(7, -1, -1) if perspective is Color.WHITE else range(8)
    files = range(8) if perspective is Color.WHITE else range(7, -1, -1)
    header = "    " + " ".join("abcdefgh"[f] for f in files)
    lines = [header]
    for r in ranks:
        cells = []
        for f in files:
            p = position.piece_at(square(f, r))
            cells.append(p.symbol if p else ".")
        lines.append(f" {r + 1}  " + " ".join(cells) + f"  {r + 1}")
    lines.append(header)
    return "\n".join(lines)

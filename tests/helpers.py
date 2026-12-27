from ajedrez.domain.position import Position
from ajedrez.domain.types import Move


class ScriptedEngine:
    """Motor falso: juega las jugadas UCI indicadas, en orden."""

    def __init__(self, *ucis: str) -> None:
        self._moves = list(ucis)

    def __call__(self, position: Position, cancel: object) -> Move | None:
        return Move.from_uci(self._moves.pop(0)) if self._moves else None

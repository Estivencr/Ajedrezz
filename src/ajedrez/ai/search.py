"""IA: negamax con poda alfa-beta. Usa push/pop del dominio (ADR-0002)."""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass

from ajedrez.domain.position import Position
from ajedrez.domain.types import Color, Move, PieceType

_VALUES = {
    PieceType.PAWN: 100,
    PieceType.KNIGHT: 320,
    PieceType.BISHOP: 330,
    PieceType.ROOK: 500,
    PieceType.QUEEN: 900,
    PieceType.KING: 0,
}
MATE = 100_000
_INF = 10**9


class SearchCancelledError(Exception):
    """La búsqueda fue cancelada (p. ej. el jugador revirtió su jugada mientras la IA pensaba)."""


@dataclass(frozen=True)
class Level:
    depth: int
    tolerance: int  # centipeones: la IA puede elegir entre jugadas a esta distancia de la mejor


LEVELS: dict[int, Level] = {1: Level(1, 150), 2: Level(2, 30), 3: Level(3, 0)}

Cancel = Callable[[], bool]


def _never() -> bool:
    return False


def evaluate(position: Position) -> int:
    """Evaluación estática desde el punto de vista del bando que mueve."""
    score = 0
    for sq, p in enumerate(position.board):
        if p is None:
            continue
        f, r = sq % 8, sq // 8
        value = _VALUES[p.type]
        if p.type is PieceType.PAWN:
            value += 5 * (r - 1 if p.color is Color.WHITE else 6 - r)
        elif p.type in (PieceType.KNIGHT, PieceType.BISHOP):
            value += 5 * (min(f, 7 - f) + min(r, 7 - r))
        score += value if p.color is Color.WHITE else -value
    return score if position.turn is Color.WHITE else -score


def _order_key(position: Position, move: Move) -> int:
    target = position.board[move.to_sq]
    bonus = _VALUES[target.type] if target else 0
    return -(bonus + (800 if move.promotion else 0))


def _negamax(
    position: Position, depth: int, alpha: int, beta: int, ply: int, cancel: Cancel
) -> int:
    if cancel():
        raise SearchCancelledError
    moves = position.legal_moves()
    if not moves:
        return -(MATE - ply) if position.is_check() else 0
    if depth == 0:
        return evaluate(position)
    moves.sort(key=lambda m: _order_key(position, m))
    best = -_INF
    for move in moves:
        position.push(move)
        try:
            score = -_negamax(position, depth - 1, -beta, -alpha, ply + 1, cancel)
        finally:
            position.pop()
        best = max(best, score)
        alpha = max(alpha, score)
        if alpha >= beta:
            break
    return best


def choose_move(
    position: Position,
    level: int = 2,
    rng: random.Random | None = None,
    cancel: Cancel = _never,
) -> Move | None:
    """Elige jugada según el nivel. Devuelve None si se cancela. La posición queda intacta."""
    cfg = LEVELS[level]
    rng = rng or random.Random()
    moves = position.legal_moves()
    if not moves:
        raise ValueError("No hay jugadas legales")
    moves.sort(key=lambda m: _order_key(position, m))
    scored: list[tuple[int, Move]] = []
    best = -_INF
    try:
        for move in moves:
            position.push(move)
            try:
                alpha = best - cfg.tolerance - 1
                score = -_negamax(position, cfg.depth - 1, -_INF, -alpha, 1, cancel)
            finally:
                position.pop()
            scored.append((score, move))
            best = max(best, score)
    except SearchCancelledError:
        return None
    return rng.choice([m for s, m in scored if s >= best - cfg.tolerance])

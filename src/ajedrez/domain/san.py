"""Notación algebraica estándar (SAN) — HU-07."""

from __future__ import annotations

from ajedrez.domain.position import IllegalMoveError, Position
from ajedrez.domain.types import Move, PieceType, square_name


def san(position: Position, move: Move) -> str:
    """SAN de una jugada legal, calculada ANTES de jugarla en `position`."""
    piece = position.board[move.from_sq]
    assert piece is not None, "No hay pieza en la casilla de origen"
    is_capture = position.board[move.to_sq] is not None or (
        piece.type is PieceType.PAWN
        and move.to_sq == position.ep
        and move.from_sq % 8 != move.to_sq % 8
    )
    if piece.type is PieceType.KING and abs(move.to_sq - move.from_sq) == 2:
        text = "O-O" if move.to_sq > move.from_sq else "O-O-O"
    elif piece.type is PieceType.PAWN:
        text = ("abcdefgh"[move.from_sq % 8] + "x" if is_capture else "") + square_name(move.to_sq)
        if move.promotion:
            text += "=" + move.promotion.value.upper()
    else:
        rivals = [
            m.from_sq
            for m in position.legal_moves()
            if m.to_sq == move.to_sq
            and m.from_sq != move.from_sq
            and position.board[m.from_sq] == piece
        ]
        origin = square_name(move.from_sq)
        if not rivals:
            hint = ""
        elif all(r % 8 != move.from_sq % 8 for r in rivals):
            hint = origin[0]
        elif all(r // 8 != move.from_sq // 8 for r in rivals):
            hint = origin[1]
        else:
            hint = origin
        text = (
            piece.type.value.upper() + hint + ("x" if is_capture else "") + square_name(move.to_sq)
        )
    position.push(move)
    try:
        if position.is_check():
            text += "#" if not position.legal_moves() else "+"
    finally:
        position.pop()
    return text


def history_san(position: Position) -> list[str]:
    """SAN de todas las jugadas de la partida. La posición queda exactamente igual."""
    moves = position.move_stack
    for _ in moves:
        position.pop()
    result: list[str] = []
    try:
        for m in moves:
            result.append(san(position, m))
            position.push(m)
    finally:
        # push es idempotente respecto al estado final: si algo falló, reponemos lo que falte
        for m in moves[len(position.move_stack) :]:
            position.push(m)
    return result


def _normalize(text: str) -> str:
    return text.strip().replace("0", "O").rstrip("+#!?").replace("=", "").replace("x", "")


def parse_san(position: Position, text: str) -> Move:
    """Interpreta una jugada en SAN (`Nf3`, `exd5`, `O-O`, `e8=Q`).

    `x`, `=`, `+` y `#` son opcionales.

    Lanza IllegalMoveError si la jugada es ilegal o ambigua (falta desambiguar).
    """
    wanted = _normalize(text)
    for move in position.legal_moves():
        if _normalize(san(position, move)) == wanted:
            return move
    raise IllegalMoveError(f"Jugada ilegal o ambigua: {text!r}")

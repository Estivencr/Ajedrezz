"""Tipos básicos del dominio: colores, piezas, casillas y movimientos."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Color(Enum):
    WHITE = "w"
    BLACK = "b"

    @property
    def opposite(self) -> Color:
        return Color.BLACK if self is Color.WHITE else Color.WHITE


class PieceType(Enum):
    PAWN = "p"
    KNIGHT = "n"
    BISHOP = "b"
    ROOK = "r"
    QUEEN = "q"
    KING = "k"


PROMOTION_TYPES = (PieceType.QUEEN, PieceType.ROOK, PieceType.BISHOP, PieceType.KNIGHT)


@dataclass(frozen=True)
class Piece:
    color: Color
    type: PieceType

    @property
    def symbol(self) -> str:
        s = self.type.value
        return s.upper() if self.color is Color.WHITE else s

    @staticmethod
    def from_symbol(symbol: str) -> Piece:
        try:
            ptype = PieceType(symbol.lower())
        except ValueError:
            raise ValueError(f"Símbolo de pieza inválido: {symbol!r}") from None
        return Piece(Color.WHITE if symbol.isupper() else Color.BLACK, ptype)


# Casillas: entero 0..63, a1 = 0, b1 = 1, ..., h1 = 7, a2 = 8, ..., h8 = 63.
def square(file: int, rank: int) -> int:
    return rank * 8 + file


def square_name(sq: int) -> str:
    return "abcdefgh"[sq % 8] + str(sq // 8 + 1)


def parse_square(name: str) -> int:
    if len(name) != 2 or name[0] not in "abcdefgh" or name[1] not in "12345678":
        raise ValueError(f"Casilla inválida: {name!r}")
    return square("abcdefgh".index(name[0]), int(name[1]) - 1)


@dataclass(frozen=True)
class Move:
    from_sq: int
    to_sq: int
    promotion: PieceType | None = None

    @property
    def uci(self) -> str:
        promo = self.promotion.value if self.promotion else ""
        return square_name(self.from_sq) + square_name(self.to_sq) + promo

    @staticmethod
    def from_uci(text: str) -> Move:
        if len(text) not in (4, 5):
            raise ValueError(f"Jugada inválida: {text!r}")
        promotion = None
        if len(text) == 5:
            try:
                promotion = PieceType(text[4])
            except ValueError:
                raise ValueError(f"Promoción inválida: {text!r}") from None
            if promotion not in PROMOTION_TYPES:
                raise ValueError(f"Promoción inválida: {text!r}")
        return Move(parse_square(text[:2]), parse_square(text[2:4]), promotion)

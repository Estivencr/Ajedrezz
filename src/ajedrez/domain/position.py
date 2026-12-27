"""Posición de ajedrez: reglas FIDE, jugadas legales, push/pop y fin de partida.

`push`/`pop` son inversos exactos (ver ADR-0002). Todo estado nuevo debe entrar en `_Undo`.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from ajedrez.domain.types import (
    PROMOTION_TYPES,
    Color,
    Move,
    Piece,
    PieceType,
    parse_square,
    square,
    square_name,
)

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

WK, WQ, BK, BQ = 1, 2, 4, 8
# Derechos de enroque que se pierden al mover desde / capturar en una casilla.
_CASTLE_CLEAR = {0: WQ, 4: WK | WQ, 7: WK, 56: BQ, 60: BK | BQ, 63: BK}

_BISHOP_DIRS = ((1, 1), (1, -1), (-1, 1), (-1, -1))
_ROOK_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))
_KNIGHT_DELTAS = ((1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2))
_KING_DELTAS = _BISHOP_DIRS + _ROOK_DIRS


def _targets(deltas: tuple[tuple[int, int], ...]) -> list[list[int]]:
    table: list[list[int]] = []
    for sq in range(64):
        f, r = sq % 8, sq // 8
        table.append(
            [square(f + df, r + dr) for df, dr in deltas if 0 <= f + df < 8 and 0 <= r + dr < 8]
        )
    return table


_KNIGHT_TARGETS = _targets(_KNIGHT_DELTAS)
_KING_TARGETS = _targets(_KING_DELTAS)


class IllegalMoveError(ValueError):
    """La jugada no es legal en la posición actual."""


class Result(Enum):
    WHITE_WINS = "1-0"
    BLACK_WINS = "0-1"
    DRAW = "1/2-1/2"


class Reason(Enum):
    CHECKMATE = "jaque mate"
    STALEMATE = "ahogado"
    INSUFFICIENT_MATERIAL = "material insuficiente"
    THREEFOLD_REPETITION = "repetición triple"
    FIFTY_MOVE_RULE = "regla de los 50 movimientos"


@dataclass(frozen=True)
class Outcome:
    result: Result
    reason: Reason


@dataclass(frozen=True)
class _Undo:
    move: Move
    moved: Piece
    captured: Piece | None
    captured_sq: int
    castling: int
    ep: int | None
    halfmove: int
    fullmove: int


class Position:
    def __init__(self, fen: str = START_FEN) -> None:
        self.board: list[Piece | None] = [None] * 64
        self.turn = Color.WHITE
        self.castling = 0
        self.ep: int | None = None
        self.halfmove = 0
        self.fullmove = 1
        self._king_sq: dict[Color, int] = {}
        self._undo: list[_Undo] = []
        self._load_fen(fen)
        self._keys: list[tuple[object, ...]] = [self._key()]

    # ------------------------------------------------------------------ FEN
    def _load_fen(self, fen: str) -> None:
        parts = fen.split()
        if len(parts) != 6:
            raise ValueError(f"FEN inválido: {fen!r}")
        rows = parts[0].split("/")
        if len(rows) != 8:
            raise ValueError(f"FEN inválido (filas): {fen!r}")
        for i, row in enumerate(rows):
            rank, file = 7 - i, 0
            for ch in row:
                if ch.isdigit():
                    file += int(ch)
                    continue
                if file > 7:
                    raise ValueError(f"FEN inválido (fila larga): {fen!r}")
                self.board[square(file, rank)] = Piece.from_symbol(ch)
                file += 1
            if file != 8:
                raise ValueError(f"FEN inválido (fila incompleta): {fen!r}")
        for color in Color:
            kings = [s for s, p in enumerate(self.board) if p == Piece(color, PieceType.KING)]
            if len(kings) != 1:
                raise ValueError(f"FEN inválido: se requiere un rey por bando: {fen!r}")
            self._king_sq[color] = kings[0]
        if parts[1] not in ("w", "b"):
            raise ValueError(f"FEN inválido (turno): {fen!r}")
        self.turn = Color(parts[1])
        flags = {"K": WK, "Q": WQ, "k": BK, "q": BQ}
        self.castling = 0
        if parts[2] != "-":
            for ch in parts[2]:
                if ch not in flags:
                    raise ValueError(f"FEN inválido (enroque): {fen!r}")
                self.castling |= flags[ch]
        self.ep = None if parts[3] == "-" else parse_square(parts[3])
        self.halfmove = int(parts[4])
        self.fullmove = int(parts[5])

    def fen(self) -> str:
        rows = []
        for rank in range(7, -1, -1):
            row, empty = "", 0
            for file in range(8):
                p = self.board[square(file, rank)]
                if p is None:
                    empty += 1
                else:
                    row += (str(empty) if empty else "") + p.symbol
                    empty = 0
            rows.append(row + (str(empty) if empty else ""))
        castling = "".join(
            c for c, f in (("K", WK), ("Q", WQ), ("k", BK), ("q", BQ)) if self.castling & f
        )
        ep = square_name(self.ep) if self.ep is not None else "-"
        board = "/".join(rows)
        return f"{board} {self.turn.value} {castling or '-'} {ep} {self.halfmove} {self.fullmove}"

    # ---------------------------------------------------------------- consulta
    def piece_at(self, sq: int) -> Piece | None:
        return self.board[sq]

    @property
    def move_stack(self) -> list[Move]:
        return [u.move for u in self._undo]

    def is_check(self) -> bool:
        return self.is_attacked(self._king_sq[self.turn], self.turn.opposite)

    def is_attacked(self, target: int, by: Color) -> bool:
        b = self.board
        f, r = target % 8, target // 8
        pr = r - 1 if by is Color.WHITE else r + 1
        if 0 <= pr < 8:
            for pf in (f - 1, f + 1):
                if 0 <= pf < 8 and b[pr * 8 + pf] == Piece(by, PieceType.PAWN):
                    return True
        knight, king = Piece(by, PieceType.KNIGHT), Piece(by, PieceType.KING)
        if any(b[s] == knight for s in _KNIGHT_TARGETS[target]):
            return True
        if any(b[s] == king for s in _KING_TARGETS[target]):
            return True
        for dirs, slider in ((_BISHOP_DIRS, PieceType.BISHOP), (_ROOK_DIRS, PieceType.ROOK)):
            for df, dr in dirs:
                nf, nr = f + df, r + dr
                while 0 <= nf < 8 and 0 <= nr < 8:
                    p = b[nr * 8 + nf]
                    if p is not None:
                        if p.color is by and p.type in (slider, PieceType.QUEEN):
                            return True
                        break
                    nf += df
                    nr += dr
        return False

    # -------------------------------------------------------------- generación
    def _pseudo_moves(self) -> list[Move]:
        moves: list[Move] = []
        us = self.turn
        b = self.board
        for sq in range(64):
            p = b[sq]
            if p is None or p.color is not us:
                continue
            if p.type is PieceType.PAWN:
                self._pawn_moves(sq, moves)
            elif p.type is PieceType.KNIGHT:
                self._step_moves(sq, _KNIGHT_TARGETS[sq], moves)
            elif p.type is PieceType.KING:
                self._step_moves(sq, _KING_TARGETS[sq], moves)
                self._castle_moves(sq, moves)
            else:
                dirs: tuple[tuple[int, int], ...] = ()
                if p.type in (PieceType.BISHOP, PieceType.QUEEN):
                    dirs += _BISHOP_DIRS
                if p.type in (PieceType.ROOK, PieceType.QUEEN):
                    dirs += _ROOK_DIRS
                self._slide_moves(sq, dirs, moves)
        return moves

    def _step_moves(self, sq: int, targets: list[int], moves: list[Move]) -> None:
        for t in targets:
            p = self.board[t]
            if p is None or p.color is not self.turn:
                moves.append(Move(sq, t))

    def _slide_moves(self, sq: int, dirs: tuple[tuple[int, int], ...], moves: list[Move]) -> None:
        for df, dr in dirs:
            nf, nr = sq % 8 + df, sq // 8 + dr
            while 0 <= nf < 8 and 0 <= nr < 8:
                t = square(nf, nr)
                p = self.board[t]
                if p is None:
                    moves.append(Move(sq, t))
                else:
                    if p.color is not self.turn:
                        moves.append(Move(sq, t))
                    break
                nf += df
                nr += dr

    def _pawn_moves(self, sq: int, moves: list[Move]) -> None:
        white = self.turn is Color.WHITE
        step = 8 if white else -8
        start_rank, last_rank = (1, 7) if white else (6, 0)
        f, r = sq % 8, sq // 8

        def add(to: int) -> None:
            if to // 8 == last_rank:
                moves.extend(Move(sq, to, pt) for pt in PROMOTION_TYPES)
            else:
                moves.append(Move(sq, to))

        one = sq + step
        if self.board[one] is None:
            add(one)
            two = one + step
            if r == start_rank and self.board[two] is None:
                moves.append(Move(sq, two))
        for df in (-1, 1):
            if not 0 <= f + df < 8:
                continue
            t = one + df
            p = self.board[t]
            if (p is not None and p.color is not self.turn) or (p is None and t == self.ep):
                add(t)

    def _castle_moves(self, sq: int, moves: list[Move]) -> None:
        us, them = self.turn, self.turn.opposite
        base = 0 if us is Color.WHITE else 56
        if sq != base + 4:
            return
        kside, qside = (WK, WQ) if us is Color.WHITE else (BK, BQ)
        rook = Piece(us, PieceType.ROOK)
        b = self.board
        if (
            self.castling & kside
            and b[base + 7] == rook
            and b[base + 5] is None
            and b[base + 6] is None
            and not any(self.is_attacked(base + i, them) for i in (4, 5, 6))
        ):
            moves.append(Move(sq, base + 6))
        if (
            self.castling & qside
            and b[base] == rook
            and b[base + 1] is None
            and b[base + 2] is None
            and b[base + 3] is None
            and not any(self.is_attacked(base + i, them) for i in (4, 3, 2))
        ):
            moves.append(Move(sq, base + 2))

    def legal_moves(self) -> list[Move]:
        us = self.turn
        legal = []
        for m in self._pseudo_moves():
            undo = self._make(m)
            if not self.is_attacked(self._king_sq[us], us.opposite):
                legal.append(m)
            self._unmake(undo)
        return legal

    def legal_moves_from(self, sq: int) -> list[Move]:
        return [m for m in self.legal_moves() if m.from_sq == sq]

    # ------------------------------------------------------------ hacer/deshacer
    def _make(self, move: Move) -> _Undo:
        b = self.board
        piece = b[move.from_sq]
        assert piece is not None, "No hay pieza en la casilla de origen"
        us = piece.color
        captured, cap_sq = b[move.to_sq], move.to_sq
        is_ep = (
            piece.type is PieceType.PAWN
            and captured is None
            and move.to_sq == self.ep
            and move.from_sq % 8 != move.to_sq % 8
        )
        if is_ep:
            cap_sq = move.to_sq + (-8 if us is Color.WHITE else 8)
            captured = b[cap_sq]
            b[cap_sq] = None
        undo = _Undo(
            move, piece, captured, cap_sq, self.castling, self.ep, self.halfmove, self.fullmove
        )

        b[move.from_sq] = None
        b[move.to_sq] = Piece(us, move.promotion) if move.promotion else piece
        if piece.type is PieceType.KING:
            self._king_sq[us] = move.to_sq
            if abs(move.to_sq - move.from_sq) == 2:
                if move.to_sq > move.from_sq:
                    rook_from, rook_to = move.from_sq + 3, move.from_sq + 1
                else:
                    rook_from, rook_to = move.from_sq - 4, move.from_sq - 1
                b[rook_to], b[rook_from] = b[rook_from], None
        self.castling &= ~(_CASTLE_CLEAR.get(move.from_sq, 0) | _CASTLE_CLEAR.get(move.to_sq, 0))
        double = piece.type is PieceType.PAWN and abs(move.to_sq - move.from_sq) == 16
        self.ep = (move.from_sq + move.to_sq) // 2 if double else None
        self.halfmove = 0 if piece.type is PieceType.PAWN or captured else self.halfmove + 1
        if us is Color.BLACK:
            self.fullmove += 1
        self.turn = us.opposite
        return undo

    def _unmake(self, undo: _Undo) -> None:
        b = self.board
        move, piece = undo.move, undo.moved
        us = piece.color
        self.turn = us
        b[move.from_sq] = piece
        b[move.to_sq] = None
        if undo.captured is not None:
            b[undo.captured_sq] = undo.captured
        if piece.type is PieceType.KING:
            self._king_sq[us] = move.from_sq
            if abs(move.to_sq - move.from_sq) == 2:
                if move.to_sq > move.from_sq:
                    rook_from, rook_to = move.from_sq + 3, move.from_sq + 1
                else:
                    rook_from, rook_to = move.from_sq - 4, move.from_sq - 1
                b[rook_from], b[rook_to] = b[rook_to], None
        self.castling, self.ep = undo.castling, undo.ep
        self.halfmove, self.fullmove = undo.halfmove, undo.fullmove

    def push(self, move: Move) -> None:
        """Aplica la jugada SIN validar legalidad (uso interno / IA). Ver `play`."""
        self._undo.append(self._make(move))
        self._keys.append(self._key())

    def pop(self) -> Move:
        """Deshace la última jugada y la devuelve. IndexError si no hay historial."""
        if not self._undo:
            raise IndexError("No hay jugadas para revertir")
        undo = self._undo.pop()
        self._keys.pop()
        self._unmake(undo)
        return undo.move

    def play(self, move: Move) -> None:
        """Aplica una jugada validando que sea legal."""
        if move not in self.legal_moves():
            raise IllegalMoveError(f"Jugada ilegal: {move.uci}")
        self.push(move)

    def play_uci(self, text: str) -> Move:
        move = Move.from_uci(text)
        self.play(move)
        return move

    # ------------------------------------------------------------- fin de partida
    def _key(self) -> tuple[object, ...]:
        """Clave de repetición. La casilla al paso cuenta solo si hay peón que pueda capturar."""
        ep = None
        if self.ep is not None:
            rank = self.ep // 8 - (1 if self.turn is Color.WHITE else -1)
            pawn = Piece(self.turn, PieceType.PAWN)
            f = self.ep % 8
            if any(0 <= f + df < 8 and self.board[square(f + df, rank)] == pawn for df in (-1, 1)):
                ep = self.ep
        return (tuple(self.board), self.turn, self.castling, ep)

    def _insufficient_material(self) -> bool:
        pieces = [
            (s, p)
            for s, p in enumerate(self.board)
            if p is not None and p.type is not PieceType.KING
        ]
        if not pieces:
            return True
        if len(pieces) == 1:
            return pieces[0][1].type in (PieceType.BISHOP, PieceType.KNIGHT)
        if all(p.type is PieceType.BISHOP for _, p in pieces):
            return len({(s % 8 + s // 8) % 2 for s, _ in pieces}) == 1
        return False

    def outcome(self) -> Outcome | None:
        if not self.legal_moves():
            if self.is_check():
                winner = Result.BLACK_WINS if self.turn is Color.WHITE else Result.WHITE_WINS
                return Outcome(winner, Reason.CHECKMATE)
            return Outcome(Result.DRAW, Reason.STALEMATE)
        if self._insufficient_material():
            return Outcome(Result.DRAW, Reason.INSUFFICIENT_MATERIAL)
        if self._keys.count(self._keys[-1]) >= 3:
            return Outcome(Result.DRAW, Reason.THREEFOLD_REPETITION)
        if self.halfmove >= 100:
            return Outcome(Result.DRAW, Reason.FIFTY_MOVE_RULE)
        return None

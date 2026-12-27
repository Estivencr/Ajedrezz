import pytest

from ajedrez.domain.position import START_FEN, Position
from ajedrez.domain.types import Color, Piece, PieceType, parse_square
from ajedrez.ui.render import render_board


def test_hu01_ca1_posicion_inicial(pos: Position) -> None:
    pieces = [p for p in pos.board if p is not None]
    assert len(pieces) == 32
    assert pos.piece_at(parse_square("e1")) == Piece(Color.WHITE, PieceType.KING)
    assert pos.piece_at(parse_square("d8")) == Piece(Color.BLACK, PieceType.QUEEN)
    assert pos.piece_at(parse_square("a2")) == Piece(Color.WHITE, PieceType.PAWN)
    assert pos.piece_at(parse_square("h7")) == Piece(Color.BLACK, PieceType.PAWN)
    assert pos.piece_at(parse_square("e4")) is None


def test_hu01_ca2_empiezan_blancas(pos: Position) -> None:
    assert pos.turn is Color.WHITE
    assert pos.fen() == START_FEN


def test_hu01_ca3_render_blancas_abajo(pos: Position) -> None:
    lines = render_board(pos).splitlines()
    assert lines[0].strip() == "a b c d e f g h"
    assert lines[1].split()[1:9] == list("rnbqkbnr")
    assert lines[8].split()[1:9] == list("RNBQKBNR")


def test_hu01_ca4_render_desde_negras(pos: Position) -> None:
    lines = render_board(pos, Color.BLACK).splitlines()
    assert lines[0].strip() == "h g f e d c b a"
    assert lines[1].split()[1:9] == list("RNBKQBNR")


@pytest.mark.parametrize(
    "fen",
    [
        "",
        "8/8/8/8/8/8/8/8 w - - 0 1",
        "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP w KQkq - 0 1",
        "9/8/8/8/8/8/8/8 w - - 0 1",
        "4k3/8/8/8/8/8/8/4K3 x - - 0 1",
        "4k3/8/8/8/8/8/8/4K3 w X - 0 1",
        "4k3/8/8/8/8/8/8/4K2 w - - 0 1",
        "4k3/8/8/8/8/8/8/4K3Z w - - 0 1",
        "4k3/8/8/8/8/8/8 w - - 0 1",
        "4k3/8/8/8/8/8/8/4K4 w - - 0 1",
        "4k3/8/8/8/8/8/8/4K3p/ w - - 0 1",
    ],
)
def test_hu01_ca5_fen_invalido(fen: str) -> None:
    with pytest.raises(ValueError):
        Position(fen)

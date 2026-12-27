import pytest

from ajedrez.domain.position import IllegalMoveError, Position
from ajedrez.domain.types import Color, Piece, PieceType, parse_square
from tests.conftest import ucis

CASTLE_FEN = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"


def test_hu03_ca1_enroque_corto_y_largo() -> None:
    p = Position(CASTLE_FEN)
    assert {"e1g1", "e1c1"} <= ucis(p)
    p.play_uci("e1g1")
    assert p.fen().startswith("r3k2r/8/8/8/8/8/8/R4RK1 b")
    p.play_uci("e8c8")
    assert p.fen().startswith("2kr3r/8/8/8/8/8/8/R4RK1 w")


def test_hu03_ca2_enroque_prohibido_por_ataque() -> None:
    assert "e1g1" not in ucis(Position("5r1k/8/8/8/8/8/8/R3K2R w KQ - 0 1"))
    assert "e1c1" in ucis(Position("5r1k/8/8/8/8/8/8/R3K2R w KQ - 0 1"))
    jaque = ucis(Position("4r2k/8/8/8/8/8/8/R3K2R w KQ - 0 1"))
    assert not {"e1g1", "e1c1"} & jaque
    # la torre atacada en b1 no impide el enroque largo
    assert "e1c1" in ucis(Position("1r5k/8/8/8/8/8/8/R3K2R w KQ - 0 1"))


def test_hu03_ca3_enroque_prohibido_por_piezas_en_medio() -> None:
    p = Position("r3k2r/8/8/8/8/8/8/RN2K2R w KQkq - 0 1")
    assert "e1c1" not in ucis(p) and "e1g1" in ucis(p)


def test_hu03_ca4_pierde_derecho_al_mover_rey_o_torre() -> None:
    p = Position(CASTLE_FEN)
    for ida, vuelta in (("h1g1", "g1h1"), ("e1e2", "e2e1")):
        p.play_uci(ida)
        p.play_uci("a8b8")
        p.play_uci(vuelta)
        p.play_uci("b8a8")
    assert "e1g1" not in ucis(p)


def test_hu03_ca5_pierde_derecho_si_capturan_la_torre() -> None:
    p = Position("r3k2r/8/8/8/8/8/6b1/R3K2R b KQkq - 0 1")
    p.play_uci("g2h1")
    assert p.fen().split()[2] == "Qkq"


def test_hu03_ca6_captura_al_paso() -> None:
    p = Position()
    for m in ("e2e4", "a7a6", "e4e5", "d7d5"):
        p.play_uci(m)
    assert "e5d6" in ucis(p)
    p.play_uci("e5d6")
    assert p.piece_at(parse_square("d5")) is None
    assert p.piece_at(parse_square("d6")) == Piece(Color.WHITE, PieceType.PAWN)


def test_hu03_ca7_al_paso_solo_inmediatamente() -> None:
    p = Position()
    for m in ("e2e4", "a7a6", "e4e5", "d7d5", "h2h3", "h7h6"):
        p.play_uci(m)
    assert "e5d6" not in ucis(p)
    with pytest.raises(IllegalMoveError):
        p.play_uci("e5d6")


def test_hu03_ca8_al_paso_que_expone_al_rey_es_ilegal() -> None:
    p = Position("8/8/8/KPp4r/8/8/8/7k w - c6 0 1")
    assert "b5c6" not in ucis(p) and "b5b6" in ucis(p)


def test_hu03_ca9_promocion_cuatro_opciones() -> None:
    p = Position("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
    assert ucis(p) >= {"a7a8q", "a7a8r", "a7a8b", "a7a8n"}
    with pytest.raises(IllegalMoveError):
        p.play_uci("a7a8")
    p.play_uci("a7a8n")
    assert p.piece_at(parse_square("a8")) == Piece(Color.WHITE, PieceType.KNIGHT)


def test_hu03_ca10_promocion_con_captura_y_negras() -> None:
    p = Position("1n2k3/P7/8/8/8/8/8/4K3 w - - 0 1")
    assert len(p.legal_moves_from(parse_square("a7"))) == 8
    q = Position("4k3/8/8/8/8/8/p7/4K3 b - - 0 1")
    q.play_uci("a2a1q")
    assert q.piece_at(0) == Piece(Color.BLACK, PieceType.QUEEN)

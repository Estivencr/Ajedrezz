import pytest

from ajedrez.domain.position import IllegalMoveError, Position
from ajedrez.domain.types import parse_square
from tests.conftest import ucis


def test_hu02_ca1_veinte_jugadas_iniciales(pos: Position) -> None:
    assert len(pos.legal_moves()) == 20


def test_hu02_ca2_jugada_ilegal_rechazada_sin_cambiar_estado(pos: Position) -> None:
    before = pos.fen()
    with pytest.raises(IllegalMoveError):
        pos.play_uci("e2e5")
    assert pos.fen() == before


def test_hu02_ca3_no_mueve_piezas_rivales(pos: Position) -> None:
    with pytest.raises(IllegalMoveError):
        pos.play_uci("e7e5")


@pytest.mark.parametrize("bad", ["a1a2", "c1e3", "d1d3", "a1a3", "e2e1"])
def test_hu02_ca4_no_captura_propias_ni_salta(pos: Position, bad: str) -> None:
    with pytest.raises(IllegalMoveError):
        pos.play_uci(bad)


def test_hu02_ca5_pieza_clavada_no_se_mueve() -> None:
    p = Position("4r1k1/8/8/8/8/8/4N3/4K3 w - - 0 1")
    assert p.legal_moves_from(parse_square("e2")) == []


def test_hu02_ca6_debe_salir_del_jaque() -> None:
    p = Position("4r1k1/8/8/8/8/8/R7/4K3 w - - 0 1")
    assert p.is_check()
    assert ucis(p) == {"e1d1", "e1d2", "e1f1", "e1f2", "a2e2"}


def test_hu02_ca7_rey_no_entra_en_ataque() -> None:
    p = Position("4k3/8/8/8/8/8/3r4/4K3 w - - 0 1")
    assert ucis(p) == {"e1f1", "e1d2"}


def test_hu02_ca8_movimientos_de_cada_pieza() -> None:
    knight = Position("4k3/8/8/8/8/8/1N6/4K3 w - - 0 1")
    assert {m.uci for m in knight.legal_moves_from(parse_square("b2"))} == {
        "b2a4",
        "b2c4",
        "b2d3",
        "b2d1",
    }
    bishop = Position("4k3/8/8/8/8/8/8/B3K3 w - - 0 1")
    assert len(bishop.legal_moves_from(0)) == 7
    queen = Position("7k/8/8/3Q4/8/8/8/K7 w - - 0 1")
    assert len(queen.legal_moves_from(parse_square("d5"))) == 27
    rook = Position("4k3/8/8/8/8/8/8/R3K3 w - - 0 1")
    assert len(rook.legal_moves_from(0)) == 10  # a2-a8 (7) + b1-d1 (3)


def test_hu02_ca9_peon_avance_y_captura() -> None:
    p = Position("4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1")
    assert {m.uci for m in p.legal_moves_from(parse_square("e4"))} == {"e4e5", "e4d5"}


def test_hu02_ca10_peon_bloqueado_y_doble_paso() -> None:
    blocked = Position("4k3/8/8/8/4p3/4P3/8/4K3 w - - 0 1")
    assert blocked.legal_moves_from(parse_square("e3")) == []
    jump = Position("4k3/8/8/8/8/4n3/4P3/4K3 w - - 0 1")
    assert jump.legal_moves_from(parse_square("e2")) == []
    free = Position("4k3/8/8/8/8/8/4P3/4K3 w - - 0 1")
    assert {m.uci for m in free.legal_moves_from(parse_square("e2"))} == {"e2e3", "e2e4"}


def test_hu02_ca11_jugada_uci_malformada() -> None:
    p = Position()
    for bad in ("e2", "z2e4", "e2e9", "e7e8x", "e7e8k"):
        with pytest.raises(ValueError):
            p.play_uci(bad)

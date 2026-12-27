import random

import pytest

from ajedrez.ai.search import LEVELS, choose_move, evaluate
from ajedrez.domain.position import START_FEN, Position


@pytest.mark.parametrize("level", [1, 2, 3])
def test_hu08_ca3_ia_devuelve_jugada_legal_y_no_altera_la_posicion(level: int) -> None:
    p = Position()
    move = choose_move(p, level, random.Random(0))
    assert move in p.legal_moves()
    assert p.fen() == START_FEN and p.move_stack == []


@pytest.mark.parametrize("level", [1, 2, 3])
def test_hu09_ca3_todos_los_niveles_dan_mate_en_uno(level: int) -> None:
    p = Position("6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1")
    assert choose_move(p, level, random.Random(1)) is not None
    assert choose_move(p, level, random.Random(1)).uci == "a1a8"  # type: ignore[union-attr]


def test_hu09_ca2_niveles_mas_profundos_ven_mas() -> None:
    assert [LEVELS[n].depth for n in (1, 2, 3)] == [1, 2, 3]
    # Torre por peón defendido: el nivel 2 ve la recaptura y no la juega.
    p = Position("4k3/8/3p4/2p5/8/8/8/2R1K3 w - - 0 1")
    assert choose_move(p, 2, random.Random(0)).uci != "c1c5"  # type: ignore[union-attr]


def test_hu09_ca4_ia_captura_pieza_gratis() -> None:
    p = Position("4k3/8/8/3q4/8/8/8/3RK3 w - - 0 1")
    assert choose_move(p, 2, random.Random(0)).uci == "d1d5"  # type: ignore[union-attr]


def test_hu08_ca4_ia_es_determinista_con_semilla() -> None:
    a = choose_move(Position(), 1, random.Random(42))
    b = choose_move(Position(), 1, random.Random(42))
    assert a == b


def test_ia_cancelable() -> None:
    p = Position()
    assert choose_move(p, 3, cancel=lambda: True) is None
    assert p.fen() == START_FEN and p.move_stack == []


def test_ia_sin_jugadas_legales() -> None:
    with pytest.raises(ValueError):
        choose_move(Position("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"))


def test_evaluacion_simetrica_en_posicion_inicial() -> None:
    assert evaluate(Position()) == 0
    assert evaluate(Position("4k3/8/8/8/8/8/8/R3K3 w - - 0 1")) > 0
    assert evaluate(Position("4k3/8/8/8/8/8/8/R3K3 b - - 0 1")) < 0

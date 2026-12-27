import pytest

from ajedrez.domain.position import Position, Reason, Result


def test_hu04_ca1_partida_en_curso(pos: Position) -> None:
    assert pos.outcome() is None
    assert not pos.is_check()


def test_hu04_ca2_jaque() -> None:
    p = Position()
    for m in ("e2e4", "f7f5", "d1h5"):
        p.play_uci(m)
    assert p.is_check()
    assert p.outcome() is None


def test_hu04_ca3_jaque_mate_del_loco() -> None:
    p = Position()
    for m in ("f2f3", "e7e5", "g2g4", "d8h4"):
        p.play_uci(m)
    out = p.outcome()
    assert out is not None
    assert (out.result, out.reason) == (Result.BLACK_WINS, Reason.CHECKMATE)


def test_hu04_ca3b_jaque_mate_blancas() -> None:
    p = Position("6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1")
    p.play_uci("a1a8")
    out = p.outcome()
    assert out is not None and out.result is Result.WHITE_WINS


def test_hu04_ca4_ahogado() -> None:
    out = Position("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1").outcome()
    assert out is not None
    assert (out.result, out.reason) == (Result.DRAW, Reason.STALEMATE)


@pytest.mark.parametrize(
    "fen",
    [
        "8/8/4k3/8/8/3K4/8/8 w - - 0 1",  # R vs R
        "8/8/4k3/8/8/3KB3/8/8 w - - 0 1",  # alfil
        "8/8/4k3/8/8/3KN3/8/8 w - - 0 1",  # caballo
        "8/8/4k3/8/8/3KB3/8/2b5 w - - 0 1",  # alfiles del mismo color
    ],
)
def test_hu04_ca5_material_insuficiente(fen: str) -> None:
    out = Position(fen).outcome()
    assert out is not None and out.reason is Reason.INSUFFICIENT_MATERIAL


@pytest.mark.parametrize(
    "fen",
    [
        "8/8/4k3/8/8/3KR3/8/8 w - - 0 1",
        "8/8/4k3/8/8/3KB3/8/3b4 w - - 0 1",  # alfiles de distinto color
        "8/8/4k3/8/8/3KB3/5n2/8 w - - 0 1",
        "8/8/4k3/8/8/3KP3/8/8 w - - 0 1",
    ],
)
def test_hu04_ca6_material_suficiente(fen: str) -> None:
    assert Position(fen).outcome() is None


def test_hu04_ca7_repeticion_triple() -> None:
    p = Position()
    ciclo = ("g1f3", "g8f6", "f3g1", "f6g8")
    for m in ciclo:
        p.play_uci(m)
    assert p.outcome() is None  # 2 apariciones
    for m in ciclo[:-1]:
        p.play_uci(m)
    assert p.outcome() is None
    p.play_uci(ciclo[-1])
    out = p.outcome()
    assert out is not None and out.reason is Reason.THREEFOLD_REPETITION


def test_hu04_ca8_regla_de_50_movimientos() -> None:
    assert Position("4k3/8/8/8/8/8/8/R3K3 w - - 99 80").outcome() is None
    out = Position("4k3/8/8/8/8/8/8/R3K3 w - - 100 80").outcome()
    assert out is not None and out.reason is Reason.FIFTY_MOVE_RULE


def test_hu04_ca9_mate_tiene_prioridad_sobre_50_movimientos() -> None:
    out = Position("R5k1/5ppp/8/8/8/8/8/4K3 b - - 100 80").outcome()
    assert out is not None and out.reason is Reason.CHECKMATE

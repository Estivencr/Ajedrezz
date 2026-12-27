"""Validación del generador de jugadas (perft) y de la inversión exacta push/pop (base de HU-05)."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from ajedrez.domain.position import START_FEN, Position

KIWIPETE = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
POS3 = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"
POS4 = "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1"
POS5 = "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8"


def perft(p: Position, depth: int) -> int:
    if depth == 0:
        return 1
    total = 0
    for m in p.legal_moves():
        p.push(m)
        total += perft(p, depth - 1)
        p.pop()
    return total


@pytest.mark.parametrize(
    ("fen", "depth", "nodes"),
    [
        (START_FEN, 1, 20),
        (START_FEN, 2, 400),
        (START_FEN, 3, 8902),
        (KIWIPETE, 1, 48),
        (KIWIPETE, 2, 2039),
        (POS3, 1, 14),
        (POS3, 2, 191),
        (POS3, 3, 2812),
        (POS4, 1, 6),
        (POS4, 2, 264),
        (POS4, 3, 9467),
        (POS5, 1, 44),
        (POS5, 2, 1486),
    ],
)
def test_perft(fen: str, depth: int, nodes: int) -> None:
    assert perft(Position(fen), depth) == nodes


def test_pop_sin_historial() -> None:
    with pytest.raises(IndexError):
        Position().pop()


@pytest.mark.parametrize("fen", [START_FEN, KIWIPETE, POS4, POS5])
@given(choices=st.lists(st.integers(min_value=0, max_value=10_000), max_size=40))
def test_push_pop_es_identidad(fen: str, choices: list[int]) -> None:
    p = Position(fen)
    snapshots = [p.fen()]
    for c in choices:
        moves = p.legal_moves()
        if not moves:
            break
        p.push(moves[c % len(moves)])
        snapshots.append(p.fen())
    while p.move_stack:
        snapshots.pop()
        p.pop()
        assert p.fen() == snapshots[-1]
    assert snapshots == [fen]

import pytest

from ajedrez.domain.position import Position


@pytest.fixture
def pos() -> Position:
    return Position()


def ucis(position: Position) -> set[str]:
    return {m.uci for m in position.legal_moves()}

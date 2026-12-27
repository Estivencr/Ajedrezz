import pytest

from ajedrez.app.game import Game
from ajedrez.domain.position import IllegalMoveError, Position
from ajedrez.domain.san import history_san, parse_san, san
from ajedrez.domain.types import Color, Move
from ajedrez.ui.cli import format_history
from tests.helpers import ScriptedEngine


def s(fen: str, uci: str) -> str:
    return san(Position(fen), Move.from_uci(uci))


def test_hu07_ca1_peones_piezas_capturas() -> None:
    assert s("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", "e2e4") == "e4"
    assert s("rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1", "g1f3") == "Nf3"
    assert s("4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1", "e4d5") == "exd5"


def test_hu07_ca1b_captura_con_pieza_y_enroques_promocion_al_paso() -> None:
    assert s("4k3/8/8/3p4/8/8/8/3QK3 w - - 0 1", "d1d5") == "Qxd5"
    castle = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
    assert s(castle, "e1g1") == "O-O"
    assert s(castle, "e1c1") == "O-O-O"
    assert s("1n2k3/P7/8/8/8/8/8/4K3 w - - 0 1", "a7b8q") == "axb8=Q+"
    assert s("4k3/P7/8/8/8/8/8/4K3 w - - 0 1", "a7a8n") == "a8=N"
    assert s("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1", "e5d6") == "exd6"


def test_hu07_ca2_desambiguacion() -> None:
    assert s("4k3/8/8/8/8/8/4K3/R6R w - - 0 1", "a1d1") == "Rad1"
    assert s("4k3/8/8/R7/8/8/8/R3K3 w - - 0 1", "a1a3") == "R1a3"
    tres = "4k3/8/8/8/8/Q1Q5/8/Q3K3 w - - 0 1"
    assert s(tres, "a1c1") == "Q1c1"
    assert s(tres, "a3c1") == "Qa3c1"
    assert s(tres, "c3c1") == "Qcc1"


def test_hu07_ca3_jaque_y_mate() -> None:
    assert s("4k3/8/8/8/8/8/8/R3K3 w - - 0 1", "a1a8") == "Ra8+"
    assert s("6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1", "a1a8") == "Ra8#"


def test_hu07_ca4_historial_numerado_sin_alterar_la_posicion() -> None:
    g = Game(Color.WHITE, ScriptedEngine("e7e5", "b8c6", "g8f6"))
    for u in ("e2e4", "d1h5", "f1c4"):
        g.play_human(u)
        g.play_ai()
    g.play_human("h5f7")
    antes, pila = g.position.fen(), g.position.move_stack
    sans = g.history_san()
    assert sans == ["e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6", "Qxf7#"]
    assert format_history(sans) == "1. e4 e5 2. Qh5 Nc6 3. Bc4 Nf6 4. Qxf7#"
    assert g.position.fen() == antes and g.position.move_stack == pila
    assert history_san(Position()) == []


def test_hu07_ca5_entrada_en_san() -> None:
    g = Game(Color.WHITE, ScriptedEngine("e7e5"))
    g.play_human("e4")
    g.play_ai()
    assert g.play_human("Nf3").uci == "g1f3"
    assert g.position.piece_at(21) is not None  # f3


def test_hu07_ca5b_san_tolerante_y_estricto() -> None:
    p = Position("r3k2r/8/8/3p4/4P3/8/8/R3K2R w KQkq - 0 1")
    assert parse_san(p, "O-O").uci == "e1g1"
    assert parse_san(p, "0-0-0").uci == "e1c1"
    assert parse_san(p, "exd5").uci == "e4d5"
    assert parse_san(p, "ed5").uci == "e4d5"  # sin 'x'
    assert parse_san(p, "Rb1").uci == "a1b1"
    q = Position("4k3/8/8/8/8/8/4K3/R6R w - - 0 1")
    for malo in ("Rd1", "Qd1", "e5", "zz"):  # ambigua / sin pieza / ilegal / basura
        with pytest.raises(IllegalMoveError):
            parse_san(q, malo)
    assert parse_san(q, "Rad1").uci == "a1d1"
    pr = Position("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
    assert parse_san(pr, "a8Q").uci == "a7a8q"
    assert parse_san(pr, "a8=N").uci == "a7a8n"


def test_hu07_ca5c_cli_acepta_san_con_mayusculas() -> None:
    from tests.test_cli import correr

    texto = correr(
        Game(Color.WHITE, ScriptedEngine("e7e5", "b8c6")), "e4", "Nf3", "historial", "salir"
    )
    assert "1. e4 e5 2. Nf3" in texto

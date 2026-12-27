import pytest

from ajedrez.app.game import Game, NothingToRedoError
from ajedrez.domain.types import Color
from tests.helpers import ScriptedEngine


def test_hu06_ca1_rehacer_repone_jugada_y_respuesta_sin_consultar_a_la_ia() -> None:
    engine = ScriptedEngine("e7e5")
    g = Game(Color.WHITE, engine)
    g.play_human("e2e4")
    g.play_ai()
    despues = g.position.fen()
    g.revert_player_move()
    assert g.redo_player_move() == 2
    assert g.position.fen() == despues
    assert engine._moves == []  # la IA no fue consultada de nuevo


def test_hu06_ca2_varias_veces_en_orden_inverso() -> None:
    g = Game(Color.WHITE, ScriptedEngine("e7e5", "b8c6"))
    estados = []
    for u in ("e2e4", "g1f3"):
        g.play_human(u)
        g.play_ai()
        estados.append(g.position.fen())
    g.revert_player_move()
    g.revert_player_move()
    g.redo_player_move()
    assert g.position.fen() == estados[0]
    g.redo_player_move()
    assert g.position.fen() == estados[1]


def test_hu06_ca3_jugada_nueva_invalida_rehacer() -> None:
    g = Game(Color.WHITE, ScriptedEngine())
    g.play_human("e2e4")
    g.revert_player_move()
    g.play_human("d2d4")
    with pytest.raises(NothingToRedoError):
        g.redo_player_move()


def test_hu06_ca4_nada_que_rehacer() -> None:
    g = Game(Color.WHITE, ScriptedEngine())
    inicial = g.position.fen()
    with pytest.raises(NothingToRedoError, match="No hay jugadas para rehacer"):
        g.redo_player_move()
    assert g.position.fen() == inicial

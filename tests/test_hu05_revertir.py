import pytest

from ajedrez.app.game import Game, GameStateError, NothingToRevertError
from ajedrez.domain.position import START_FEN, Reason
from ajedrez.domain.types import Color
from tests.helpers import ScriptedEngine


def jugar(game: Game, *ucis: str) -> None:
    """Alterna: jugada del humano, luego respuesta de la IA (si le toca)."""
    for u in ucis:
        game.play_human(u)
        if game.outcome() is None and not game.is_human_turn:
            game.play_ai()


def test_hu05_ca1_deshacer_sin_respuesta_de_la_ia() -> None:
    g = Game(Color.WHITE, ScriptedEngine())
    g.play_human("e2e4")
    assert g.revert_player_move() == 1
    assert g.position.fen() == START_FEN
    assert g.is_human_turn


def test_hu05_ca2_restaura_enroque_al_paso_y_promocion() -> None:
    fen = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
    g = Game(Color.WHITE, ScriptedEngine("a8b8"), fen)
    jugar(g, "e1g1")
    assert g.revert_player_move() == 2
    assert g.position.fen() == fen

    fen = "4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1"
    g = Game(Color.WHITE, ScriptedEngine("e8d8"), fen)
    jugar(g, "e5d6")
    assert g.revert_player_move() == 2
    assert g.position.fen() == fen

    fen = "1n2k3/P7/8/8/8/8/8/4K3 w - - 0 1"
    g = Game(Color.WHITE, ScriptedEngine("e8f7"), fen)
    jugar(g, "a7b8q")
    assert g.revert_player_move() == 2
    assert g.position.fen() == fen


def test_hu05_ca3_contra_la_ia_deshace_dos_medias_jugadas() -> None:
    g = Game(Color.WHITE, ScriptedEngine("e7e5"))
    jugar(g, "e2e4")
    assert g.revert_player_move() == 2
    assert g.position.fen() == START_FEN and g.is_human_turn


def test_hu05_ca3b_nunca_se_revierte_solo_la_jugada_de_la_ia() -> None:
    g = Game(Color.BLACK, ScriptedEngine("e2e4", "g1f3"))
    g.play_ai()  # la IA (blancas) abre
    after_ai = g.position.fen()
    with pytest.raises(NothingToRevertError):
        g.revert_player_move()
    assert g.position.fen() == after_ai  # sin cambios

    jugar(g, "e7e5")
    assert g.revert_player_move() == 2
    assert g.position.fen() == after_ai and g.is_human_turn


def test_hu05_ca3c_revertir_cancela_la_busqueda_de_la_ia() -> None:
    g = Game(Color.WHITE, lambda pos, cancel: None)
    g.play_human("e2e4")
    g.cancel_ai()
    assert g.play_ai() is None
    g.revert_player_move()
    assert g.position.fen() == START_FEN


def test_hu05_ca4_sin_historial_no_cambia_nada() -> None:
    g = Game(Color.WHITE, ScriptedEngine())
    with pytest.raises(NothingToRevertError, match="No hay jugadas para revertir"):
        g.revert_player_move()
    assert g.position.fen() == START_FEN


def test_hu05_ca5_profundidad_ilimitada() -> None:
    g = Game(Color.WHITE, ScriptedEngine("e7e5", "b8c6", "g8f6"))
    jugar(g, "e2e4", "g1f3", "f1c4")
    for _ in range(3):
        g.revert_player_move()
    assert g.position.fen() == START_FEN
    with pytest.raises(NothingToRevertError):
        g.revert_player_move()


def test_hu05_ca6_tras_jaque_mate_se_puede_revertir() -> None:
    g = Game(Color.BLACK, ScriptedEngine("f2f3", "g2g4"))
    g.play_ai()
    jugar(g, "e7e5")
    g.play_human("d8h4")
    assert g.outcome() is not None and g.outcome().reason is Reason.CHECKMATE  # type: ignore[union-attr]
    with pytest.raises(GameStateError):
        g.play_human("a7a6")
    assert g.revert_player_move() == 1
    assert g.outcome() is None and g.is_human_turn


def test_hu05_ca6b_mate_de_la_ia_deshace_dos() -> None:
    g = Game(Color.WHITE, ScriptedEngine("e7e5", "d8h4"))
    jugar(g, "f2f3", "g2g4")
    assert g.outcome() is not None
    assert g.revert_player_move() == 2
    assert g.outcome() is None


def test_hu05_ca8_repeticion_correcta_tras_revertir() -> None:
    g = Game(Color.WHITE, ScriptedEngine("g8f6", "f6g8", "g8f6", "f6g8"))
    jugar(g, "g1f3", "f3g1", "g1f3", "f3g1")
    assert g.outcome() is not None and g.outcome().reason is Reason.THREEFOLD_REPETITION  # type: ignore[union-attr]
    g.revert_player_move()
    assert g.outcome() is None


def test_play_ai_fuera_de_turno() -> None:
    g = Game(Color.WHITE, ScriptedEngine())
    with pytest.raises(GameStateError):
        g.play_ai()
    g.play_human("e2e4")
    with pytest.raises(GameStateError):
        g.play_human("d2d4")

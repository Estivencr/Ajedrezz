from ajedrez.app.game import Game
from ajedrez.domain.types import Color, PieceType, parse_square
from ajedrez.ui.gui_controller import BoardController
from tests.helpers import ScriptedEngine

E2, E4, A7, A8 = (parse_square(s) for s in ("e2", "e4", "a7", "a8"))


def ctrl(color: Color = Color.WHITE, *ucis: str, fen: str | None = None) -> BoardController:
    kwargs = {"fen": fen} if fen else {}
    return BoardController(Game(color, ScriptedEngine(*ucis), **kwargs))  # type: ignore[arg-type]


def ai_turn(c: BoardController) -> None:
    token = c.begin_ai()
    assert token is not None
    c.compute_ai(token)
    assert c.poll()


def test_hu10_ca1_seleccion_y_jugada() -> None:
    c = ctrl(Color.WHITE, "e7e5")
    c.click_square(E2)
    assert c.selected == E2 and {m.to_sq for m in c.targets} == {E2 + 8, E4}
    c.click_square(E4)
    assert c.selected is None and c.last_move is not None and c.last_move.uci == "e2e4"
    assert not c.game.is_human_turn
    ai_turn(c)
    assert c.last_move.uci == "e7e5" and c.game.is_human_turn  # type: ignore[union-attr]
    assert c.status == "Tu turno"


def test_hu10_ca1_clics_invalidos() -> None:
    c = ctrl()
    c.click_square(parse_square("e7"))  # pieza rival
    assert c.selected is None
    c.click_square(E2)
    c.click_square(parse_square("e5"))  # destino ilegal con selección -> deselecciona
    assert c.selected is None
    c.click_square(E2)
    c.click_square(E2)  # segundo clic en la misma pieza deselecciona
    assert c.selected is None
    c.click_square(parse_square("e4"))  # casilla vacía sin selección
    assert c.selected is None


def test_hu10_ca2_promocion_elegida_y_cancelada() -> None:
    c = ctrl(fen="4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
    c.click_square(A7)
    c.click_square(A8)
    assert c.pending_promotion is not None and len(c.pending_promotion) == 4
    c.click_square(E2)  # se ignora mientras se elige
    c.cancel_promotion()
    c.choose_promotion(PieceType.QUEEN)  # sin promoción pendiente: no hace nada
    c.click_square(A7)
    c.click_square(A8)
    c.choose_promotion(PieceType.KNIGHT)
    assert c.last_move is not None and c.last_move.uci == "a7a8n"


def test_hu10_ca4_gui_deshacer_mientras_piensa_descarta_el_resultado() -> None:
    c = ctrl(Color.WHITE, "e7e5")
    c.click_square(E2)
    c.click_square(E4)
    token = c.begin_ai()
    assert token is not None and c.thinking and c.begin_ai() is None
    assert c.status == "La IA está pensando…"
    c.undo()
    assert not c.thinking and c.position.move_stack == []
    c.compute_ai(token)  # el hilo viejo termina tarde
    assert not c.poll() and c.position.move_stack == []


def test_hu05_gui_deshacer_tras_resultado_listo_pero_sin_aplicar() -> None:
    c = ctrl(Color.WHITE, "e7e5")
    c.click_square(E2)
    c.click_square(E4)
    token = c.begin_ai()
    assert token is not None
    c.compute_ai(token)
    c.undo()
    assert not c.poll() and c.position.move_stack == []


def test_hu10_ca3_deshacer_rehacer_con_mensajes() -> None:
    c = ctrl(Color.WHITE, "e7e5")
    c.undo()
    assert c.message == "No hay jugadas para revertir"
    c.redo()
    assert c.message == "No hay jugadas para rehacer"
    c.click_square(E2)
    c.click_square(E4)
    ai_turn(c)
    c.undo()
    assert "revertida (2 medias jugadas)" in c.message and c.last_move is None
    c.redo()
    assert c.message == "Jugada rehecha" and c.last_move is not None and c.last_move.uci == "e7e5"


def test_hu08_ca1_hu10_ca3_nueva_partida_con_ajustes() -> None:
    c = ctrl(Color.WHITE)
    c.click_square(E2)
    c.click_square(E4)
    c.next_color, c.next_level = Color.BLACK, 3
    c.new_game()
    assert c.game.human is Color.BLACK and c.level == 3 and c.flipped
    assert c.position.move_stack == [] and not c.game.is_human_turn


def test_hu10_ca5_estado_fin_de_partida_y_jaque() -> None:
    c = ctrl(Color.WHITE, fen="6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1")
    c.click_square(0)
    c.click_square(parse_square("a8"))
    assert "jaque mate" in c.status
    assert c.begin_ai() is None
    c.click_square(0)  # partida terminada: no hace nada
    chk = ctrl(Color.WHITE, fen="4k3/8/8/8/8/8/4r3/4K3 w - - 0 1")
    assert chk.status.endswith("¡jaque!")

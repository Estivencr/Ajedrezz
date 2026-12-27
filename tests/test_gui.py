import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from ajedrez.app.game import Game  # noqa: E402
from ajedrez.domain.types import Color, parse_square  # noqa: E402
from ajedrez.ui import cli  # noqa: E402
from ajedrez.ui.gui import SQ, Gui, ease, pixel_from_square, square_from_pixel  # noqa: E402
from ajedrez.ui.gui_controller import BoardController  # noqa: E402
from tests.helpers import ScriptedEngine  # noqa: E402


class Clock:
    def __init__(self) -> None:
        self.t = 0

    def __call__(self) -> int:
        return self.t


def make(
    color: Color = Color.WHITE,
    *ucis: str,
    fen: str | None = None,
    anim_ms: int = 0,
    clock: Clock | None = None,
) -> Gui:
    kwargs = {"fen": fen} if fen else {}
    game = Game(color, ScriptedEngine(*ucis), **kwargs)  # type: ignore[arg-type]
    return Gui(
        BoardController(game),
        spawn=lambda job: job(),
        now=clock or Clock(),
        anim_ms=anim_ms,
    )


def center(g: Gui, name: str) -> tuple[int, int]:
    x, y = pixel_from_square(parse_square(name), g.c.flipped)
    return x + SQ // 2, y + SQ // 2


def mouse(kind: int, pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(kind, pos=pos, button=1)


def click(g: Gui, pos: tuple[int, int]) -> None:
    g.handle_event(mouse(pygame.MOUSEBUTTONDOWN, pos))
    g.handle_event(mouse(pygame.MOUSEBUTTONUP, pos))


def key(g: Gui, k: int) -> None:
    g.handle_event(pygame.event.Event(pygame.KEYDOWN, key=k))


@pytest.mark.parametrize("flipped", [False, True])
def test_conversion_pixel_casilla_es_biyectiva(flipped: bool) -> None:
    for sq in range(64):
        x, y = pixel_from_square(sq, flipped)
        assert square_from_pixel(x + 5, y + 5, flipped) == sq
    assert square_from_pixel(-1, 0, flipped) is None and square_from_pixel(700, 10, flipped) is None


def test_hu10_ca1_jugar_con_clics_y_ia_y_deshacer() -> None:
    g = make(Color.WHITE, "e7e5")
    click(g, center(g, "e2"))
    click(g, center(g, "e4"))
    g.update()  # fotograma 1: lanza la IA
    g.update()  # fotograma 2: aplica su jugada
    g.draw()
    assert [m.uci for m in g.c.position.move_stack] == ["e2e4", "e7e5"]
    key(g, pygame.K_u)
    assert g.c.position.move_stack == []
    key(g, pygame.K_y)
    assert len(g.c.position.move_stack) == 2
    g.draw()


def test_hu10_ca1_arrastrar_y_soltar() -> None:
    g = make(Color.WHITE, "e7e5")
    g.handle_event(mouse(pygame.MOUSEBUTTONDOWN, center(g, "e2")))
    g.handle_event(mouse(pygame.MOUSEBUTTONUP, center(g, "e4")))
    assert g.c.position.move_stack[0].uci == "e2e4"


def test_hu10_ca3_botones_del_panel() -> None:
    g = make(Color.WHITE)
    by_action = {action: rect for rect, action, _ in g.buttons()}
    click(g, by_action["color"].center)
    click(g, by_action["level"].center)
    assert g.c.next_color is Color.BLACK and g.c.next_level == 3
    click(g, by_action["level"].center)
    assert g.c.next_level == 1
    click(g, by_action["undo"].center)
    click(g, by_action["redo"].center)
    click(g, (10, 700 // 2 + 5000))  # fuera de todo
    click(g, by_action["new"].center)
    assert g.c.game.human is Color.BLACK
    g.update()  # la IA (blancas) no tiene jugadas guionizadas: no rompe
    g.draw()


def test_hu10_ca2_promocion_por_raton_y_teclado() -> None:
    fen = "4k3/P7/8/8/8/8/8/4K3 w - - 0 1"
    g = make(Color.WHITE, fen=fen)
    click(g, center(g, "a7"))
    click(g, center(g, "a8"))
    g.draw()
    rects = {pt: r for r, pt, _ in g.promotion_buttons()}
    click(g, (rects[list(rects)[1]].centerx, 5))  # panel pero fuera de botones
    key(g, pygame.K_z)  # tecla sin significado
    key(g, pygame.K_r)
    assert g.c.last_move is not None and g.c.last_move.uci == "a7a8r"

    g = make(Color.WHITE, fen=fen)
    click(g, center(g, "a7"))
    click(g, center(g, "a8"))
    rect, _, _ = g.promotion_buttons()[0]
    click(g, rect.center)
    assert g.c.last_move is not None and g.c.last_move.uci == "a7a8q"

    g = make(Color.WHITE, fen=fen)
    click(g, center(g, "a7"))
    click(g, center(g, "a8"))
    key(g, pygame.K_ESCAPE)
    assert g.c.pending_promotion is None


def test_hu10_ca5_dibujo_en_distintos_estados_y_salir() -> None:
    g = make(Color.BLACK, "e2e4", "d1h5", fen=None)
    g.update()
    click(g, center(g, "f7"))  # selecciona con tablero girado
    g.draw()
    key(g, pygame.K_n)  # nueva partida
    assert g.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(0, 0))) is True
    assert g.handle_event(pygame.event.Event(pygame.QUIT)) is False
    chk = make(Color.WHITE, fen="4k3/8/8/8/8/8/4r3/4K3 w - - 0 1")
    chk.draw()
    g2 = make(Color.WHITE, "e7e5", "b8c6", "g8f6", "d7d6", "c8e6", "f8e7", "e8g8", "h7h6")
    for u in ("e2e4", "g1f3", "f1c4", "d2d3", "c1e3", "b1c3", "e1g1", "a2a3"):
        g2.c.game.play_human(u)
        g2.c.game.apply_ai_move(g2.c.game.compute_ai_move())  # type: ignore[arg-type]
    g2.draw()


def test_main_enruta_a_la_gui(monkeypatch: pytest.MonkeyPatch) -> None:
    llamadas: list[tuple[Color, int, int | None]] = []
    monkeypatch.setattr("ajedrez.ui.gui.run_gui", lambda *a: llamadas.append(a))
    cli.main(["--gui", "--color", "negras", "--nivel", "3", "--semilla", "9"])
    assert llamadas == [(Color.BLACK, 3, 9)]


# ------------------------------------------------------------------ animaciones
def test_ease_es_suave_y_acotada() -> None:
    assert ease(-1) == 0 and ease(0) == 0 and ease(1) == 1 and ease(2) == 1
    assert ease(0.5) == 0.5 and ease(0.1) < 0.1 and ease(0.9) > 0.9  # arranca y frena despacio


def test_hu10_ca6_movimiento_se_desliza_y_termina() -> None:
    clock = Clock()
    g = make(Color.WHITE, fen=None, anim_ms=200, clock=clock)
    click(g, center(g, "e2"))
    click(g, center(g, "e4"))
    g.draw()
    assert len(g._slides) == 1 and g.animating
    clock.t = 100
    g.draw()  # a mitad de camino
    assert g.animating
    clock.t = 250
    g.draw()
    assert not g.animating and g._slides == []


def test_hu10_ca6_la_ia_espera_a_que_termine_la_animacion() -> None:
    clock = Clock()
    g = make(Color.WHITE, "e7e5", anim_ms=200, clock=clock)
    click(g, center(g, "e2"))
    click(g, center(g, "e4"))
    g.update()  # lanza la IA (calcula al instante), pero hay un deslizamiento en curso
    g.update()
    assert len(g.c.position.move_stack) == 1
    clock.t = 300
    g.update()
    assert len(g.c.position.move_stack) == 2


def test_hu10_ca6_captura_se_desvanece_y_enroque_mueve_la_torre() -> None:
    clock = Clock()
    g = make(Color.WHITE, fen="4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1", anim_ms=200, clock=clock)
    click(g, center(g, "e4"))
    click(g, center(g, "d5"))
    g.draw()
    assert g._slides[0].ghost is not None
    clock.t = 100
    g.draw()

    castle = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
    g = make(Color.WHITE, fen=castle, anim_ms=200, clock=clock)
    click(g, center(g, "e1"))
    click(g, center(g, "g1"))
    g.draw()
    assert len(g._slides) == 2  # rey y torre

    g = make(Color.WHITE, fen=castle, anim_ms=200, clock=clock)
    click(g, center(g, "e1"))
    click(g, center(g, "c1"))
    g.draw()
    assert len(g._slides) == 2


def test_captura_al_paso_se_anima() -> None:
    g = make(Color.WHITE, fen="4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1", anim_ms=200)
    click(g, center(g, "e5"))
    click(g, center(g, "d6"))
    g.draw()
    assert g._slides[0].ghost_sq == parse_square("d5") and g._slides[0].ghost is not None


def test_hu10_ca6_deshacer_se_anima_en_reversa() -> None:
    clock = Clock()
    g = make(Color.WHITE, "e7e5", anim_ms=200, clock=clock)
    click(g, center(g, "e2"))
    click(g, center(g, "e4"))
    g.draw()  # fotograma de la jugada: nace el deslizamiento
    clock.t = 300
    g.update()  # termina el deslizamiento y lanza la IA
    g.update()  # aplica su jugada
    clock.t = 600
    g.draw()  # la jugada de la IA también se desliza
    clock.t = 900
    g.draw()
    assert len(g.c.position.move_stack) == 2 and not g.animating
    key(g, pygame.K_u)
    g.draw()
    assert len(g._slides) == 2  # las dos medias jugadas deshechas se deslizan de vuelta
    clock.t = 1200
    key(g, pygame.K_y)  # rehacer salta sin animación y no rompe nada
    g.draw()


def test_arrastre_sigue_al_cursor_y_no_repite_la_animacion() -> None:
    g = make(Color.WHITE, anim_ms=200)
    g.handle_event(mouse(pygame.MOUSEBUTTONDOWN, center(g, "e2")))
    g.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(300, 300), buttons=(1, 0, 0)))
    assert g._drag_active
    g.draw()  # dibuja la pieza bajo el cursor
    g.handle_event(mouse(pygame.MOUSEBUTTONUP, center(g, "e4")))
    g.draw()
    assert g.c.position.move_stack[0].uci == "e2e4"
    assert g._slides == [] and not g._drag_active


def test_clic_sobre_la_misma_pieza_no_arrastra() -> None:
    g = make(Color.WHITE, anim_ms=200)
    click(g, center(g, "e2"))  # selecciona
    g.handle_event(mouse(pygame.MOUSEBUTTONDOWN, center(g, "e2")))  # segundo clic: deselecciona
    assert g._drag_sq is None
    g.handle_event(mouse(pygame.MOUSEBUTTONUP, center(g, "e2")))
    g.handle_event(pygame.event.Event(pygame.MOUSEMOTION, pos=(5, 5), buttons=(1, 0, 0)))
    assert not g._drag_active


def test_nueva_partida_no_anima() -> None:
    g = make(Color.WHITE, anim_ms=200)
    click(g, center(g, "e2"))
    click(g, center(g, "e4"))
    g._slides.clear()
    key(g, pygame.K_n)
    g.draw()
    assert g._slides == []

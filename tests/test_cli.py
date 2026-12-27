import pytest

from ajedrez.app.game import Game
from ajedrez.domain.types import Color
from ajedrez.ui import cli
from tests.helpers import ScriptedEngine


def correr(game: Game, *entradas: str) -> str:
    it = iter(entradas)
    out: list[str] = []

    def read(_: str) -> str:
        try:
            return next(it)
        except StopIteration:
            raise EOFError from None

    cli.run(game, read, out.append)
    return "\n".join(out)


def test_hu08_ca2_ia_abre_si_el_jugador_elige_negras() -> None:
    texto = correr(Game(Color.BLACK, ScriptedEngine("e2e4")), "salir")
    assert "La IA juega e2e4" in texto


def test_cli_jugada_ilegal_y_ayuda() -> None:
    texto = correr(Game(Color.WHITE, ScriptedEngine()), "e2e5", "xx", "ayuda", "salir")
    assert texto.count("Jugada no válida") == 2
    assert "e2e4" in texto


def test_hu05_cli_deshacer() -> None:
    texto = correr(
        Game(Color.WHITE, ScriptedEngine("e7e5")), "e2e4", "deshacer", "deshacer", "salir"
    )
    assert "Jugada revertida (2 medias jugadas)" in texto
    assert "No hay jugadas para revertir" in texto


def test_cli_fin_de_partida_y_deshacer_tras_mate() -> None:
    g = Game(Color.BLACK, ScriptedEngine("f2f3", "g2g4"))
    texto = correr(g, "e7e5", "d8h4", "deshacer", "salir")
    assert "Ganan las negras por jaque mate" in texto
    assert "Jugada revertida (1 media jugada)" in texto
    texto2 = correr(Game(Color.WHITE, ScriptedEngine("e7e5", "d8h4")), "f2f3", "g2g4", "salir")
    assert "jaque mate" in texto2


def test_cli_jaque_y_ia_sin_respuesta() -> None:
    texto = correr(Game(Color.BLACK, ScriptedEngine("e2e4", "d1h5")), "f7f6", "salir")
    assert "¡Jaque!" in texto
    assert "La IA no pudo mover" in correr(Game(Color.BLACK, ScriptedEngine()))


def test_cli_eof_termina() -> None:
    correr(Game(Color.WHITE, ScriptedEngine()))


def test_hu08_ca1_hu09_ca1_cli_main_argumentos(monkeypatch: pytest.MonkeyPatch) -> None:
    capturado: list[Game] = []
    monkeypatch.setattr(cli, "run", lambda game: capturado.append(game))
    cli.main(["--color", "negras", "--nivel", "1", "--semilla", "3"])
    assert capturado[0].human is Color.BLACK


def test_hu06_hu07_cli_rehacer_e_historial() -> None:
    g = Game(Color.WHITE, ScriptedEngine("e7e5"))
    texto = correr(g, "e2e4", "rehacer", "deshacer", "rehacer", "historial", "salir")
    assert "No hay jugadas para rehacer" in texto
    assert "Jugada rehecha (2 medias jugadas)" in texto
    assert "1. e4 e5" in texto
    assert "Aún no hay jugadas." in correr(
        Game(Color.WHITE, ScriptedEngine()), "historial", "salir"
    )

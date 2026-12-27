"""Interfaz de terminal. Solo orquesta entrada/salida; las reglas viven en domain/app."""

from __future__ import annotations

import argparse
from collections.abc import Callable

from ajedrez.app.game import (
    Game,
    GameStateError,
    NothingToRedoError,
    NothingToRevertError,
    engine_for_level,
)
from ajedrez.domain.position import IllegalMoveError, Outcome, Result
from ajedrez.domain.types import Color
from ajedrez.ui.render import render_board

UNDO = {"deshacer", "revertir", "undo"}
REDO = {"rehacer", "redo"}
HISTORY = {"historial", "historia"}
QUIT = {"salir", "quit", "exit"}


def describe(outcome: Outcome) -> str:
    who = {
        Result.WHITE_WINS: "Ganan las blancas",
        Result.BLACK_WINS: "Ganan las negras",
        Result.DRAW: "Tablas",
    }[outcome.result]
    return f"{who} por {outcome.reason.value} ({outcome.result.value})"


def run(
    game: Game,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> None:
    while True:
        outcome = game.outcome()
        if outcome is not None:
            write(render_board(game.position, game.human))
            write(describe(outcome))
            if read("Escribe 'deshacer' o 'salir': ").strip().lower() in UNDO:
                _revert(game, write)
                continue
            return
        if not game.is_human_turn:
            move = game.play_ai()
            if move is None:
                write("La IA no pudo mover.")
                return
            write(f"La IA juega {move.uci}")
            continue
        write(render_board(game.position, game.human))
        if game.position.is_check():
            write("¡Jaque!")
        try:
            raw = read(
                "Tu jugada (ej. e2e4 o Nf3; 'deshacer', 'rehacer', 'historial', 'ayuda', 'salir'): "
            )
            text = raw.lstrip("\ufeff").strip()
            line = text.lower()
        except EOFError:
            return
        if line in QUIT:
            return
        if line in UNDO:
            _revert(game, write)
        elif line in REDO:
            _redo(game, write)
        elif line in HISTORY:
            write(format_history(game.history_san()) or "Aún no hay jugadas.")
        elif line == "ayuda":
            write(
                "Jugadas legales: " + " ".join(sorted(m.uci for m in game.position.legal_moves()))
            )
        else:
            try:
                game.play_human(text)
            except (IllegalMoveError, GameStateError, ValueError) as e:
                write(f"Jugada no válida: {e}")


def format_history(sans: list[str]) -> str:
    """'1. e4 e5 2. Nf3' — numeración estándar."""
    parts = []
    for i in range(0, len(sans), 2):
        parts.append(f"{i // 2 + 1}. " + " ".join(sans[i : i + 2]))
    return " ".join(parts)


def _redo(game: Game, write: Callable[[str], None]) -> None:
    try:
        n = game.redo_player_move()
    except NothingToRedoError as e:
        write(str(e))
    else:
        write(f"Jugada rehecha ({n} media{'s' if n > 1 else ''} jugada{'s' if n > 1 else ''}).")


def _revert(game: Game, write: Callable[[str], None]) -> None:
    try:
        n = game.revert_player_move()
    except NothingToRevertError as e:
        write(str(e))
    else:
        write(f"Jugada revertida ({n} media{'s' if n > 1 else ''} jugada{'s' if n > 1 else ''}).")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="ajedrez", description="Ajedrez contra la IA")
    parser.add_argument("--color", choices=["blancas", "negras"], default="blancas")
    parser.add_argument("--nivel", type=int, choices=[1, 2, 3], default=2)
    parser.add_argument("--semilla", type=int, default=None)
    parser.add_argument("--gui", action="store_true", help="interfaz gráfica (requiere pygame-ce)")
    args = parser.parse_args(argv)
    human = Color.WHITE if args.color == "blancas" else Color.BLACK
    if args.gui:
        from ajedrez.ui.gui import run_gui

        run_gui(human, args.nivel, args.semilla)
        return
    run(Game(human, engine_for_level(args.nivel, args.semilla)))

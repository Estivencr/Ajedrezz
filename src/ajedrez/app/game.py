"""Casos de uso de la partida contra la IA (HU-05, HU-08, HU-09)."""

from __future__ import annotations

import random
import re
import threading
from collections.abc import Callable

from ajedrez.ai.search import choose_move
from ajedrez.domain.position import START_FEN, Outcome, Position
from ajedrez.domain.san import history_san, parse_san
from ajedrez.domain.types import Color, Move

_UCI = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")

Engine = Callable[[Position, Callable[[], bool]], Move | None]


class NothingToRevertError(Exception):
    """El jugador no tiene ninguna jugada propia que revertir."""

    def __init__(self) -> None:
        super().__init__("No hay jugadas para revertir")


class NothingToRedoError(Exception):
    """No hay jugadas revertidas que rehacer."""

    def __init__(self) -> None:
        super().__init__("No hay jugadas para rehacer")


class GameStateError(ValueError):
    """Acción inválida en el estado actual (partida terminada o no es tu turno)."""


def engine_for_level(level: int, seed: int | None = None) -> Engine:
    rng = random.Random(seed)
    return lambda position, cancel: choose_move(position, level, rng, cancel)


class Game:
    def __init__(
        self,
        human: Color = Color.WHITE,
        engine: Engine | None = None,
        fen: str = START_FEN,
    ) -> None:
        self.position = Position(fen)
        self.human = human
        self._engine = engine or engine_for_level(2)
        self._first_turn = self.position.turn
        self._cancel_event = threading.Event()
        self._redo: list[list[Move]] = []  # lotes revertidos (HU-06), el último al final

    @property
    def ai_color(self) -> Color:
        return self.human.opposite

    @property
    def is_human_turn(self) -> bool:
        return self.position.turn is self.human

    def outcome(self) -> Outcome | None:
        return self.position.outcome()

    def play_human(self, text: str) -> Move:
        if self.outcome() is not None:
            raise GameStateError("La partida ya terminó")
        if not self.is_human_turn:
            raise GameStateError("No es tu turno")
        move = self.position.play_uci(text) if _UCI.match(text) else self._play_san(text)
        self._redo.clear()  # una jugada nueva invalida lo que se podía rehacer (HU-06 CA3)
        return move

    def _play_san(self, text: str) -> Move:
        move = parse_san(self.position, text)
        self.position.play(move)
        return move

    def compute_ai_move(self) -> Move | None:
        """Calcula la jugada de la IA SIN aplicarla. Se puede llamar desde otro hilo.

        La IA busca sobre una copia de la posición (sin historial), así la UI puede seguir
        leyendo la partida real. Devuelve None si `cancel_ai()` canceló esta búsqueda.
        """
        if self.outcome() is not None or self.is_human_turn:
            raise GameStateError("La IA no puede mover ahora")
        event = threading.Event()
        self._cancel_event = event
        move = self._engine(Position(self.position.fen()), event.is_set)
        return None if event.is_set() else move

    def apply_ai_move(self, move: Move) -> None:
        if self.outcome() is not None or self.is_human_turn:
            raise GameStateError("La IA no puede mover ahora")
        self.position.play(move)

    def play_ai(self) -> Move | None:
        """Calcula y aplica la jugada de la IA. Devuelve None si la búsqueda fue cancelada."""
        move = self.compute_ai_move()
        if move is not None:
            self.apply_ai_move(move)
        return move

    def cancel_ai(self) -> None:
        """Cancela la búsqueda en curso (la UI la llama, desde otro hilo, antes de revertir)."""
        self._cancel_event.set()

    def _ply_color(self, index: int) -> Color:
        return self._first_turn if index % 2 == 0 else self._first_turn.opposite

    def revert_player_move(self) -> int:
        """HU-05: revierte la última jugada del jugador (y la respuesta de la IA, si la hubo).

        Solo el jugador puede revertir y solo su propia jugada: nunca se revierte únicamente
        la jugada de la IA. Siempre termina en el turno del jugador. Devuelve las medias
        jugadas deshechas.
        """
        self.cancel_ai()
        stack_len = len(self.position.move_stack)
        target = next(
            (i for i in range(stack_len - 1, -1, -1) if self._ply_color(i) is self.human),
            None,
        )
        if target is None:
            raise NothingToRevertError
        undone = stack_len - target
        batch = self.position.move_stack[target:]
        for _ in range(undone):
            self.position.pop()
        self._redo.append(batch)
        return undone

    def redo_player_move(self) -> int:
        """HU-06: rehace el último lote revertido (jugada del jugador + respuesta de la IA).

        Reproduce las mismas jugadas, sin volver a consultar a la IA. Devuelve las medias jugadas.
        """
        if not self._redo:
            raise NothingToRedoError
        batch = self._redo.pop()
        for move in batch:
            self.position.play(move)
        return len(batch)

    def history_san(self) -> list[str]:
        """HU-07: historial de la partida en notación algebraica estándar."""
        return history_san(self.position)

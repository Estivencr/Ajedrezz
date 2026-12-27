"""Lógica de la interfaz gráfica sin pygame.

Selección, promoción, IA en segundo plano, deshacer/rehacer.
Probable en modo headless. La IA se calcula con `compute_ai` (pensado para un hilo) y se aplica
en el hilo principal con `poll`; un *token* descarta resultados obsoletos (HU-05 CA3: revertir
mientras la IA piensa cancela su búsqueda).
"""

from __future__ import annotations

import threading

from ajedrez.app.game import (
    Game,
    GameStateError,
    NothingToRedoError,
    NothingToRevertError,
    engine_for_level,
)
from ajedrez.domain.position import IllegalMoveError, Position
from ajedrez.domain.types import Color, Move, PieceType
from ajedrez.ui.cli import describe


class BoardController:
    def __init__(self, game: Game, level: int = 2, seed: int | None = None) -> None:
        self.game = game
        self.level = level
        self.seed = seed
        self.next_color = game.human  # ajustes que se aplican en «Nueva partida»
        self.next_level = level
        self.selected: int | None = None
        self.targets: list[Move] = []
        self.pending_promotion: list[Move] | None = None
        self.last_move: Move | None = None
        self.message = ""
        self.thinking = False
        self._token = 0
        self._done = False
        self._result: Move | None = None
        self._lock = threading.Lock()

    # --------------------------------------------------------------- consulta
    @property
    def position(self) -> Position:
        return self.game.position

    @property
    def flipped(self) -> bool:
        return self.game.human is Color.BLACK

    @property
    def status(self) -> str:
        outcome = self.game.outcome()
        if outcome is not None:
            return describe(outcome)
        if self.thinking:
            return "La IA está pensando…"
        turno = "Tu turno" if self.game.is_human_turn else "Turno de la IA"
        return turno + (" — ¡jaque!" if self.position.is_check() else "")

    # ---------------------------------------------------------------- jugador
    def _clear_selection(self) -> None:
        self.selected, self.targets, self.pending_promotion = None, [], None

    def _can_act(self) -> bool:
        return self.game.outcome() is None and self.game.is_human_turn and not self.thinking

    def click_square(self, sq: int) -> None:
        if not self._can_act() or self.pending_promotion is not None:
            return
        chosen = [m for m in self.targets if m.to_sq == sq]
        if self.selected is not None and chosen:
            if len(chosen) > 1:  # promoción: hay que elegir pieza
                self.pending_promotion = chosen
            else:
                self._play(chosen[0])
            return
        piece = self.position.piece_at(sq)
        if piece is not None and piece.color is self.game.human and sq != self.selected:
            self.selected = sq
            self.targets = self.position.legal_moves_from(sq)
        else:
            self._clear_selection()

    def choose_promotion(self, piece_type: PieceType) -> None:
        if self.pending_promotion is None:
            return
        for move in self.pending_promotion:
            if move.promotion is piece_type:
                self._play(move)
                return

    def cancel_promotion(self) -> None:
        self._clear_selection()

    def _play(self, move: Move) -> None:
        try:
            self.game.play_human(move.uci)
        except (IllegalMoveError, GameStateError) as e:  # pragma: no cover - defensivo
            self.message = str(e)
            return
        self._token += 1
        self.last_move = move
        self.message = ""
        self._clear_selection()

    # --------------------------------------------------------------------- IA
    def begin_ai(self) -> int | None:
        """Devuelve un token si hay que lanzar la IA (la UI la ejecuta en un hilo)."""
        with self._lock:
            if self.thinking or self.game.outcome() is not None or self.game.is_human_turn:
                return None
            self.thinking, self._done, self._result = True, False, None
            return self._token

    def compute_ai(self, token: int) -> None:
        """Calcula la jugada (hilo de trabajo). No toca la partida real."""
        try:
            move = self.game.compute_ai_move()
        except GameStateError:  # pragma: no cover - la partida cambió bajo nuestros pies
            move = None
        with self._lock:
            if token == self._token:
                self._result, self._done = move, True

    def poll(self) -> bool:
        """Aplica la jugada de la IA si está lista (hilo principal). True si cambió algo."""
        with self._lock:
            if not (self.thinking and self._done):
                return False
            move, self.thinking, self._done, self._result = self._result, False, False, None
        if move is not None:
            self.game.apply_ai_move(move)
            self.last_move = move
        return True

    # ------------------------------------------------------- deshacer / rehacer
    def _invalidate_ai(self) -> None:
        self.game.cancel_ai()
        with self._lock:
            self._token += 1
            self.thinking, self._done, self._result = False, False, None
        self._clear_selection()

    def _after_history_change(self) -> None:
        stack = self.position.move_stack
        self.last_move = stack[-1] if stack else None

    def undo(self) -> None:
        self._invalidate_ai()
        try:
            n = self.game.revert_player_move()
        except NothingToRevertError as e:
            self.message = str(e)
            return
        self.message = (
            f"Jugada revertida ({n} media{'s' if n > 1 else ''} jugada{'s' if n > 1 else ''})"
        )
        self._after_history_change()

    def redo(self) -> None:
        self._invalidate_ai()
        try:
            self.game.redo_player_move()
        except NothingToRedoError as e:
            self.message = str(e)
            return
        self.message = "Jugada rehecha"
        self._after_history_change()

    # ----------------------------------------------------------- nueva partida
    def new_game(self) -> None:
        self._invalidate_ai()
        self.level = self.next_level
        self.game = Game(self.next_color, engine_for_level(self.level, self.seed))
        self.last_move, self.message = None, ""

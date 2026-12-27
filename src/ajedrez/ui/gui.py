"""Interfaz gráfica con pygame-ce.

Solo dibuja y traduce eventos; la lógica está en BoardController.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass

import pygame

from ajedrez.app.game import Game, engine_for_level
from ajedrez.domain.types import Color, Move, Piece, PieceType, square
from ajedrez.ui.cli import format_history
from ajedrez.ui.gui_controller import BoardController

SQ = 80
BOARD = SQ * 8
PANEL = 300
SIZE = (BOARD + PANEL, BOARD)

LIGHT, DARK = (240, 217, 181), (181, 136, 99)
SELECTED, LAST, CHECK = (246, 246, 105), (205, 210, 106), (230, 80, 80)
BG, PANEL_BG, TEXT, MUTED = (38, 36, 33), (49, 46, 43), (235, 235, 235), (160, 160, 160)
BUTTON, BUTTON_HOVER = (75, 72, 71), (100, 96, 94)

# Glifos rellenos para ambos bandos; el color los distingue.
GLYPHS = {
    PieceType.KING: "♚",
    PieceType.QUEEN: "♛",
    PieceType.ROOK: "♜",
    PieceType.BISHOP: "♝",
    PieceType.KNIGHT: "♞",
    PieceType.PAWN: "♟",
}
PROMOTIONS = (
    (PieceType.QUEEN, "Dama"),
    (PieceType.ROOK, "Torre"),
    (PieceType.BISHOP, "Alfil"),
    (PieceType.KNIGHT, "Caballo"),
)
COLOR_NAMES = {Color.WHITE: "Blancas", Color.BLACK: "Negras"}


def square_from_pixel(x: int, y: int, flipped: bool) -> int | None:
    if not (0 <= x < BOARD and 0 <= y < BOARD):
        return None
    col, row = x // SQ, y // SQ
    return square(7 - col, row) if flipped else square(col, 7 - row)


def pixel_from_square(sq: int, flipped: bool) -> tuple[int, int]:
    f, r = sq % 8, sq // 8
    col, row = (7 - f, r) if flipped else (f, 7 - r)
    return col * SQ, row * SQ


ANIM_MS = 220


def ease(t: float) -> float:
    """Suavizado (smoothstep): arranca y frena con suavidad."""
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


@dataclass
class Slide:
    """Pieza que se desliza de `src` a `dst`; la pieza real en `dst` se oculta mientras dura."""

    piece: Piece
    src: int
    dst: int
    start: int
    ghost: Piece | None = None  # pieza capturada que se desvanece en `ghost_sq`
    ghost_sq: int = 0


def _start_thread(job: Callable[[], None]) -> None:
    threading.Thread(target=job, daemon=True).start()


class Gui:
    def __init__(
        self,
        controller: BoardController,
        spawn: Callable[[Callable[[], None]], None] = _start_thread,
        now: Callable[[], int] = pygame.time.get_ticks,
        anim_ms: int = ANIM_MS,
    ) -> None:
        pygame.init()
        self.c = controller
        self.spawn = spawn
        self.now = now
        self.anim_ms = anim_ms
        self._slides: list[Slide] = []
        self._stack: tuple[str, ...] = tuple(m.uci for m in controller.position.move_stack)
        self._board: list[Piece | None] = list(controller.position.board)
        self._drag_sq: int | None = None
        self._drag_active = False
        self._drag_pos = (0, 0)
        self._suppress = False
        self._piece_cache: dict[Piece, pygame.Surface] = {}
        self.screen = pygame.display.set_mode(SIZE)
        pygame.display.set_caption("Ajedrez")
        names = "segoeuisymbol,dejavusans,arialunicodems,freesans"
        self.piece_font = pygame.font.SysFont(names, 58)
        self.font = pygame.font.SysFont("segoeui,dejavusans,arial", 18)
        self.small = pygame.font.SysFont("consolas,dejavusansmono,couriernew", 15)
        self.big = pygame.font.SysFont("segoeui,dejavusans,arial", 26, bold=True)
        self._down: int | None = None
        self._history_key: tuple[str, ...] = ()
        self._history_text = ""

    # ------------------------------------------------------------- botones
    def buttons(self) -> list[tuple[pygame.Rect, str, str]]:
        x, w = BOARD + 20, PANEL - 40
        labels = [
            ("undo", "Deshacer  (U)"),
            ("redo", "Rehacer  (Y)"),
            ("color", f"Color: {COLOR_NAMES[self.c.next_color]}"),
            ("level", f"Nivel IA: {self.c.next_level}"),
            ("new", "Nueva partida  (N)"),
        ]
        return [
            (pygame.Rect(x, 150 + i * 46, w, 38), key, text) for i, (key, text) in enumerate(labels)
        ]

    def promotion_buttons(self) -> list[tuple[pygame.Rect, PieceType, str]]:
        x, w = BOARD + 20, PANEL - 40
        return [
            (pygame.Rect(x, 150 + i * 46, w, 38), pt, name)
            for i, (pt, name) in enumerate(PROMOTIONS)
        ]

    def _do(self, action: str) -> None:
        c = self.c
        if action == "undo":
            c.undo()
        elif action == "redo":
            c.redo()
        elif action == "color":
            c.next_color = c.next_color.opposite
        elif action == "level":
            c.next_level = c.next_level % 3 + 1
        elif action == "new":
            c.new_game()

    # -------------------------------------------------------------- eventos
    def handle_event(self, event: pygame.event.Event) -> bool:
        """Procesa un evento. Devuelve False si hay que cerrar la aplicación."""
        c = self.c
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_u, pygame.K_BACKSPACE):
                c.undo()
            elif event.key == pygame.K_y:
                c.redo()
            elif event.key == pygame.K_n:
                c.new_game()
            elif event.key == pygame.K_ESCAPE:
                c.cancel_promotion()
            elif c.pending_promotion is not None:
                keys = {
                    pygame.K_q: PieceType.QUEEN,
                    pygame.K_r: PieceType.ROOK,
                    pygame.K_b: PieceType.BISHOP,
                    pygame.K_n: PieceType.KNIGHT,
                }
                if event.key in keys:
                    c.choose_promotion(keys[event.key])
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._on_press(event.pos)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._on_release(event.pos)
        elif event.type == pygame.MOUSEMOTION and self._drag_sq is not None:
            self._drag_active = True
            self._drag_pos = event.pos
        return True

    def _on_press(self, pos: tuple[int, int]) -> None:
        c = self.c
        if pos[0] >= BOARD:
            if c.pending_promotion is not None:
                for rect, piece_type, _ in self.promotion_buttons():
                    if rect.collidepoint(pos):
                        c.choose_promotion(piece_type)
                return
            for rect, action, _ in self.buttons():
                if rect.collidepoint(pos):
                    self._do(action)
            return
        sq = square_from_pixel(pos[0], pos[1], c.flipped)
        self._down = sq
        if sq is not None:
            c.click_square(sq)
            if c.selected == sq:  # pieza propia recién seleccionada: puede arrastrarse
                self._drag_sq, self._drag_active, self._drag_pos = sq, False, pos

    def _on_release(self, pos: tuple[int, int]) -> None:
        """Arrastrar y soltar: soltar en otra casilla equivale a hacer clic en ella."""
        sq = square_from_pixel(pos[0], pos[1], self.c.flipped)
        if sq is not None and self._down is not None and sq != self._down:
            before = len(self.c.position.move_stack)
            self.c.click_square(sq)
            # La pieza ya estaba bajo el cursor: no la animamos de nuevo desde el origen.
            self._suppress = self._drag_active and len(self.c.position.move_stack) > before
        self._down, self._drag_sq, self._drag_active = None, None, False

    @property
    def animating(self) -> bool:
        return bool(self._active_slides())

    def update(self) -> None:
        self._sync()
        if not self.animating:  # la IA «espera» a que termine el movimiento anterior
            self.c.poll()
        token = self.c.begin_ai()
        if token is not None:
            self.spawn(lambda: self.c.compute_ai(token))

    # ----------------------------------------------------------------- dibujo
    def draw(self) -> None:
        self._sync()
        self.screen.fill(BG)
        self._draw_board()
        self._draw_panel()
        pygame.display.flip()

    # -------------------------------------------------------------- animación
    def _active_slides(self) -> list[Slide]:
        t = self.now()
        self._slides = [sl for sl in self._slides if t - sl.start < self.anim_ms]
        return self._slides

    def _sync(self) -> None:
        """Detecta jugadas hechas o deshechas desde el último fotograma y crea sus animaciones."""
        pos = self.c.position
        stack = tuple(m.uci for m in pos.move_stack)
        prev, prev_board, board = self._stack, self._board, list(pos.board)
        if stack != prev and self.anim_ms > 0:
            moves = pos.move_stack
            if len(stack) == len(prev) + 1 and stack[:-1] == prev:
                if self._suppress:
                    self._suppress = False
                else:
                    self._add_forward(moves[-1], prev_board, board)
            elif (
                len(stack) < len(prev)
                and prev[: len(stack)] == stack
                and len(prev) - len(stack) <= 2
            ):
                popped = [Move.from_uci(u) for u in prev[len(stack) :]]
                for m in popped:
                    piece = prev_board[m.to_sq]
                    if piece is not None:
                        self._slides.append(Slide(piece, m.to_sq, m.from_sq, self.now()))
        self._suppress = False if stack != prev else self._suppress
        self._stack, self._board = stack, board

    def _add_forward(
        self, move: Move, before: list[Piece | None], after: list[Piece | None]
    ) -> None:
        t = self.now()
        piece = after[move.to_sq]
        mover = before[move.from_sq]
        if piece is None or mover is None:  # pragma: no cover - defensivo
            return
        slide = Slide(piece, move.from_sq, move.to_sq, t)
        captured, cap_sq = before[move.to_sq], move.to_sq
        if captured is None and mover.type is PieceType.PAWN and move.from_sq % 8 != move.to_sq % 8:
            cap_sq = move.to_sq + (-8 if mover.color is Color.WHITE else 8)  # al paso
            captured = before[cap_sq]
        slide.ghost, slide.ghost_sq = captured, cap_sq
        self._slides.append(slide)
        if (
            mover.type is PieceType.KING and abs(move.to_sq - move.from_sq) == 2
        ):  # enroque: la torre
            kingside = move.to_sq > move.from_sq
            rook_src = move.from_sq + (3 if kingside else -4)
            rook_dst = move.from_sq + (1 if kingside else -1)
            rook = after[rook_dst]
            if rook is not None:
                self._slides.append(Slide(rook, rook_src, rook_dst, t))

    # ----------------------------------------------------------------- dibujo
    def _piece_surface(self, piece: Piece) -> pygame.Surface:
        cached = self._piece_cache.get(piece)
        if cached is None:
            white = piece.color is Color.WHITE
            fill, outline = (
                ((250, 250, 250), (20, 20, 20)) if white else ((30, 30, 30), (230, 230, 230))
            )
            cached = pygame.Surface((SQ, SQ), pygame.SRCALPHA)
            glyph = GLYPHS[piece.type]
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                img = self.piece_font.render(glyph, True, outline)
                cached.blit(img, img.get_rect(center=(SQ // 2 + dx, SQ // 2 + dy)))
            img = self.piece_font.render(glyph, True, fill)
            cached.blit(img, img.get_rect(center=(SQ // 2, SQ // 2)))
            self._piece_cache[piece] = cached
        return cached

    def _blit_piece(self, piece: Piece, topleft: tuple[float, float], alpha: int = 255) -> None:
        surf = self._piece_surface(piece)
        if alpha < 255:
            surf = surf.copy()
            surf.set_alpha(alpha)
        self.screen.blit(surf, (round(topleft[0]), round(topleft[1])))

    def _draw_board(self) -> None:
        c = self.c
        pos = c.position
        slides = self._active_slides()
        hidden = {sl.dst for sl in slides}
        if self._drag_active and self._drag_sq is not None:
            hidden.add(self._drag_sq)
        check_sq = None
        if pos.is_check():
            check_sq = next(
                s
                for s, p in enumerate(pos.board)
                if p is not None and p.color is pos.turn and p.type is PieceType.KING
            )
        for sq in range(64):
            x, y = pixel_from_square(sq, c.flipped)
            rect = pygame.Rect(x, y, SQ, SQ)
            color = LIGHT if (sq % 8 + sq // 8) % 2 == 1 else DARK
            if c.last_move and sq in (c.last_move.from_sq, c.last_move.to_sq):
                color = LAST
            if sq == c.selected:
                color = SELECTED
            if sq == check_sq:
                color = CHECK
            pygame.draw.rect(self.screen, color, rect)
            piece = pos.piece_at(sq)
            if piece is not None and sq not in hidden:
                self._blit_piece(piece, (x, y))
            if any(m.to_sq == sq for m in c.targets):
                cx, cy = rect.center
                radius = 10 if piece is None else 34
                width = 0 if piece is None else 4
                pygame.draw.circle(self.screen, (90, 90, 90), (cx, cy), radius, width)
        self._draw_coordinates()
        t = self.now()
        for sl in slides:
            k = ease((t - sl.start) / self.anim_ms)
            if sl.ghost is not None:
                gx, gy = pixel_from_square(sl.ghost_sq, c.flipped)
                self._blit_piece(sl.ghost, (gx, gy), round(255 * (1 - k)))
            sx, sy = pixel_from_square(sl.src, c.flipped)
            dx, dy = pixel_from_square(sl.dst, c.flipped)
            self._blit_piece(sl.piece, (sx + (dx - sx) * k, sy + (dy - sy) * k))
        if self._drag_active and self._drag_sq is not None:
            dragged = pos.piece_at(self._drag_sq)
            if dragged is not None:
                mx, my = self._drag_pos
                self._blit_piece(dragged, (mx - SQ / 2, my - SQ / 2))

    def _draw_coordinates(self) -> None:
        flipped = self.c.flipped
        for i in range(8):
            file = "abcdefgh"[7 - i if flipped else i]
            rank = str(i + 1 if flipped else 8 - i)
            on_light = (i % 2 == 0) == flipped  # la casilla de la fila inferior cambia de color
            color = DARK if on_light else LIGHT
            self.screen.blit(self.small.render(file, True, color), (i * SQ + SQ - 12, BOARD - 18))
            self.screen.blit(self.small.render(rank, True, MUTED), (3, i * SQ + 2))

    def _draw_panel(self) -> None:
        c = self.c
        pygame.draw.rect(self.screen, PANEL_BG, pygame.Rect(BOARD, 0, PANEL, BOARD))
        x = BOARD + 20
        self.screen.blit(self.big.render("Ajedrez", True, TEXT), (x, 14))
        self.screen.blit(self.font.render(c.status, True, TEXT), (x, 56))
        self.screen.blit(self.small.render(c.message, True, MUTED), (x, 86))
        self.screen.blit(
            self.small.render(f"Tú: {COLOR_NAMES[c.game.human]} · IA nivel {c.level}", True, MUTED),
            (x, 108),
        )
        mouse = pygame.mouse.get_pos()
        if c.pending_promotion is not None:
            self.screen.blit(self.font.render("Promocionar a:", True, TEXT), (x, 124))
            for rect, _, name in self.promotion_buttons():
                self._draw_button(rect, name, rect.collidepoint(mouse))
            return
        for rect, _, text in self.buttons():
            self._draw_button(rect, text, rect.collidepoint(mouse))
        self._draw_history(x, 150 + 5 * 46 + 8)

    def _draw_button(self, rect: pygame.Rect, text: str, hover: bool) -> None:
        pygame.draw.rect(self.screen, BUTTON_HOVER if hover else BUTTON, rect, border_radius=6)
        img = self.font.render(text, True, TEXT)
        self.screen.blit(img, img.get_rect(center=rect.center))

    def _draw_history(self, x: int, y: int) -> None:
        stack = tuple(m.uci for m in self.c.position.move_stack)
        if stack != self._history_key:  # history_san es costoso: solo si cambió la partida
            self._history_key = stack
            self._history_text = format_history(self.c.game.history_san())
        words, lines, line = self._history_text.split(), [], ""
        for word in words:
            if len(line) + len(word) + 1 > 30:
                lines.append(line)
                line = ""
            line = f"{line} {word}".strip()
        lines.append(line)
        for i, text in enumerate(lines[-(BOARD - y) // 18 :]):
            self.screen.blit(self.small.render(text, True, MUTED), (x, y + i * 18))


def run_gui(human: Color, level: int, seed: int | None = None) -> None:  # pragma: no cover
    controller = BoardController(Game(human, engine_for_level(level, seed)), level, seed)
    gui = Gui(controller)
    clock = pygame.time.Clock()
    running = True
    while running:
        for event in pygame.event.get():
            running = gui.handle_event(event) and running
        gui.update()
        gui.draw()
        clock.tick(60)
    pygame.quit()

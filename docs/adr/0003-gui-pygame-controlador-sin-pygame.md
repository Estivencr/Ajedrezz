# ADR-0003 — GUI con pygame-ce y controlador independiente de pygame

**Estado:** Aceptado

## Contexto
Se quiere una interfaz gráfica sin tocar dominio ni IA, y que revertir mientras la IA piensa (HU-05 CA3)
funcione sin congelar la ventana ni aplicar jugadas obsoletas.

## Decisión
- **pygame-ce** (el `pygame` original no compila en Python 3.14). Dependencia opcional `[gui]`.
- `ui/gui_controller.py` (sin pygame, 100 % testeable) contiene la lógica: selección, promoción,
  deshacer/rehacer, ajustes de nueva partida. `ui/gui.py` solo dibuja y traduce eventos; se prueba en
  modo headless con `SDL_VIDEODRIVER=dummy`.
- La IA corre en un hilo sobre **una copia** de la posición (`Game.compute_ai_move`); el hilo principal
  aplica el resultado (`apply_ai_move`) solo si su *token* sigue vigente. Deshacer/rehacer/nueva partida
  invalidan el token y cancelan la búsqueda. Cada búsqueda tiene su propio `threading.Event`, así una
  búsqueda vieja no puede «resucitar» por una cancelación posterior.

## Consecuencias
La IA busca sin historial de repeticiones (la copia se crea desde el FEN).

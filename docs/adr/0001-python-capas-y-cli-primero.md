# ADR-0001 — Python, arquitectura por capas, CLI primero

**Estado:** Aceptado

- Python ≥ 3.12 con tipado estricto (mypy strict), ruff, pytest, hypothesis.
- Capas: `domain` (reglas, sin I/O) ← `ai` (búsqueda) ← `app` (casos de uso: partida, deshacer) ← `ui`.
  Dependencias solo hacia adentro; se hace cumplir con import-linter en `scripts/verify.ps1`.
- UI inicial: terminal. Una UI gráfica (pygame/web) queda como ADR futuro; no debe tocar el dominio.
- IA: minimax/alfa-beta con niveles por profundidad; usa la misma API `push/pop` del dominio.

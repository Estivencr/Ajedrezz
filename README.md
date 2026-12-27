# Ajedrez

Juego de ajedrez en Python: humano contra IA, con deshacer/rehacer, historial en notación algebraica (SAN),
interfaz de terminal e interfaz gráfica.

## Características
- Reglas FIDE completas: enroque, captura al paso, promoción, jaque, jaque mate y tablas (ahogado, material
  insuficiente, repetición triple, regla de 50 movimientos).
- **Revertir y rehacer** jugadas sin límite. Contra la IA se deshacen tu jugada y la respuesta, y vuelve tu turno.
- IA con tres niveles de dificultad y elección de color.
- Terminal (acepta `e2e4` y `Nf3`) y GUI con pygame-ce: clic o arrastrar, promoción, animaciones e historial.

## Instalación
Requiere Python 3.12 o superior.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[gui]"      # solo jugar
pip install -e ".[dev]"      # además, herramientas de desarrollo
```

## Cómo jugar
```powershell
python -m ajedrez --color blancas --nivel 2          # terminal
python -m ajedrez --color negras --nivel 3 --gui     # interfaz gráfica
```

| Opción | Valores | Por defecto |
|---|---|---|
| `--color` | `blancas`, `negras` | `blancas` |
| `--nivel` | `1` (fácil), `2`, `3` (difícil) | `2` |
| `--semilla` | entero, para partidas reproducibles | aleatoria |
| `--gui` | abre la interfaz gráfica | terminal |

**Terminal:** escribe la jugada (`e2e4`, `Nf3`, `O-O`, `e8=Q`). Comandos: `ayuda`, `historial`, `deshacer`,
`rehacer`, `salir`.

**GUI:** `U` o Retroceso deshace, `Y` rehace, `N` inicia una partida nueva, `Esc` cancela. Al promocionar, `Q`/`R`/`B`/`N`
eligen la pieza. Los botones del panel cambian color y nivel para la siguiente partida.

### Acceso directo en el escritorio (Windows)
```powershell
./scripts/crear-acceso-directo.ps1 [-Color negras] [-Nivel 3]
```
Crea «Ajedrez» en el escritorio con icono (`assets/ajedrez.ico`, regenerable con `scripts/generar-icono.py`).

## Desarrollo
```powershell
./scripts/verify.ps1
```
Es la puerta de calidad: ruff, mypy (strict), import-linter y pytest con cobertura mínima del 90 %. Nada se
considera terminado hasta que pasa.

### Arquitectura
Capas con dependencias solo hacia adentro (verificado por import-linter):

```
domain (puro) ← ai ← app (casos de uso) ← ui
```

La GUI solo dibuja; su lógica está en `ui/gui_controller.py`. La IA busca en un hilo sobre una copia de la posición.

### Documentación
- [Historias de usuario y criterios de aceptación](docs/product/historias-de-usuario.md): cada criterio tiene un
  test `test_huNN_caN_...`.
- [ADR](docs/adr/): decisiones de arquitectura.

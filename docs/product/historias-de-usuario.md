# Historias de usuario

Formato: HU + criterios de aceptación en Given/When/Then. Cada criterio debe mapear a al menos un test
(nombrar el test con el ID, p. ej. `test_hu05_ca1_...`). Estado: ☐ pendiente · ◐ en curso · ☑ hecho.

## Épica 1 — Partida básica
- ☑ **HU-01** Como jugador quiero ver un tablero con las piezas en posición inicial para empezar a jugar.
- ☑ **HU-02** Como jugador quiero mover piezas solo con movimientos legales para que se respeten las reglas.
- ☑ **HU-03** Como jugador quiero movimientos especiales (enroque, al paso, promoción) para jugar ajedrez completo.
- ☑ **HU-04** Como jugador quiero que se detecte jaque, jaque mate y tablas (ahogado, material insuficiente,
  repetición triple, regla de 50 movimientos) para saber cuándo termina la partida.

## Épica 2 — Control de la partida
- ☑ **HU-05** Como jugador quiero **poder revertir la jugada** para corregir un error o reconsiderar mi movimiento.
- ☑ **HU-06** Como jugador quiero rehacer una jugada revertida para recuperarla si me arrepiento.
- ☑ **HU-07** Como jugador quiero ver el historial de jugadas en notación algebraica (SAN).

## Épica 3 — Contra la IA
- ☑ **HU-08** Como jugador quiero jugar contra la IA eligiendo mi color.
- ☑ **HU-09** Como jugador quiero elegir el nivel de dificultad de la IA.

## Épica 4 — Interfaz
- ☑ **HU-10** Como jugador quiero una interfaz gráfica (clic o arrastrar, jugadas legales resaltadas, promoción,
  deshacer/rehacer, historial, nueva partida) para jugar cómodamente. Ver ADR-0003.

---

## HU-08 — Jugar contra la IA eligiendo color (detalle)
- **CA1** El jugador elige blancas o negras (`--color`, o el botón «Color» de la GUI para la siguiente partida).
- **CA2** Si el jugador elige negras, la IA abre la partida.
- **CA3** La jugada de la IA es siempre legal y calcularla no altera la posición real.
- **CA4** Con la misma semilla la IA juega igual (partidas reproducibles).

## HU-09 — Nivel de dificultad (detalle)
- **CA1** Hay tres niveles (`--nivel 1|2|3`, o el botón «Nivel IA» de la GUI); por defecto el 2.
- **CA2** Profundidad de búsqueda 1, 2 y 3 respectivamente; el nivel 1 además elige al azar entre jugadas
  casi equivalentes (tolerancia 150 cp), el 2 con 30 cp y el 3 siempre la mejor.
- **CA3** Todos los niveles dan mate en uno cuando existe.
- **CA4** El nivel 2 o más no entrega material que ve recuperable en su horizonte de búsqueda.

## HU-10 — Interfaz gráfica (detalle)
- **CA1** Se juega con clic (origen y destino) o arrastrando la pieza; los clics inválidos no rompen nada.
- **CA2** La promoción pregunta la pieza (botones o teclas Q/R/B/N) y se puede cancelar.
- **CA3** Deshacer (U / Retroceso), Rehacer (Y) y Nueva partida (N) con color y nivel elegibles.
- **CA4** Deshacer mientras la IA piensa descarta su resultado (ADR-0003).
- **CA5** El panel muestra el estado (turno, jaque, fin de partida) y el historial en SAN.
- **CA6** Las jugadas, capturas, enroques y deshacer se animan; la IA espera a que termine la animación.

## HU-05 — Revertir la jugada (detalle)

**Como** jugador **quiero** poder revertir la jugada **para** corregir un error o reconsiderar mi movimiento.

### Criterios de aceptación
- **CA1 — Deshacer simple.** *Dado* una partida con ≥1 jugada, *cuando* pido revertir, *entonces* el tablero, el
  turno, los derechos de enroque, la casilla de al paso y los contadores (50 mov.) vuelven exactamente al estado
  previo a esa jugada.
- **CA2 — Restauración completa.** Revertir restaura capturas, enroques (rey y torre), capturas al paso y
  promociones (el peón reaparece, la pieza promovida desaparece).
- **CA3 — Contra la IA.** *Dado* una partida contra la IA, *cuando* revierto, *entonces* se deshacen **dos
  medias jugadas** (la de la IA y la mía) y vuelve a ser mi turno. Si la IA aún no respondió, solo se deshace la mía.
  Revertir mientras la IA piensa cancela su búsqueda.
- **CA3b — Solo la jugada del jugador.** Solo el jugador humano puede revertir, y únicamente **su propia
  jugada**: nunca se puede revertir solo la jugada de la IA, ni la IA puede pedir revertir. Tras revertir, la
  posición queda siempre en el turno del jugador, justo antes de la jugada que él deshizo. Si el jugador aún
  no ha movido (p. ej. juega negras y la IA abrió), no hay nada que revertir.
- **CA4 — Sin historial.** *Dado* una partida sin jugadas, *cuando* pido revertir, *entonces* no pasa nada y se
  informa «No hay jugadas para revertir» (sin error ni cambio de estado).
- **CA5 — Profundidad ilimitada.** Se puede revertir sucesivamente hasta la posición inicial.
- **CA6 — Partida terminada.** Se puede revertir tras jaque mate/tablas; la partida vuelve a estar en curso.
- **CA7 — Consistencia.** Para toda secuencia legal de jugadas, `jugar(m)` seguido de `revertir()` es la
  identidad sobre el estado (verificado con property-based testing).
- **CA8 — Repetición triple.** El conteo de repeticiones se mantiene correcto tras revertir.

### Fuera de alcance
Revertir en partidas online; límite de deshacer por dificultad (posible HU futura).

### Notas de diseño
Ver [ADR-0002](../adr/0002-deshacer-via-pila-de-movimientos.md).

## HU-06 — Rehacer (detalle)
- **CA1** Tras revertir, rehacer repone exactamente las medias jugadas deshechas (la del jugador y la respuesta
  de la IA) sin volver a consultar a la IA.
- **CA2** Revertir varias veces y rehacer otras tantas repone en orden inverso (pila).
- **CA3** Si el jugador hace una jugada nueva, lo revertido deja de poder rehacerse.
- **CA4** Sin nada que rehacer: se informa «No hay jugadas para rehacer» sin cambiar el estado.

## HU-07 — Historial en SAN (detalle)
- **CA1** Peones, piezas, capturas, enroques (`O-O`, `O-O-O`), promoción (`=Q`), al paso (`exd6`).
- **CA2** Desambiguación por columna, fila o ambas cuando varias piezas iguales pueden ir a la misma casilla.
- **CA3** Sufijos `+` (jaque) y `#` (mate).
- **CA5** El jugador puede escribir sus jugadas en SAN (`Nf3`, `exd5`, `O-O`, `e8=Q`); `x`, `=`, `+`, `#` son
  opcionales. Una jugada ambigua o ilegal se rechaza sin cambiar el estado.
- **CA4** El historial de la partida se muestra numerado (`1. e4 e5 2. Nf3`) con el comando `historial`
  y consultarlo no altera la posición.

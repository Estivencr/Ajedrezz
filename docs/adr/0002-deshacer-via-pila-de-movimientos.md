# ADR-0002 — Deshacer mediante pila de movimientos reversibles

**Estado:** Propuesto

## Contexto
HU-05 exige revertir cualquier jugada con restauración exacta (enroque, al paso, promoción, contadores).

## Decisión
`Board`/`Game` mantiene una **pila de `UndoRecord`** creada en `push(move)`: guarda la pieza capturada
(y su casilla, relevante en al paso), derechos de enroque previos, casilla al paso previa, contador de 50
movimientos previo y hash de posición. `pop()` los restaura. El motor de la IA reutiliza el mismo
`push/pop` para su búsqueda (sin copiar tableros).

## Alternativas descartadas
- **Copiar el estado completo por jugada (snapshots):** simple pero costoso para la IA.
- **Reconstruir desde la posición inicial reproduciendo jugadas:** O(n), frágil.

## Consecuencias
`push/pop` deben ser inversos exactos: se verifica con tests de propiedad (hypothesis).
La capa de aplicación decide *cuántas* medias jugadas revertir (CA3 de HU-05); el dominio solo sabe hacer `pop`.
Regla de producto: solo el jugador humano puede revertir, y solo su propia jugada (CA3b). La IA usa `push/pop`
únicamente en su búsqueda interna; el caso de uso `revertir_jugada_del_jugador` es el único punto público de
deshacer y siempre termina en el turno del jugador.

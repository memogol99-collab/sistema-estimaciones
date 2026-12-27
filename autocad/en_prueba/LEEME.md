# Comandos en prueba

LISP que todavía **no** forman parte de MemoPRO: no entran al bundle ni a la
cinta. Se cargan a mano (APPLOAD) para probarlos en AutoCAD; cuando quedan
bien se pasan a `fuente/` y al catálogo (`herramientas/catalogo.py`).

## En prueba

### `RSON_ReducirSondajes.lsp`: reducir sondajes dibujados (v1.0)

`RSON` reduce sondajes que ya están en el dibujo: puntos (POINT) con su
etiqueta (TEXT o MTEXT con la profundidad), etiquetas solas y bloques de
sondaje con atributo. Enter al seleccionar toma todos.

* **Cada etiqueta con su punto**: el punto cuyo valor es el de la etiqueta
  (como cota o como profundidad) a no más de una altura de texto; si ninguno
  coincide, el más cercano. Se quedan o se quitan juntos.
* **Signo de las etiquetas**: lo ve comparándolas con su punto (XYZ-Tools las
  escribe en profundidad, sin signo). Las etiquetas solas y los bloques se
  leen igual. *Z de los puntos*: *Cota* (Z negativa = hondo, lo normal) o
  *Profundidad* (Z positiva = hondo).
* **Método Plano (sin encimar)**: del más somero al más profundo (o al revés,
  o como están dibujados), se queda cada sondaje cuya etiqueta no toque la de
  uno que ya se quedó, con un *Margen* entre etiquetas. Lo más somero siempre
  aparece en el plano. Los puntos sin etiqueta ocupan un cuadro del *Tamaño*
  dado (de fábrica, la altura de las etiquetas). Las etiquetas ya están a la
  escala del plano en el dibujo, así que no se pide escala.
* **Método Celda**: uno por celda del tamaño dado: el más somero, el más
  profundo, el más cercano al centro o el primero dibujado.
* Dice cuántos quedan y pregunta *¿Quitar esos sondajes? [Si/Cambiar/No]*.
  Los quitados pasan a una capa `<capa>_ELIMINADOS` apagada (punto y
  etiqueta, cada uno a la suya) o se borran. Un solo `U` deshace.
* Se recuerdan los ajustes. Índice por celdas: el tiempo crece en proporción
  al número de sondajes.

Prueba sin AutoCAD: `python herramientas/probar_rson.py`.

## Ya pasaron a MemoPRO

* `HYP_LineasBordes.lsp` (HYPACK: `LNWP`, `LNWT`, `RLNW`, `ILNW`, `ELNW`, `IBRD`,
  `EBRD`): en MemoPRO 3.2.16, en `fuente/HYP_LineasBordes.lsp` y en el grupo
  *Batimetría*; notas en `docs/HYP_LineasBordes.md`.
* `BNP_BordesNube.lsp` (bordes de una nube de puntos): en MemoPRO 3.2.12, en
  `fuente/BNP_BordesNube.lsp` y en el grupo *Batimetría* (desde 3.2.14).
* `ORTO_Ortofotos.lsp` (ortofotos: `IORTO` y `RORTO`): en MemoPRO 3.2.13, en
  `fuente/ORTO_Ortofotos.lsp` y en el grupo *Topografía*; notas en
  `docs/ORTO_Ortofotos.md`.

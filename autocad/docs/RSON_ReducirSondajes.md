# Reducir sondajes dibujados (RSON)

Desde MemoPRO 3.2.18, en la parte que se despliega del grupo *Batimetría* (en el menú desplegable, *Batimetría* → *Más comandos*). Código: `fuente/RSON_ReducirSondajes.lsp`.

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

Prueba sin AutoCAD: `python herramientas/probar_rson.py` (prueba el archivo del bundle).


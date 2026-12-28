# Tabla de colores (TCOLOR)

Desde MemoPRO 3.2.19. Una sola tabla de colores para todos los comandos que
colorean por elevación o profundidad. La tabla es un archivo `.HCF` de HYPACK
(se hace y se edita en el *Editor Tabla Color* de HYPACK, o se guarda desde
COLZ con *Guardar .HCF*).

**Cada dibujo con su tabla (TCOLOR 1.2, MemoPRO 3.2.20).** No todos los
archivos tienen el mismo rango de elevaciones y se puede trabajar con varios a
la vez, así que la tabla que se **elige, edita (Rango) o cambia (Z, Usar)** en
un dibujo se guarda **en ese dibujo** (diccionario `MEMO_TCOLOR` del DWG, con
una copia del `.HCF` por si el archivo se mueve) y sólo ese dibujo la usa.
Los dibujos **sin tabla propia** usan la **tabla por defecto** (la que se
usaba antes de esta versión queda por defecto). En el cuadro:

* **Asignarla por defecto**: la tabla de este dibujo pasa a ser la de por
  defecto para los dibujos sin tabla propia (los que tienen la suya no cambian).
* **Usar la de por defecto**: este dibujo deja su tabla y vuelve a la de por
  defecto.

El cuadro dice si la tabla es *propia de este dibujo* o *la de por defecto*,
y cuál es la de por defecto. Abrir TCOLOR y Aceptar sin cambiar nada no le
pone tabla propia al dibujo. En la línea de comandos: `-TCOLOR`, opción
**Defecto** [*Asignar* / *Volver*].

`TCOLOR` (en la parte que se despliega de *Batimetría* y de *Topografía*)
abre un cuadro de diálogo: la tabla y su archivo (*Elegir tabla .HCF...*), el
*Rango* (mínimo, máximo e intervalo; dice cuántas bandas saldrían; *Guardar
como tabla nueva...*), *Z de los objetos*, *Los comandos colorean con esta
tabla*, la lista de bandas y *Dibujar leyenda*. *Aceptar* guarda Z y Usar;
*Cancelar* no los cambia (elegir tabla o guardar un rango sí quedan).

`-TCOLOR` hace lo mismo en la línea de comandos:

* **Tabla**: elige el `.HCF`. Queda en uso.
* **Rango**: el **mismo estilo de colores** con otro *Mínimo*, *Máximo* e
  *Intervalo* (Enter deja el de ahora). Los colores de la tabla se reparten en
  las bandas nuevas, de la primera a la última, como en el editor de HYPACK;
  el máximo se ajusta a un múltiplo del intervalo (hasta 256 bandas). Se
  guarda como otro `.HCF` (propone *«tabla» «mínimo» a «máximo».hcf* junto a
  la original, que no se toca), con las zonas y colores personales de la
  original, y queda en uso. También se abre en HYPACK.
* **Z**: *Profundidad* (Z negativa = hondo; la tabla dice metros de
  profundidad, como en HYPACK) o *Cota* (Z tal cual).
* **Usar**: *Si* / *No*. Con *Si*, los comandos colorean con la tabla.
* **Lista**: las bandas con su rango y su color.
* **Leyenda**: dibuja la leyenda (cuadro de color y rango por banda) en la
  capa `LEYENDA_TABLA`.

Bandas como en HYPACK: la primera es todo lo que está debajo del mínimo, cada
una va desde el valor de la anterior hasta el suyo, y la última es el máximo y
todo lo de arriba. Los colores se ponen como color verdadero (RGB).

| Comando | Con la tabla en uso |
|---|---|
| COLZ | Abre con la paleta *Tabla HYPACK (.HCF)* y la Z de TCOLOR (si la tabla se eligió o cambió desde la última vez; si escoges otra paleta en COLZ, se respeta). Al colorear con la tabla, los demás comandos usan la misma Z. |
| XYZ-Tools (IXYZ) | *Colores* = *Tabla de colores (TCOLOR)*: una capa por banda (`<prefijo>_<lote>_BAJO`, `_01`... `_ALTO`, de la Z menor a la mayor). Las bandas abiertas siempre se colorean. |
| MALLA-PUNTOS | Los rangos de color son las bandas de la tabla. |
| CPEC | Colorea los puntos con la tabla, sin preguntar la escala. |
| ECN | Curvas y etiquetas con el color de la banda de su elevación; las etiquetas nuevas toman el color de su curva. ECN-LIMPIA regresa los colores de antes. |

Las funciones están en MEMO_Lib (`memo:tc-...`). Ajustes guardados:
`MEMO_CCN_HCF` (la tabla), `MEMO_TABLA_USAR`, `MEMO_TABLA_Z`.

Prueba sin AutoCAD: `python herramientas/probar_tcolor.py`.

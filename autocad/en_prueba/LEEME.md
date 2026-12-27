# Comandos en prueba

LISP que todavía **no** forman parte de MemoPRO: no entran al bundle ni a la
cinta. Se cargan a mano (APPLOAD) para probarlos en AutoCAD; cuando quedan
bien se pasan a `fuente/` y al catálogo (`herramientas/catalogo.py`).

## En prueba

### `HYP_LineasBordes.lsp`: líneas planeadas y bordes de HYPACK (v1.2)

| Comando | Qué hace |
|---|---|
| `LNWP` | Líneas paralelas a un eje (línea o polilínea, también con arcos) |
| `LNWT` | Transversales a un eje cada tantos metros; el nombre es el cadenamiento (`1+020`) |
| `ILNW` | Importa un `.LNW` de HYPACK (una polilínea por línea, con su nombre) |
| `ELNW` | Exporta líneas y polilíneas a un `.LNW` |
| `RLNW` | Recorta líneas ya dibujadas a un polígono (como *Recortar líneas* del Editor de líneas de HYPACK) |
| `IBRD` | Importa un borde `.BRD` (respeta Inside / Outside) |
| `EBRD` | Exporta una polilínea cerrada o un círculo a un `.BRD`, Inside u Outside |

`LNWP` y `LNWT` muestran los ajustes en la línea de comandos; se cambia el que
haga falta (separación, lado, cantidad, extender, alternar sentido, nombres,
texto, recortar) y Enter dibuja. Luego preguntan `[Si/Cambiar/Quitar]` y si se exportan
al `.LNW`. Los ajustes se recuerdan.

* **Paralelas**: esquinas en punta; en vueltas cerradas por dentro se quitan
  los tramos que se cruzarían, como hace `OFFSET`. Los arcos van en tramos de
  5°. Se numeran de izquierda a derecha (izquierda según el sentido del eje).
* **Transversales**: en un vértice del eje van por la bisectriz. Con
  *Extremos = Si* también hay una en cada extremo del eje.
* **Recortar** (opción de `LNWP` y `LNWT`, y el comando `RLNW`): se elige el
  polígono (polilínea cerrada o círculo) y qué parte se queda:
  * *Dentro* (lo normal) o *Fuera*. Propone *Fuera* si el borde es Outside
    (de `IBRD`) o está en una capa `*ISLA*`.
  * Con *Dentro* pregunta si se **ajustan al borde**: las líneas que no
    llegan se alargan hasta el borde (en la dirección de su primer y último
    tramo) y las que se pasan se cortan en él. Una línea que queda toda
    afuera se quita aunque su prolongación cruce el polígono. Con *Fuera* no
    se alarga (quedaría sin fin).
  * Lo que va justo sobre el borde se queda.
  * Las líneas que quedan fuera no se dibujan (en `RLNW`, se borran).
  * Si una línea cruza el polígono más de una vez, cada parte de más se llama
    como la línea con `-2`, `-3`...
  * El rótulo del nombre (cadenamiento) queda en el nuevo inicio de cada
    línea, se haya alargado o recortado; `RLNW` mueve los que ya estaban.
  * Recorre los lados del polígono una vez por tramo de línea: con un borde
    de 8000 vértices tarda unos segundos.
* **Nombres**: se guardan en la polilínea (datos `MEMO_HYP`). `ELNW` los usa
  y escribe las líneas en el orden en que se crearon; las que no tienen nombre
  se llaman `L001`, `L002`...
* **Bordes Inside / Outside**: el último renglón del `.BRD` es el punto de
  referencia, y HYPACK conserva los datos del lado donde está. Dentro =
  *Inside* (se eliminan los puntos de afuera); fuera = casilla *Outside* del
  Editor de bordes (se eliminan los de adentro, como en una isla).
  * `IBRD` lo detecta: los Inside van a la capa `HYP_BORDE` (rojo) y los
    Outside a `HYP_BORDE_OUTSIDE` (magenta), y lo guarda en la polilínea.
  * `EBRD` pregunta `[Dentro/Fuera]` y propone lo guardado por `IBRD`, o
    *Fuera* si la capa se llama `*ISLA*` (como `BORDE_ISLAS` de `BNP`).
* **Archivos**: se escriben con 2 decimales, como HYPACK. Al leer se aceptan
  espacios, tabuladores, comas o punto y coma, decimales con coma y renglones
  de encabezado.
* **Probado con archivos reales de HYPACK** (bordes exterior, interior e isla
  de más de 8000 vértices y una LNW de 54 transversales): importar y volver a
  exportar da el mismo archivo, renglón por renglón, y el mismo lado
  Inside/Outside. Las funciones recorren las listas una sola vez (sin `nth`
  en ciclos), para que un borde de miles de vértices no tarde en AutoCAD.

Prueba sin AutoCAD: `python herramientas/probar_hyp.py`.

## Ya pasaron a MemoPRO

* `BNP_BordesNube.lsp` (bordes de una nube de puntos): en MemoPRO 3.2.12, en
  `fuente/BNP_BordesNube.lsp` y en el grupo *Batimetría* (desde 3.2.14).
* `ORTO_Ortofotos.lsp` (ortofotos: `IORTO` y `RORTO`): en MemoPRO 3.2.13, en
  `fuente/ORTO_Ortofotos.lsp` y en el grupo *Topografía*; notas en
  `docs/ORTO_Ortofotos.md`.

# Comandos en prueba

LISP que todavía **no** forman parte de MemoPRO: no entran al bundle ni a la
cinta. Se cargan a mano (APPLOAD) para probarlos en AutoCAD; cuando quedan
bien se pasan a `fuente/` y al catálogo (`herramientas/catalogo.py`).

## ORTO_Ortofotos.lsp

| Comando | Qué hace |
|---|---|
| `IORTO` | Importa una ortofoto (JP2, TIF, ECW, SID, JPG, PNG) en su lugar y a su escala, con su archivo de mundo (.j2w, .tfw…) o su georreferencia interna (GeoTIFF/GeoJP2). La pone en la capa ORTOFOTO, al fondo, y ofrece recortarla. |
| `RORTO` | Recorta una ortofoto del dibujo con un polígono (polilínea cerrada, puntos o rectángulo) y guarda un archivo nuevo sólo con lo recortado, sin perder calidad (TIF/PNG sin pérdida, JP2 sin pérdida o comprimido, JPG). Lo inserta en el mismo lugar, recortado al polígono. |

- Para recortar, o para leer la georreferencia interna, usa GDAL, que viene
  con QGIS u OSGeo4W. Lo busca solo; si no lo encuentra, pide `gdal_translate.exe`
  una vez y lo recuerda (`MEMO_GDAL_BIN`).
- La ortofoto original nunca se modifica: GDAL sólo la lee (sin dejar
  `.aux.xml` a su lado), el recorte no puede guardarse con su nombre ni con el
  de su archivo de mundo (si se elige, lo dice y vuelve a abrir el cuadro para
  guardar, v1.3), y en el dibujo se queda salvo que se conteste `Si` a
  quitarla (por omisión `No`; el archivo nunca se borra).
- JP2 lentos (v1.3). Al recortar dice con qué driver de GDAL se lee la
  ortofoto. Si es `JP2OpenJPEG` (no hay soporte ECW) y el JP2 está guardado
  en un solo bloque o en bloques de más de 8192 x 8192, OpenJPEG recorre casi
  todo el archivo por cada pedazo de 1024 x 1024 que lee: un recorte grande
  tarda horas o días y la ventana de GDAL se queda en 0. Antes de empezar,
  PowerShell lee el encabezado del JP2 (el script `jp2info.ps1` que el LISP
  escribe en `%TEMP%\MemoPRO_orto\`; sólo lee unos bytes), y si es así RORTO
  lo dice con el tiempo aproximado (unos 200 MB por segundo y núcleo) y
  pregunta `¿Recortar de todos modos? [Si/No] <No>`. Con el soporte ECW de
  GDAL (paquete `gdal-ecw` de OSGeo4W) el JP2 se lee con `JP2ECW` y tarda
  minutos. Si PowerShell no puede leer el encabezado, se recorta como antes.
- La ventana de GDAL dice qué paso va (`Paso 1 de 3`...); el tercero (leer la
  ortofoto y guardar el recorte) es el que tarda, con su avance de 0 a 100.
  Ctrl+C en esa ventana (o cerrarla) detiene el recorte. Si puede tardar más
  de un minuto, RORTO lo dice antes (un millón de píxeles por segundo y
  núcleo, más o menos; v1.3 lo decía desde 500 millones de píxeles).
- Si el recorte no se hace (v1.4), RORTO dice en qué paso se quedó, cuánto se
  esperó, a qué hora empezó cada paso y si se detuvo con Ctrl+C o cerrando la
  ventana, y muestra sólo los errores de GDAL. El aviso *the source raster
  dataset has a SRS, but the cutline features not* es normal (el polígono va
  en píxeles de la ventana) y ya no se muestra. Cada paso deja en
  `%TEMP%\MemoPRO_orto\gdal.log` la marca `[Paso N de 3]` y la hora (`time /t`)
  antes de lo que diga GDAL. Cuando sí se hace, dice cuánto tardó.
- El VRT del paso 2 va en bloques de 1024 x 1024 (v1.4): la ortofoto se lee en
  menos pedazos y más grandes, que con ECW cuesta menos.
- Revisa los archivos con el FileSystemObject de Windows (rutas de red
  `\\servidor\...` y archivos de varios GB). Para encontrar el archivo de la
  ortofoto prueba primero lo rápido: donde AutoCAD dice que la encontró, la
  carpeta del dibujo, las carpetas donde el usuario la ubicó antes
  (`MEMO_ORTO_OTRAS`, hasta 5), las de búsqueda del proyecto (`PROJECTNAME`),
  la misma ruta por las unidades de red mapeadas (aunque usen el nombre del
  servidor y la ruta su IP) y las rutas de búsqueda. La ruta guardada va al
  final, porque si es de red y no responde Windows tarda en decirlo. Si no
  aparece, dice por qué (la red no respondió y cuánto se esperó, no hay acceso,
  falta la carpeta o el archivo) y lo pide. Antes de recortar revisa que el
  archivo tenga la proporción de la imagen del dibujo.
- El TIF que guarda es el que AutoCAD lee: LZW sin predictor y nunca BigTIFF
  (AutoCAD no abre BigTIFF; para recortes de más de 4 GB conviene JP2). Lleva
  la transparencia como máscara interna, que usan QGIS y GDAL; en AutoCAD el
  recorte se ve por el contorno (IMAGECLIP).
- El archivo está en UTF-8, como `fuente/`. Para entregarlo suelto se usa la
  copia sólo con ASCII que hace `herramientas/lsp_ascii.py` (en las cadenas,
  `¿Dónde` va como `\277D\363nde`, que AutoLISP lee igual): un `.lsp` suelto
  puede llegar convertido a UTF-8 y AutoCAD, que lo lee como ANSI, mostraría
  `Â¿EstÃ¡`.

Prueba sin AutoCAD: `python3 herramientas/probar_orto.py`. Primero revisa el
archivo como lo lee AutoCAD (`herramientas/lispestricto.py`: paréntesis,
`if`/`setq`/`cond` bien armados, número de argumentos de cada llamada,
variables declaradas), porque minilisp perdona errores que AutoCAD no, y hace
y revisa la copia ASCII, que es la que carga en las pruebas. Simula AutoCAD
para la búsqueda del archivo (red que no responde, unidades mapeadas, carpeta
recordada, diálogo) y el nombre del recorte (elegir la original vuelve a
preguntar). Con GDAL y python-gdal/numpy instalados también hace el recorte
real con la misma línea de comandos que arma el LISP, lo compara píxel por
píxel y revisa que las ortofotos de origen no cambien; con PowerShell (`pwsh`
en Linux) lee además el encabezado de JP2 en bloques y en un solo bloque con
el mismo script del LISP, y prueba el aviso con el encabezado simulado. Revisa
la bitácora de cada recorte (los 3 pasos con su hora) y hace fallar el paso 2
y el 3 para ver lo que dice RORTO; lo que dice con Ctrl+C se prueba con la
bitácora que mandó el usuario.

## Ya pasaron a MemoPRO

* `BNP_BordesNube.lsp` (bordes de una nube de puntos): en MemoPRO 3.2.12, en
  `fuente/BNP_BordesNube.lsp` y en el grupo *Nube de Puntos*.

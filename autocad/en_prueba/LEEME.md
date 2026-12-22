# Comandos en prueba

LISP que todavía **no** forman parte de MemoPRO: no entran al bundle ni a la
cinta. Se cargan a mano (APPLOAD) para probarlos en AutoCAD; cuando quedan
bien se pasan a `fuente/` y al catálogo (`herramientas/catalogo.py`).

## ORTO_Ortofotos.lsp

| Comando | Qué hace |
|---|---|
| `IORTO` | Importa una ortofoto (JP2, TIF, ECW, SID, JPG, PNG) en su lugar y a su escala, con su archivo de mundo (.j2w, .tfw…) o su georreferencia interna (GeoTIFF/GeoJP2). La pone en la capa ORTOFOTO, al fondo, y ofrece recortarla. |
| `RORTO` | Recorta una ortofoto del dibujo con un polígono (polilínea cerrada, puntos o rectángulo) y guarda un archivo nuevo sólo con lo recortado, sin perder calidad (TIF/PNG sin pérdida, JP2 sin pérdida o comprimido, JPG). Lo inserta en el mismo lugar, recortado al polígono, y puede quitar la original del dibujo. |

- Para recortar, o para leer la georreferencia interna, usa GDAL, que viene
  con QGIS u OSGeo4W. Lo busca solo; si no lo encuentra, pide `gdal_translate.exe`
  una vez y lo recuerda (`MEMO_GDAL_BIN`).
- Revisa los archivos con el FileSystemObject de Windows (rutas de red
  `\\servidor\...` y archivos de varios GB). Si la ruta guardada en el dibujo no
  existe, busca en la carpeta del dibujo y, si no, pide el archivo.
- El TIF que guarda es el que AutoCAD lee: LZW sin predictor y nunca BigTIFF
  (AutoCAD no abre BigTIFF; para recortes de más de 4 GB conviene JP2). Lleva
  la transparencia como máscara interna, que usan QGIS y GDAL; en AutoCAD el
  recorte se ve por el contorno (IMAGECLIP).
- El archivo está en UTF-8, como `fuente/`. Para cargarlo en AutoCAD se usa
  la copia en Windows-1252 (la misma conversión que hace `construir_bundle.py`).

Prueba sin AutoCAD: `python3 herramientas/probar_orto.py`. Primero revisa el
archivo como lo lee AutoCAD (`herramientas/lispestricto.py`: paréntesis,
`if`/`setq`/`cond` bien armados, número de argumentos de cada llamada,
variables declaradas), porque minilisp perdona errores que AutoCAD no. Con
GDAL y python-gdal/numpy instalados también hace el recorte real con la misma
línea de comandos que arma el LISP y compara píxel por píxel.

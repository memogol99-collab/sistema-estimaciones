;;; MemoPRO 3.2.13 - archivo generado por construir_bundle.py
;;; Origen: @fuente/ORTO_Ortofotos.lsp

;;; =====================================================================
;;;  ORTO_Ortofotos.lsp  -  MemoPRO  v1.4  2026-12-24 (en MemoPRO desde 3.2.13)
;;;
;;;  IORTO  Importa una ortofoto (JP2, TIF, ECW, SID, JPG, PNG...) en su
;;;         lugar y a su escala: toma la georreferencia del archivo de
;;;         mundo (.j2w, .tfw, .jgw...) o de la propia imagen (GeoTIFF,
;;;         GeoJP2), la pone en la capa ORTOFOTO, al fondo, y ofrece
;;;         recortarla en ese momento.
;;;  RORTO  Recorta una ortofoto que ya está en el dibujo con un polígono
;;;         (polilínea cerrada, puntos o rectángulo) y GUARDA un archivo
;;;         nuevo sólo con lo recortado, sin perder calidad:
;;;           .tif  sin pérdida (LZW), fuera del polígono queda transparente
;;;           .jp2  sin pérdida o comprimido (se pregunta)
;;;           .png  sin pérdida, con transparencia
;;;           .jpg  con algo de pérdida (para compartir)
;;;         Lo inserta en el mismo lugar, recortado al polígono. La
;;;         ortofoto original NO se modifica: GDAL sólo la lee, y en el dibujo
;;;         se queda salvo que el usuario pida quitarla (el archivo no se borra).
;;;         También escribe el archivo de mundo (.tfw, .j2w...) para QGIS.
;;;
;;;  Para recortar se necesita GDAL, que viene gratis con QGIS u OSGeo4W.
;;;  Se busca solo en C:\Program Files\QGIS*, C:\OSGeo4W* y en el PATH; si
;;;  no aparece, se pide gdal_translate.exe una vez y se recuerda.
;;;
;;;  Los archivos se revisan con el FileSystemObject de Windows (no con
;;;  findfile): sirven rutas de red (\\servidor\carpeta) y archivos de
;;;  varios GB. El archivo de la ortofoto se busca primero en lo rápido:
;;;  donde AutoCAD dice que lo encontró, la carpeta del dibujo, las carpetas
;;;  donde el usuario lo ubicó antes, las del proyecto, las unidades de red
;;;  mapeadas y las rutas de búsqueda; al final en la ruta guardada en el
;;;  dibujo (si es de red y no responde, Windows tarda). Si no aparece, se
;;;  pide; antes de recortar se revisa que sea la misma imagen del dibujo.
;;;
;;;  Un JP2 que GDAL lee con OpenJPEG y que está guardado en un solo bloque
;;;  (o en bloques enormes) se lee lentísimo: por cada pedazo de 1024 x 1024
;;;  OpenJPEG recorre casi todo el archivo, y un recorte grande tarda horas
;;;  o días. Antes de empezar, PowerShell lee el encabezado del JP2 (sin leer
;;;  la imagen) y, si es así, RORTO lo dice con el tiempo aproximado y
;;;  pregunta si de todos modos se recorta.
;;;
;;;  Cada paso del recorte deja en la bitácora (gdal.log) su número y la
;;;  hora en que empezó: si el recorte no se hace, RORTO dice en qué paso se
;;;  quedó, cuánto tardó, si se detuvo con Ctrl+C (o cerrando la ventana) y
;;;  sólo los errores de GDAL, sin sus avisos normales.
;;; =====================================================================

(vl-load-com)

;;; ---------------------------------------------------------------------
;;; Textos y números (funciones puras: se prueban fuera de AutoCAD)
;;; ---------------------------------------------------------------------

;; Número de un texto: "575000.12", "-0.25", "1.2345e-05", "0,25"
(defun orto:numero (txt / p)
  (setq txt (vl-string-trim " \t\r\n" (vl-string-translate "," "." txt))
        p (vl-string-search "E" (strcase txt)))
  (if p
    (* (atof (substr txt 1 p)) (expt 10.0 (atoi (vl-string-left-trim "+" (substr txt (+ p 2))))))
    (atof txt)))

;; Texto de un número con toda su precisión y sin ceros de más
(defun orto:num (x / s)
  (setq s (rtos x 2 10))
  (if (vl-string-search "." s)
    (setq s (vl-string-right-trim "." (vl-string-right-trim "0" s))))
  (cond ((= (substr s 1 1) ".") (setq s (strcat "0" s)))
        ((= (substr s 1 2) "-.") (setq s (strcat "-0" (substr s 2)))))
  (if (= s "-0") "0" s))

;; Parte un texto en una lista por un separador
(defun orto:partir (txt sep / p r)
  (while (setq p (vl-string-search sep txt))
    (setq r (cons (substr txt 1 p) r)
          txt (substr txt (+ p 1 (strlen sep)))))
  (reverse (cons txt r)))

;; Une una lista de textos con un separador
(defun orto:unir (l sep / r)
  (foreach x l (setq r (if r (strcat r sep x) x)))
  (if r r ""))

;; Entre comillas (línea de comandos de Windows)
(defun orto:q (s) (strcat "\"" s "\""))

;; Carpeta con "\" al final
(defun orto:barra (d) (if (wcmatch d "*\\") d (strcat d "\\")))

;; ¿Ruta completa? (C:\... o \\servidor\...)
(defun orto:absoluta-p (r) (or (wcmatch r "\\\\*") (wcmatch r "?:*")))

;;; ---------------------------------------------------------------------
;;; Geometría de la imagen
;;;  ins = esquina inferior izquierda; u, v = vector de UN píxel a lo
;;;  ancho y hacia arriba (grupos 10, 11 y 12 de la entidad IMAGE).
;;;  Coordenadas de píxel (a b): a = columnas desde la izquierda,
;;;  b = filas desde ABAJO; (0 0) es la esquina inferior izquierda.
;;; ---------------------------------------------------------------------
(defun orto:pixel (p ins u v / dx dy det)
  (setq dx (- (car p) (car ins)) dy (- (cadr p) (cadr ins))
        det (- (* (car u) (cadr v)) (* (cadr u) (car v))))
  (list (/ (- (* dx (cadr v)) (* dy (car v))) det)
        (/ (- (* (car u) dy) (* (cadr u) dx)) det)))

(defun orto:punto (ab ins u v)
  (list (+ (car ins) (* (car ab) (car u)) (* (cadr ab) (car v)))
        (+ (cadr ins) (* (car ab) (cadr u)) (* (cadr ab) (cadr v)))))

(defun orto:piso (x / f) (setq f (fix x)) (if (and (< x 0) (/= x f)) (1- f) f))
(defun orto:techo (x / f) (setq f (fix x)) (if (and (> x 0) (/= x f)) (1+ f) f))

;; Corta un polígono con la recta eje = lim; se queda con el lado donde
;; lado * (coordenada - lim) >= 0  (eje 0 = x, 1 = y)
(defun orto:corte (pts eje lim lado / r ant ent sal d q)
  (setq ant (last pts))
  (foreach p pts
    (setq ent (>= (* lado (- (nth eje ant) lim)) 0)
          sal (>= (* lado (- (nth eje p) lim)) 0))
    (if (/= ent sal)
      (setq d (/ (- lim (nth eje ant)) (- (nth eje p) (nth eje ant)))
            q (if (= eje 0)
                (list lim (+ (cadr ant) (* d (- (cadr p) (cadr ant)))))
                (list (+ (car ant) (* d (- (car p) (car ant)))) lim))
            r (cons q r)))
    (if sal (setq r (cons p r)))
    (setq ant p))
  (reverse r))

;; Polígono recortado al rectángulo [x0,x1] x [y0,y1]
(defun orto:recortar-rect (pts x0 y0 x1 y1)
  (foreach c (list (list 0 x0 1) (list 0 x1 -1) (list 1 y0 1) (list 1 y1 -1))
    (if pts (setq pts (orto:corte pts (car c) (cadr c) (caddr c)))))
  pts)

;; Quita puntos repetidos seguidos (y el último si repite al primero)
(defun orto:limpiar (pts tol / r)
  (foreach p pts
    (if (not (and r (< (distance p (car r)) tol))) (setq r (cons p r))))
  (if (and (cdr r) (< (distance (car r) (last r)) tol)) (setq r (cdr r)))
  (reverse r))

;; Ventana de píxeles que cubre el polígono (puntos del dibujo) dentro de
;; una imagen de w x h píxeles:
;;   (columna fila ancho alto filas-abajo poligono-local)
;; columna, fila: esquina superior izquierda (como -srcwin de GDAL);
;; filas-abajo: filas de la imagen que quedan debajo de la ventana;
;; poligono-local: el polígono recortado a la imagen, en píxeles de la
;; ventana (origen en su esquina inferior izquierda, y hacia arriba).
;; nil si el polígono no toca la imagen.
(defun orto:ventana (pts ins u v w h / ab as bs c0 c1 b0 b1)
  (setq ab (orto:limpiar
             (orto:recortar-rect (mapcar '(lambda (p) (orto:pixel p ins u v)) pts) 0 0 w h)
             1e-9))
  (if (> (length ab) 2)
    (progn
      (setq as (mapcar 'car ab) bs (mapcar 'cadr ab)
            c0 (max 0 (orto:piso (+ (apply 'min as) 1e-6)))
            c1 (min w (orto:techo (- (apply 'max as) 1e-6)))
            b0 (max 0 (orto:piso (+ (apply 'min bs) 1e-6)))
            b1 (min h (orto:techo (- (apply 'max bs) 1e-6))))
      (if (and (> c1 c0) (> b1 b0))
        (list c0 (- h b1) (- c1 c0) (- b1 b0) b0
              (mapcar '(lambda (p) (list (- (car p) c0) (- (cadr p) b0))) ab))))))

;; ¿Imagen sin giro ni espejo? (para guardar la georreferencia dentro)
(defun orto:norte-p (u v / tol)
  (setq tol (* 1e-9 (+ (abs (car u)) (abs (cadr v)))))
  (and (> (car u) 0) (> (cadr v) 0) (<= (abs (cadr u)) tol) (<= (abs (car v)) tol)))

;; Esquinas para -a_ullr de GDAL: (izquierda arriba derecha abajo)
(defun orto:ullr (ins u v xs ys)
  (list (car ins) (+ (cadr ins) (* ys (cadr v))) (+ (car ins) (* xs (car u))) (cadr ins)))

;; Archivo de mundo (A D B E C F); C, F = centro del píxel superior izquierdo
(defun orto:mundo (ins u v ys / c)
  (setq c (orto:punto (list 0.5 (- ys 0.5)) ins u v))
  (list (car u) (cadr u) (- (car v)) (- (cadr v)) (car c) (cadr c)))

;; Colocación (ins u v) de una imagen de h filas a partir de su esquina
;; superior izquierda (x y), el vector de una columna (a d) y el de una
;; fila hacia abajo (b e)
(defun orto:colocacion (x y a d b e h)
  (list (list (+ x (* h b)) (+ y (* h e))) (list a d) (list (- b) (- e))))

;; ... desde un archivo de mundo (A D B E C F)
(defun orto:desde-mundo (m h / a d b e)
  (setq a (nth 0 m) d (nth 1 m) b (nth 2 m) e (nth 3 m))
  (orto:colocacion (- (nth 4 m) (/ a 2.0) (/ b 2.0)) (- (nth 5 m) (/ d 2.0) (/ e 2.0)) a d b e h))

;; ... desde el GeoTransform de GDAL (x0 a b y0 d e)
(defun orto:desde-gt (gt h)
  (orto:colocacion (nth 0 gt) (nth 3 gt) (nth 1 gt) (nth 4 gt) (nth 2 gt) (nth 5 gt) h))

;; Archivos de mundo posibles de una imagen (.j2w .jp2w .wld, .tfw .tifw...)
(defun orto:mundos (ruta / ext base)
  (if (setq ext (vl-filename-extension ruta))
    (progn
      (setq ext (strcase ext T)
            base (substr ruta 1 (- (strlen ruta) (strlen ext))))
      (list (strcat base (substr ext 1 2) (substr ext (strlen ext)) "w")
            (strcat base ext "w")
            (strcat base ".wld")))))

;; Números de un archivo de mundo -> (A D B E C F) o nil
(defun orto:mundo-de-lineas (lineas / r)
  (foreach x lineas
    (if (/= (setq x (vl-string-trim " \t\r" x)) "") (setq r (cons (orto:numero x) r))))
  (setq r (reverse r))
  (if (and (>= (length r) 6)
           (/= 0.0 (- (* (nth 0 r) (nth 3 r)) (* (nth 1 r) (nth 2 r)))))
    (list (nth 0 r) (nth 1 r) (nth 2 r) (nth 3 r) (nth 4 r) (nth 5 r))))

;;; ---------------------------------------------------------------------
;;; Lo que dice gdalinfo (texto) -> (ancho alto bandas alfa tipo gt driver)
;;;  bandas: bandas de datos (sin la de transparencia); alfa: T si la
;;;  última es transparencia; gt: GeoTransform o nil (sin georreferencia);
;;;  driver: el de GDAL que la lee ("JP2OpenJPEG", "JP2ECW", "GTiff"...)
;;; ---------------------------------------------------------------------
(defun orto:valor (l clave / i)
  (if (setq i (vl-string-search clave l))
    (car (orto:partir (car (orto:partir (substr l (+ i 1 (strlen clave))) ",")) " "))))

(defun orto:entre-parentesis (l / i j)
  (setq i (vl-string-search "(" l) j (vl-string-search ")" l))
  (if (and i j (> j i))
    (mapcar 'orto:numero (orto:partir (substr l (+ i 2) (- j i 1)) ","))))

(defun orto:info-de-lineas (lineas / l w h n ci tipo org px gt sz drv)
  (while lineas
    (setq l (car lineas) lineas (cdr lineas))
    (cond
      ((wcmatch l "Driver: *") (setq drv (car (orto:partir (substr l 9) "/"))))
      ((wcmatch l "Size is *")
       (setq sz (orto:partir (substr l 9) ",")
             w (atoi (vl-string-trim " " (car sz))) h (atoi (vl-string-trim " " (cadr sz)))))
      ((wcmatch l "Origin = (*") (setq org (orto:entre-parentesis l)))
      ((wcmatch l "Pixel Size = (*") (setq px (orto:entre-parentesis l)))
      ((and (wcmatch l "GeoTransform =*") (cadr lineas))
       (setq gt (append (mapcar 'orto:numero (orto:partir (car lineas) ","))
                        (mapcar 'orto:numero (orto:partir (cadr lineas) ",")))
             lineas (cddr lineas)))
      ((wcmatch l "Band #*")
       (setq n (if n (1+ n) 1) ci (orto:valor l "ColorInterp="))
       (if (null tipo) (setq tipo (orto:valor l "Type="))))))
  (if (and org px (null gt))
    (setq gt (list (car org) (car px) 0.0 (cadr org) 0.0 (cadr px))))
  (if (and w h n (> w 0) (> h 0))
    (list w h (if (= ci "Alpha") (1- n) n) (= ci "Alpha") (if tipo tipo "?")
          (if (= (length gt) 6) gt) drv)))

;;; ---------------------------------------------------------------------
;;; Líneas de comandos de GDAL
;;; ---------------------------------------------------------------------

;; Opciones del archivo final (paso 3). La banda bandas+1 es la
;; transparencia que deja gdalwarp; ullr = esquinas si no está girada.
(defun orto:opciones (ext bandas comprimir ullr / al bs r)
  (setq al (itoa (1+ bandas))
        bs (if (>= bandas 3) '("-b" "1" "-b" "2" "-b" "3") '("-b" "1"))
        r (cond
            ((= ext ".tif")
             (append '("-of" "GTiff" "-co" "COMPRESS=LZW" "-co" "BIGTIFF=NO"   ; AutoCAD no lee BigTIFF
                       "--config" "GDAL_TIFF_INTERNAL_MASK" "YES")
                     (if (null ullr) '("-co" "PROFILE=BASELINE"))
                     bs (list "-mask" al)))
            ((= ext ".jp2")
             (append '("-of" "JP2OpenJPEG")
                     (if comprimir '("-co" "QUALITY=20" "-co" "REVERSIBLE=NO")
                                   '("-co" "QUALITY=100" "-co" "REVERSIBLE=YES"))
                     (if (null ullr) '("-co" "GMLJP2=NO" "-co" "GeoJP2=NO"))
                     bs))
            ((= ext ".png") (append '("-of" "PNG") bs (list "-b" al)))
            (T (append '("-of" "JPEG" "-co" "QUALITY=95") bs))))
  (if ullr (append r (cons "-a_ullr" (mapcar 'orto:num ullr))) r))

;; Línea para cmd.exe que recorta en 3 pasos:
;;  1) ventana de píxeles exacta (VRT: no copia nada, sólo la apunta)
;;  2) el polígono como máscara (fuera = transparente), píxel por píxel
;;  3) el archivo final con las opciones del formato
;; La ventana dice qué paso va (sin acentos ni signos que cmd o bash lean
;; distinto); el avance de GDAL va de 0 a 100 en cada paso. En la bitácora
;; queda "[Paso N de 3]" y la hora (time /t) antes de lo que diga GDAL.
;; El VRT del paso 2 va en bloques de 1024 x 1024: menos lecturas (y más
;; grandes) de la ortofoto, que con ECW cuestan cada una.
;; bin: carpeta de GDAL; env: o4w_env.bat o nil; tmp: carpeta temporal
(defun orto:paso (n texto bitacora)
  (strcat ">>" (orto:q bitacora) " echo [Paso " (itoa n) " de 3] && >>" (orto:q bitacora) " time /t && "
          "echo Paso " (itoa n) " de 3: " texto " && "))

(defun orto:linea-recorte (bin env src tmp ventana opciones salida bitacora / cfg xs ys p1 p2)
  (setq cfg '("--config" "GDAL_NUM_THREADS" "ALL_CPUS" "--config" "GDAL_PAM_ENABLED" "NO")
        xs (itoa (nth 2 ventana)) ys (itoa (nth 3 ventana))
        p1 (orto:q (strcat tmp "paso1.vrt")) p2 (orto:q (strcat tmp "paso2.vrt")))
  (strcat
    "title MemoPRO - recortando la ortofoto, no cierre esta ventana & "
    (if env (strcat "call " (orto:q env) " >nul 2>&1 & ") "")
    (orto:paso 1 "la ventana de la ortofoto" bitacora)
    (orto:q (strcat bin "gdal_translate.exe")) " "
    (orto:unir (append cfg (list "-of" "VRT" "-srcwin" (itoa (nth 0 ventana)) (itoa (nth 1 ventana)) xs ys
                                 "-a_ullr" "0" ys xs "0" (orto:q src) p1)) " ")
    " 2>>" (orto:q bitacora) " && "
    (orto:paso 2 "el poligono" bitacora)
    (orto:q (strcat bin "gdalwarp.exe")) " "
    (orto:unir (append cfg (list "-overwrite" "-of" "VRT" "-co" "BLOCKXSIZE=1024" "-co" "BLOCKYSIZE=1024"
                                 "-r" "near" "-te" "0" "0" xs ys "-ts" xs ys
                                 "-cutline" (orto:q (strcat tmp "poligono.csv"))
                                 "-wo" "CUTLINE_ALL_TOUCHED=TRUE" "-dstalpha" p1 p2)) " ")
    " 2>>" (orto:q bitacora) " && "
    (orto:paso 3 "leer la ortofoto y guardar el recorte. Puede tardar, el avance va de 0 a 100. Ctrl+C lo detiene." bitacora)
    (orto:q (strcat bin "gdal_translate.exe")) " "
    (orto:unir (append cfg opciones (list p2 (orto:q salida))) " ")
    " 2>>" (orto:q bitacora)))

(defun orto:linea-info (bin env src salida)
  (strcat (if env (strcat "call " (orto:q env) " >nul 2>&1 & ") "")
          (orto:q (strcat bin "gdalinfo.exe")) " --config GDAL_PAM_ENABLED NO -nomd -norat -noct -nofl "
          (orto:q src) " >" (orto:q salida) " 2>&1"))

;; La bitácora de GDAL -> (paso detenido errores avisos horas)
;;  paso: el último que empezó (1 a 3) o nil; detenido: T si dice ^C
;;  (Ctrl+C o se cerró la ventana); errores y avisos: líneas de los ERROR y
;;  Warning de GDAL, sin el aviso del SRS del polígono, que es normal (el
;;  polígono va en píxeles de la ventana); horas: ((1 . "10:02 a. m.") ...)
(defun orto:bitacora (lineas / s h hora paso det err avi horas modo)
  (foreach l lineas
    (setq s (vl-string-trim " \t" l) h hora hora nil)
    (cond
      ((= s "") (setq hora h))
      ((wcmatch s "`[Paso # de 3`]*") (setq paso (atoi (substr s 7)) hora T modo nil))
      ((and h (wcmatch s "#*:##*")) (setq horas (cons (cons paso s) horas)))
      ((wcmatch s "`^C*") (setq det T modo nil))
      ((wcmatch s "ERROR*") (setq err (cons s err) modo 'ERR))
      ((wcmatch s "Warning*")
       (if (wcmatch s "*cutline features*") (setq modo 'NADA) (setq avi (cons s avi) modo 'AVI)))
      ((= modo 'ERR) (setq err (cons s err)))
      ((= modo 'NADA) nil)
      (T (setq avi (cons s avi)))))
  (list paso det (reverse err) (reverse avi) (reverse horas)))

;; "45 segundos", "12 minutos", "3 h 20 min"
(defun orto:tiempo (seg / n)
  (cond ((< seg 89.5) (setq n (fix (+ seg 0.5))) (strcat (itoa n) (if (= n 1) " segundo" " segundos")))
        ((< seg 5370) (strcat (itoa (fix (+ (/ seg 60.0) 0.5))) " minutos"))
        (T (setq n (fix (+ (/ seg 60.0) 0.5))) (strcat (itoa (/ n 60)) " h " (itoa (rem n 60)) " min"))))

;; Qué pasó cuando el recorte no se hizo. res: lo de orto:bitacora;
;; seg: lo que se esperó; rc: lo que devolvió la ventana (Ctrl+C: 0xC000013A)
(defun orto:informe-fallo (res seg rc / paso det err avi horas x)
  (setq paso (nth 0 res) det (or (nth 1 res) (equal rc -1073741510)) err (nth 2 res) avi (nth 3 res)
        horas (nth 4 res))
  (strcat
    "\nNo se pudo hacer el recorte"
    (if det ": se detuvo con Ctrl+C o al cerrar la ventana de GDAL" "")
    (if paso
      (strcat (if det ", en el paso " ": GDAL se detuvo en el paso ") (itoa paso) " de 3 ("
              (nth (1- paso) '("la ventana de la ortofoto" "el polígono" "leer la ortofoto y guardar el recorte")) ")")
      "")
    (if (>= seg 1.5) (strcat ", después de " (orto:tiempo seg)) "")
    "."
    (if horas
      (progn
        (setq x (orto:unir (mapcar '(lambda (h) (strcat "el paso " (itoa (car h)) " a las " (cdr h))) horas) ", "))
        (strcat "\n  Empezó " x (if (wcmatch x "*`.") "" ".")))   ; "p. m." ya lleva punto
      "")
    (cond
      (err (strcat "\n  GDAL dice:" (apply 'strcat (mapcar '(lambda (x) (strcat "\n    " x)) err))))
      ((and avi (not det)) (strcat "\n  GDAL avisó:" (apply 'strcat (mapcar '(lambda (x) (strcat "\n    " x)) avi))))
      (T ""))))

;; Polígono para el -cutline (CSV con WKT, en píxeles de la ventana)
(defun orto:csv (loc)
  (list "id,WKT"
        (strcat "1,\"POLYGON (("
                (orto:unir (mapcar '(lambda (p) (strcat (orto:num (car p)) " " (orto:num (cadr p))))
                                   (append loc (list (car loc))))
                           ",")
                "))\"")))

;;; ---------------------------------------------------------------------
;;; Archivos (FileSystemObject: rutas de red y archivos de varios GB)
;;; ---------------------------------------------------------------------
(defun orto:verdad (r) (or (eq r :vlax-true) (eq r T) (equal r -1)))

(defun orto:fso-llamar (metodo args / fso r)
  (if (setq fso (vl-catch-all-apply 'vlax-create-object (list "Scripting.FileSystemObject")))
    (if (vl-catch-all-error-p fso)
      (setq fso nil)
      (progn
        (setq r (vl-catch-all-apply 'vlax-invoke (append (list fso metodo) args)))
        (vlax-release-object fso))))
  (cond ((null fso) 'SIN-FSO)
        ((vl-catch-all-error-p r) nil)
        (T r)))

(defun orto:existe (ruta / r f)
  (if (and (= (type ruta) 'STR) (/= ruta ""))
    (if (eq (setq r (orto:fso-llamar 'FileExists (list ruta))) 'SIN-FSO)
      (cond ((findfile ruta) T)
            ((setq f (open ruta "r")) (close f) T))
      (orto:verdad r))))

(defun orto:carpeta-existe (ruta / r)
  (if (and (= (type ruta) 'STR) (/= ruta ""))
    (if (eq (setq r (orto:fso-llamar 'FolderExists (list ruta))) 'SIN-FSO)
      (and (vl-file-directory-p ruta) T)
      (orto:verdad r))))

(defun orto:hay-fso () (not (eq (orto:fso-llamar 'GetTempName nil) 'SIN-FSO)))

;; Borra un archivo; T si ya no existe
(defun orto:borrar (ruta)
  (if (orto:existe ruta)
    (if (eq (orto:fso-llamar 'DeleteFile (list ruta :vlax-true)) 'SIN-FSO)
      (vl-file-delete ruta)))
  (not (orto:existe ruta)))

(defun orto:normalizar (ruta / r)
  (setq r (orto:fso-llamar 'GetAbsolutePathName (list ruta)))
  (if (= (type r) 'STR) r ruta))

;; ¿Es el mismo archivo? (sin distinguir mayúsculas ni / de \)
(defun orto:misma-ruta-p (a b)
  (and a b
       (= (strcase (vl-string-translate "/" "\\" (orto:normalizar a)))
          (strcase (vl-string-translate "/" "\\" (orto:normalizar b))))))

(defun orto:megas (ruta / fso f n)
  (setq n (vl-catch-all-apply
            '(lambda ()
               (setq fso (vlax-create-object "Scripting.FileSystemObject")
                     f (vlax-invoke fso 'GetFile ruta))
               (vlax-get f 'Size))
            nil))
  (if (= (type f) 'VLA-OBJECT) (vlax-release-object f))
  (if (= (type fso) 'VLA-OBJECT) (vlax-release-object fso))
  (if (numberp n) (strcat (rtos (/ n 1048576.0) 2 1) " MB") "? MB"))

(defun orto:leer-lineas (ruta / f x r)
  (if (and (orto:existe ruta) (setq f (open ruta "r")))
    (progn (while (setq x (read-line f)) (setq r (cons x r))) (close f)))
  (reverse r))

(defun orto:escribir-lineas (ruta lineas / f)
  (if (setq f (open ruta "w"))
    (progn (foreach x lineas (write-line x f)) (close f) T)))

(defun orto:temp (/ d)
  (setq d (strcat (orto:barra (getvar "TEMPPREFIX")) "MemoPRO_orto\\"))
  (vl-mkdir d)
  d)

;; Carpetas donde el usuario ubicó antes una ortofoto (MEMO_ORTO_OTRAS, con ;)
(defun orto:otras-carpetas ()
  (vl-remove-if '(lambda (x) (= x "")) (orto:partir (cond ((getenv "MEMO_ORTO_OTRAS")) ("")) ";")))

;; Recuerda una carpeta (la pone primero; guarda hasta 5)
(defun orto:recordar-carpeta (d / l r)
  (setq d (orto:barra d)
        l (cons d (vl-remove-if '(lambda (x) (= (strcase x) (strcase d))) (orto:otras-carpetas))))
  (repeat (min 5 (length l)) (setq r (cons (car l) r) l (cdr l)))
  (setenv "MEMO_ORTO_OTRAS" (orto:unir (reverse r) ";")))

;; \\servidor\recurso de una ruta de red, o nil
(defun orto:recurso-red (ruta / p)
  (if (and (wcmatch ruta "\\\\*") (setq p (vl-string-search "\\" ruta 2)))
    (substr ruta 1 (cond ((vl-string-search "\\" ruta (1+ p))) ((strlen ruta))))))

;; \recurso\carpetas... de una ruta \\servidor\recurso\carpetas..., o nil
(defun orto:sin-servidor (ruta / p)
  (if (and (= (type ruta) 'STR) (wcmatch ruta "\\\\*") (setq p (vl-string-search "\\" ruta 2)))
    (substr ruta (1+ p))))

;; ¿La ruta b empieza con la carpeta a? (sin distinguir mayúsculas)
(defun orto:prefijo-p (a b)
  (and (<= (strlen a) (strlen b))
       (= (strcase a) (strcase (substr b 1 (strlen a))))
       (member (substr b (1+ (strlen a)) 1) '("" "\\"))
       T))

;; Unidades de red mapeadas: lista de (letra \recurso\carpeta...)
(defun orto:unidades (/ fso s r)
  (vl-catch-all-apply
    '(lambda ()
       (setq fso (vlax-create-object "Scripting.FileSystemObject"))
       (vlax-for d (vlax-get fso 'Drives)
         (if (and (= (vlax-get d 'DriveType) 3)
                  (= (type (setq s (vlax-get d 'ShareName))) 'STR)
                  (setq s (orto:sin-servidor (vl-string-right-trim "\\" s))))
           (setq r (cons (list (vlax-get d 'DriveLetter) s) r)))))
    nil)
  (if (= (type fso) 'VLA-OBJECT) (vlax-release-object fso))
  (reverse r))

;; La misma ruta de red por las unidades mapeadas que llevan al mismo recurso
;; o a una de sus carpetas (aunque la unidad use el nombre del servidor y la
;; ruta su IP): \\10.10.3.170\Datos\A\x.jp2 con P: = \\SERVIDOR\Datos -> P:\A\x.jp2
(defun orto:por-unidades (ruta unidades / resto)
  (if (setq resto (orto:sin-servidor ruta))
    (mapcar '(lambda (u) (strcat (car u) ":" (substr resto (1+ (strlen (cadr u))))))
            (vl-remove-if-not '(lambda (u) (orto:prefijo-p (cadr u) resto)) unidades))))

;; Carpetas de búsqueda del proyecto del dibujo (PROJECTNAME), donde AutoCAD
;; también busca las imágenes
(defun orto:carpetas-proyecto (/ p r)
  (if (and (= (type (setq p (getvar "PROJECTNAME"))) 'STR) (/= p ""))
    (progn
      (setq r (vl-catch-all-apply
                '(lambda ()
                   (vl-registry-read
                     (strcat "HKEY_CURRENT_USER\\" (vlax-product-key) "\\Profiles\\" (getvar "CPROFILE")
                             "\\Project Settings\\" p)
                     "RefSearchPath"))
                nil))
      (if (= (type r) 'STR)
        (mapcar 'orto:barra (vl-remove-if '(lambda (x) (= x "")) (orto:partir r ";")))))))

;; Rutas donde AutoCAD dice que encontró la imagen (si las da y no son la guardada)
(defun orto:rutas-autocad (img def guardada / r)
  (foreach x (list (vl-catch-all-apply 'getpropertyvalue (list def "ActiveFileName"))
                   (vl-catch-all-apply 'vla-get-ImageFile (list (vlax-ename->vla-object img))))
    (if (and (= (type x) 'STR) (/= x "") (not (orto:misma-ruta-p x guardada))
             (not (vl-some '(lambda (y) (orto:misma-ruta-p x y)) r)))
      (setq r (cons x r))))
  (reverse r))

;; Dónde buscar, en orden, el archivo de una imagen guardada con esa ruta,
;; antes de probar la ruta guardada misma (que puede tardar)
(defun orto:candidatos (guardada autocad dwg recordadas proyecto unidades / nom)
  (setq nom (strcat (vl-filename-base guardada) (cond ((vl-filename-extension guardada)) (""))))
  (append autocad
          (if (not (orto:absoluta-p guardada)) (list (orto:normalizar (strcat dwg guardada))))
          (mapcar '(lambda (d) (strcat d nom)) (cons dwg (append recordadas proyecto)))
          (orto:por-unidades guardada unidades)))

;; ¿La ruta es de red (\\servidor\... o una unidad mapeada)? Si la red no
;; responde, Windows tarda en decir que no existe.
(defun orto:de-red-p (ruta unidades)
  (and (or (orto:sin-servidor ruta)
           (and (wcmatch ruta "?:*")
                (member (strcase (substr ruta 1 1)) (mapcar '(lambda (u) (strcase (car u))) unidades))))
       T))

;; Archivo real de la imagen img del dibujo, o nil. Una ruta guardada local se
;; prueba primero; luego lo rápido (orto:candidatos y las rutas de búsqueda) y
;; al final la ruta guardada de red. Si no aparece, dice por qué, la pide y
;; recuerda su carpeta.
(defun orto:ruta-imagen (img / def guardada dwg nom ext r t0 seg red unidades lejos)
  (setq def (cdr (assoc 340 (entget img)))
        guardada (cdr (assoc 1 (entget def)))
        dwg (getvar "DWGPREFIX")
        ext (cond ((vl-filename-extension guardada)) (""))
        nom (strcat (vl-filename-base guardada) ext)
        seg 0.0
        unidades (orto:unidades)
        lejos (orto:de-red-p guardada unidades))
  (if (and (orto:absoluta-p guardada) (not lejos) (orto:existe guardada)) (setq r guardada))
  (if (null r)
    (setq r (vl-some '(lambda (c) (if (orto:existe c) c))
                     (orto:candidatos guardada (orto:rutas-autocad img def guardada) dwg (orto:otras-carpetas)
                                      (orto:carpetas-proyecto) unidades))))
  (if (null r) (setq r (findfile nom)))
  (if (and (null r) lejos)
    (progn
      (setq t0 (getvar "DATE"))
      (if (orto:existe guardada) (setq r guardada))
      (setq seg (* 86400.0 (- (getvar "DATE") t0)))))
  (cond
    (r
     (if (not (orto:misma-ruta-p r guardada)) (princ (strcat "\nSe usa el archivo en: " r)))
     r)
    (T
     (princ (strcat "\nNo se encuentra el archivo de la imagen:\n  " guardada))
     (setq red (orto:recurso-red guardada))
     (cond
       ((> seg 5.0)
        (princ (strcat "\n  " (if red (strcat "La carpeta de red " red) "Esa ruta") " no respondió (se esperó "
                       (rtos seg 2 0) " s): desde este equipo no se llega a ella.")))
       ((not (orto:absoluta-p guardada)))
       ((and red (not (orto:carpeta-existe (strcat red "\\"))))
        (princ (strcat "\n  No se puede entrar a " red " (¿falta conectarse o iniciar sesión en esa carpeta de red?).")))
       ((not (orto:carpeta-existe (vl-filename-directory guardada)))
        (princ (strcat "\n  No existe la carpeta " (vl-filename-directory guardada))))
       (T (princ "\n  La carpeta existe, pero el archivo no está ahí (¿lo movieron o le cambiaron el nombre?).")))
     (princ (if (= 1 (cdr (assoc 280 (entget def))))
              (strcat "\n  AutoCAD sí tiene la imagen cargada: en la paleta Referencias externas (comando"
                      " _EXTERNALREFERENCES), la columna \"Encontrado en\" dice de dónde la toma.")
              "\n  AutoCAD tampoco la tiene cargada."))
     (if (not (orto:hay-fso))
       (princ "\n  (Windows no deja usar el FileSystemObject; se revisó con findfile y open.)"))
     (princ "\n  Indique dónde está (en la red o una copia en su equipo); la carpeta se recordará.")
     (if (setq r (getfiled (strcat "¿Dónde está " nom "?")
                           (strcat (cond ((car (orto:otras-carpetas))) (dwg)) nom)
                           (if (= ext "") "*" (substr ext 2)) 0))
       (progn (orto:recordar-carpeta (vl-filename-directory r)) r)))))

;; ¿Otra imagen? AutoCAD puede ver un JP2 a menor resolución (w x h) que GDAL
;; (gw x gh), pero con la misma proporción salvo el redondeo de un píxel
(defun orto:otra-imagen-p (w h gw gh)
  (> (abs (- (* (float w) gh) (* (float h) gw))) (+ gw gh)))

;;; ---------------------------------------------------------------------
;;; GDAL (viene con QGIS u OSGeo4W)
;;; ---------------------------------------------------------------------
(defun orto:gdal-ok (d)
  (if (and (= (type d) 'STR) (/= d "")
           (orto:existe (strcat (orto:barra d) "gdal_translate.exe"))
           (orto:existe (strcat (orto:barra d) "gdalwarp.exe")))
    (orto:barra d)))

;; Carpeta bin de GDAL (con "\" al final) o nil. Se recuerda en MEMO_GDAL_BIN.
;; para: texto ("recortar"...) si se pide al usuario cuando no aparece; nil no pide.
(defun orto:gdal (para / r v x)
  (cond
    ((setq r (orto:gdal-ok (getenv "MEMO_GDAL_BIN"))))
    ((and (setq v (getenv "CTRL_GDAL_TRANSLATE"))
          (setq r (orto:gdal-ok (vl-filename-directory v)))))
    (T
     (foreach d '("C:\\OSGeo4W\\bin" "C:\\OSGeo4W64\\bin")
       (if (null r) (setq r (orto:gdal-ok d))))
     (foreach base (list (getenv "ProgramFiles") (getenv "ProgramW6432") "C:\\Program Files"
                         (getenv "ProgramFiles(x86)") "C:\\Program Files (x86)")
       (if (and (null r) (= (type base) 'STR))
         (foreach q (vl-sort (vl-directory-files base "QGIS*" -1) '>)
           (if (null r) (setq r (orto:gdal-ok (strcat (orto:barra base) q "\\bin")))))))
     (if (and (null r) (setq x (getenv "PATH")))
       (foreach d (orto:partir x ";")
         (if (null r) (setq r (orto:gdal-ok (vl-string-trim " \"" d))))))
     (if (and (null r) para)
       (progn
         (princ (strcat "\nPara " para " se necesita GDAL, que viene gratis con QGIS (qgis.org) u OSGeo4W."))
         (if (setq x (getfiled "Ubique gdal_translate.exe (carpeta bin de QGIS u OSGeo4W)"
                               "C:\\Program Files\\" "exe" 0))
           (if (null (setq r (orto:gdal-ok (vl-filename-directory x))))
             (princ "\nEn esa carpeta no están gdal_translate.exe y gdalwarp.exe.")))))
     (if r (setenv "MEMO_GDAL_BIN" r))
     r)))

;;; ---------------------------------------------------------------------
;;; Bloques (teselas) de un JP2, leídos del encabezado con PowerShell
;;; (AutoLISP no lee archivos binarios). Escribe en salida una línea:
;;; "ancho alto tesela-ancho tesela-alto bytes", o "ERROR ...".
;;; ---------------------------------------------------------------------
(setq orto:*ps-jp2*
  '("param([string]$ruta, [string]$salida)"
    "try {"
    "  $f = [System.IO.File]::Open($ruta, 'Open', 'Read', 'ReadWrite')"
    "  $r = New-Object System.IO.BinaryReader($f)"
    "  $tam = $f.Length"
    "  function N($n) { $b = $r.ReadBytes($n); if ($b.Length -ne $n) { throw 'corto' }; $v = [double]0; foreach ($x in $b) { $v = $v * 256 + $x }; $v }"
    "  $cs = -1"
    "  if ((N 2) -eq 65359) { $cs = 0 } else {"
    "    $p = 0"
    "    while ($p + 8 -le $tam) {"
    "      $f.Position = $p; $lb = N 4; $tb = N 4; $h = 8"
    "      if ($lb -eq 1) { $lb = N 8; $h = 16 }"
    "      if ($tb -eq 1785737827) { $cs = $p + $h; break }"
    "      if ($lb -lt $h) { break }"
    "      $p = $p + $lb"
    "    }"
    "  }"
    "  if ($cs -lt 0) { throw 'no es JP2' }"
    "  $f.Position = $cs"
    "  if ((N 2) -ne 65359) { throw 'sin SOC' }"
    "  if ((N 2) -ne 65361) { throw 'sin SIZ' }"
    "  $null = N 4"
    "  $xs = N 4; $ys = N 4; $xo = N 4; $yo = N 4; $xt = N 4; $yt = N 4"
    "  $f.Close()"
    "  (($xs - $xo), ($ys - $yo), $xt, $yt, $tam) -join ' ' | Out-File -Encoding ascii $salida"
    "} catch { 'ERROR ' + $_.Exception.Message | Out-File -Encoding ascii $salida }"))

;; (ancho alto tesela-ancho tesela-alto bytes) del JP2, o nil si no se pudo leer
(defun orto:teselas (src / tmp ps sal l r)
  (setq tmp (orto:temp) ps (strcat tmp "jp2info.ps1") sal (strcat tmp "jp2info.txt"))
  (orto:borrar sal)
  (if (and (orto:escribir-lineas ps orto:*ps-jp2*)
           (orto:ejecutar (strcat "powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "
                                  (orto:q ps) " " (orto:q src) " " (orto:q sal))
                          0)
           (setq l (car (orto:leer-lineas sal)))
           (not (wcmatch l "ERROR*"))
           (= (length (setq r (mapcar 'orto:numero (vl-remove "" (orto:partir (vl-string-trim " \t" l) " "))))) 5)
           (> (nth 0 r) 0) (> (nth 1 r) 0) (> (nth 2 r) 0) (> (nth 3 r) 0))
    r))

(defun orto:gb (b)
  (if (>= b 1.0e9) (strcat (rtos (/ b 1073741824.0) 2 1) " GB") (strcat (rtos (/ b 1048576.0) 2 0) " MB")))

(defun orto:nucleos () (max 1 (atoi (cond ((getenv "NUMBER_OF_PROCESSORS")) ("1")))))

;; Lo que tarda más o menos el paso 3 (leer y guardar), cuando la ortofoto se
;; lee bien: un millón de píxeles por segundo en cada núcleo (JP2 sin pérdida)
(defun orto:segundos-recorte (xs ys) (/ (* (float xs) ys) (* 1.0e6 (orto:nucleos))))

;; "unos 25 minutos", "unas 17 horas", "unos 3 días"
(defun orto:duracion (seg / m)
  (setq m (/ seg 60.0))
  (cond ((< m 1.5) "un minuto")
        ((< m 90) (strcat "unos " (itoa (fix (+ m 0.5))) " minutos"))
        ((< m 2880) (strcat "unas " (itoa (fix (+ (/ m 60) 0.5))) " horas"))
        (T (strcat "unos " (itoa (fix (+ (/ m 1440) 0.5))) " días"))))

;; Antes de recortar un JP2 que GDAL lee con OpenJPEG: si está guardado en
;; un solo bloque o en bloques enormes, cada pedazo de 1024 x 1024 obliga a
;; recorrer casi todo el archivo (unos 200 MB por segundo, repartido en los
;; núcleos). Lo dice con el tiempo aproximado y pregunta.
;; T = recortar; LENTO = recortar aunque tarde; nil = el usuario no quiere esperar.
(defun orto:revisar-jp2 (src inf xs ys / tes tw th pzs bytes seg)
  (cond
    ((not (member (strcase (cond ((vl-filename-extension src)) ("")) T) '(".jp2" ".j2k" ".jpf" ".jpx" ".jph"))) T)
    ((/= (nth 6 inf) "JP2OpenJPEG") T)
    ((null (setq tes (orto:teselas src))) T)
    ((<= (* (setq tw (nth 2 tes)) (setq th (nth 3 tes))) 6.7e7) T)    ; bloques de hasta 8192 x 8192: bien
    (T
     (setq pzs (* (orto:techo (/ xs 1024.0)) (orto:techo (/ ys 1024.0)))
           bytes (* (nth 4 tes) (min 1.0 (/ (* tw th) (* (nth 0 tes) (nth 1 tes)))))
           seg (/ (* pzs (/ bytes 2.0e8)) (orto:nucleos)))
     (princ (strcat "\n\nATENCIÓN: esta ortofoto JP2 está guardada "
                    (if (and (>= tw (nth 0 tes)) (>= th (nth 1 tes)))
                      (strcat "en un solo bloque de " (orto:num (nth 0 tes)) " x " (orto:num (nth 1 tes)) " píxeles")
                      (strcat "en bloques muy grandes, de " (orto:num tw) " x " (orto:num th) " píxeles"))
                    ", y el GDAL de esta computadora la lee con OpenJPEG:"
                    "\n  para cada pedazo de 1024 x 1024 píxeles tiene que recorrer casi todo el archivo ("
                    (orto:gb (nth 4 tes)) ")."
                    "\n  El recorte tiene " (itoa pzs) " pedazos: puede tardar " (orto:duracion seg)
                    " o más, y mientras tanto la ventana de GDAL se queda en 0."
                    "\n  Para que tarde minutos, GDAL tiene que leer el JP2 con ECW: instale el soporte ECW"
                    "\n  (en el instalador de OSGeo4W, el paquete gdal-ecw, que es gratis). Una ortofoto en TIF"
                    "\n  o ECW, o un JP2 guardado en bloques chicos, también se recorta en minutos."))
     (initget "Si No")
     (if (= (getkword "\n¿Recortar de todos modos? [Si/No] <No>: ") "Si") 'LENTO))))

;;; ---------------------------------------------------------------------
;; o4w_env.bat (prepara GDAL_DATA, PROJ...) si existe junto a GDAL
(defun orto:env (bin / f)
  (if (orto:existe (setq f (strcat bin "o4w_env.bat"))) f))

;; Corre una línea con cmd.exe y espera a que termine. estilo: 0 oculta, 1 visible.
;; Devuelve el código de salida (0 = bien), T si terminó sin código conocido o
;; nil si Windows no dejó correrla.
(defun orto:ejecutar (linea estilo / wsh r fin)
  (setq wsh (vl-catch-all-apply 'vlax-create-object (list "WScript.Shell")))
  (cond
    ((and wsh (not (vl-catch-all-error-p wsh)))
     (setq r (vl-catch-all-apply 'vlax-invoke-method
               (list wsh 'Run (strcat "cmd.exe /s /c \"" linea "\"") estilo :vlax-true)))
     (vlax-release-object wsh)
     (cond ((vl-catch-all-error-p r) nil)
           ((= (type r) 'VARIANT) (if (numberp (setq r (vlax-variant-value r))) r T))
           ((numberp r) r)
           (T T)))
    ;; sin WScript.Shell: startapp (no espera) y una marca de fin con el resultado
    ((progn
       (setq fin (strcat (orto:temp) "fin.txt"))
       (orto:borrar fin)
       (startapp "cmd.exe" (strcat "/s /c \"" linea " && (>" (orto:q fin) " echo 0) || (>" (orto:q fin) " echo 1)\"")))
     (princ "\n  (Esperando a que termine; ESC deja de esperar.)")
     (while (not (orto:existe fin)) (command "_.DELAY" 250))
     (command "_.DELAY" 250)
     (if (= (vl-string-trim " " (cond ((car (orto:leer-lineas fin))) (""))) "0") 0 1))
    (T (princ "\nWindows no deja ejecutar programas desde AutoCAD.") nil)))

;; gdalinfo -> (ancho alto bandas alfa tipo gt driver) o nil (y muestra el error)
(defun orto:info (bin src / sal l r)
  (setq sal (strcat (orto:temp) "info.txt"))
  (orto:borrar sal)
  (orto:ejecutar (orto:linea-info bin (orto:env bin) src sal) 0)
  (setq l (orto:leer-lineas sal))
  (cond
    ((setq r (orto:info-de-lineas l)) r)
    (T
     (princ "\nGDAL no pudo leer la imagen:")
     (foreach x l (if (/= x "") (princ (strcat "\n  " x))))
     (if (null l) (princ "\n  (no respondió)"))
     nil)))

;;; ---------------------------------------------------------------------
;;; Dibujo
;;; ---------------------------------------------------------------------
(defun orto:cancelado-p (m)
  (or (null m) (= m "")
      (wcmatch (strcase m) "*CANCEL*,*QUIT*,*EXIT*,*BREAK*,*ABORT*,*SALIR*,*INTERRUMP*,*ABANDON*")))

;; Pide una imagen (IMAGE); repite si el clic cae en el vacío
(defun orto:elegir-imagen (msg / sel e r fin)
  (while (not (or r fin))
    (setvar "ERRNO" 0)
    (setq sel (entsel msg))
    (cond
      ((null sel)
       (if (= (getvar "ERRNO") 7) (princ "\n  No tocó ningún objeto; intente de nuevo.") (setq fin T)))
      ((= (cdr (assoc 0 (entget (setq e (car sel))))) "IMAGE") (setq r e))
      (T (princ "\n  Eso no es una imagen; intente de nuevo."))))
  r)

;; Puntos (WCS, 2D) de una polilínea (con arcos), círculo, elipse o spline
(defun orto:puntos-curva (e / obj fin i b k r p0)
  (setq obj (vlax-ename->vla-object e) fin (vlax-curve-getEndParam e))
  (if (wcmatch (cdr (assoc 0 (entget e))) "LWPOLYLINE,POLYLINE")
    (progn
      (setq i 0)
      (while (<= i (+ fin 1e-9))
        (setq r (cons (vlax-curve-getPointAtParam e i) r))
        (if (and (< i (- fin 1e-9))
                 (numberp (setq b (vl-catch-all-apply 'vla-GetBulge (list obj i))))
                 (> (abs b) 1e-9))
          (progn
            (setq k 1)
            (repeat 23
              (setq r (cons (vlax-curve-getPointAtParam e (+ i (/ k 24.0))) r) k (1+ k)))))
        (setq i (1+ i))))
    (progn
      (setq p0 (vlax-curve-getStartParam e) k 0)
      (repeat 128
        (setq r (cons (vlax-curve-getPointAtParam e (+ p0 (* k (/ (- fin p0) 128.0)))) r) k (1+ k)))))
  (orto:limpiar (mapcar '(lambda (p) (list (car p) (cadr p))) (reverse (vl-remove nil r))) 1e-9))

(defun orto:cerrada-p (e / p q)
  (or (eq (vl-catch-all-apply 'vlax-curve-isClosed (list e)) T)
      (and (setq p (vlax-curve-getStartPoint e)) (setq q (vlax-curve-getEndPoint e))
           (< (distance p q) 1e-9))))

(defun orto:a-wcs (pts)
  (mapcar '(lambda (q) (setq q (trans q 1 0)) (list (car q) (cadr q))) pts))

(defun orto:dibujar-puntos (/ p pts)
  (if (setq p (getpoint "\nPrimer punto del polígono: "))
    (progn
      (setq pts (list p))
      (while (progn (initget "Deshacer")
                    (setq p (getpoint (car pts) "\nSiguiente punto o [Deshacer] <terminar>: ")))
        (if (equal p "Deshacer")
          (if (cdr pts)
            (progn (setq pts (cdr pts)) (redraw)
                   (mapcar '(lambda (a b) (grdraw a b 1 1)) pts (cdr pts))))
          (progn (grdraw (car pts) p 1 1) (setq pts (cons p pts)))))
      (redraw)
      (orto:a-wcs (reverse pts)))))

(defun orto:rectangulo (/ a b)
  (if (and (setq a (getpoint "\nPrimera esquina: "))
           (setq b (getcorner a "\nEsquina opuesta: ")))
    (orto:a-wcs (list a (list (car b) (cadr a) (caddr a)) b (list (car a) (cadr b) (caddr a))))))

;; Polígono del recorte (WCS, 2D) o nil
(defun orto:pedir-poligono (/ sel e r fin)
  (while (not fin)
    (setvar "ERRNO" 0)
    (initget "Puntos Rectangulo")
    (setq sel (entsel "\nSeleccione la polilínea cerrada del recorte o [Puntos/Rectangulo] <Puntos>: "))
    (cond
      ((equal sel "Rectangulo") (setq r (orto:rectangulo) fin T))
      ((or (equal sel "Puntos") (and (null sel) (/= (getvar "ERRNO") 7)))
       (setq r (orto:dibujar-puntos) fin T))
      ((null sel) (princ "\n  No tocó ningún objeto; intente de nuevo."))
      ((wcmatch (cdr (assoc 0 (entget (setq e (car sel))))) "LWPOLYLINE,POLYLINE,CIRCLE,ELLIPSE,SPLINE")
       (setq r (orto:puntos-curva e) fin T)
       (if (not (orto:cerrada-p e))
         (princ "\n  Aviso: la polilínea no está cerrada; se cierra del último punto al primero.")))
      (T (princ "\n  Eso no es una polilínea, círculo, elipse ni spline; intente de nuevo."))))
  (if (> (length r) 2)
    r
    (progn (if r (princ "\n  El polígono necesita al menos 3 puntos.")) nil)))

;; Bloque (espacio) donde está una entidad
(defun orto:espacio-de (e)
  (vla-Item (vla-get-Blocks (vla-get-ActiveDocument (vlax-get-acad-object)))
            (cdr (assoc 2 (entget (cdr (assoc 330 (entget e))))))))

;; Coloca una IMAGE exacto: esquina inferior izquierda y vectores de píxel
(defun orto:colocar (e ins u v z / ed obj w h)
  (setq ed (entget e)
        ed (subst (list 10 (car ins) (cadr ins) z) (assoc 10 ed) ed)
        ed (subst (list 11 (car u) (cadr u) 0.0) (assoc 11 ed) ed)
        ed (subst (list 12 (car v) (cadr v) 0.0) (assoc 12 ed) ed))
  (entmod ed)
  (entupd e)
  (if (not (equal (cdr (assoc 11 (entget e))) (list (car u) (cadr u) 0.0) 1e-9))
    (progn   ; si no aceptó los vectores: por propiedades (sin sesgo)
      (setq obj (vlax-ename->vla-object e) ed (entget e)
            w (cadr (assoc 13 ed)) h (caddr (assoc 13 ed)))
      (vl-catch-all-apply
        '(lambda ()
           (vla-put-Rotation obj (angle '(0.0 0.0) u))
           (vla-put-ImageWidth obj (* w (distance '(0.0 0.0) u)))
           (vla-put-ImageHeight obj (* h (distance '(0.0 0.0) v)))
           (vla-put-Origin obj (vlax-3d-point (list (car ins) (cadr ins) z))))
        nil))))

;; Inserta un archivo de imagen en un espacio y lo coloca; ename o nil
(defun orto:insertar (esp ruta ins u v z / o)
  (setq o (vl-catch-all-apply 'vla-AddRaster
            (list esp ruta (vlax-3d-point (list (car ins) (cadr ins) z)) 1.0 0.0)))
  (if (vl-catch-all-error-p o)
    (progn (princ (strcat "\nAutoCAD no pudo insertar la imagen: " (vl-catch-all-error-message o))) nil)
    (progn (orto:colocar (vlax-vla-object->ename o) ins u v z) (vlax-vla-object->ename o))))

;; Orden de dibujo: e justo encima de ref, o al fondo si ref es nil
(defun orto:orden-dibujo (e ref / dic s r)
  (setq dic (vl-catch-all-apply 'vla-GetExtensionDictionary (list (orto:espacio-de e))))
  (if (not (vl-catch-all-error-p dic))
    (progn
      (setq s (vl-catch-all-apply 'vla-GetObject (list dic "ACAD_SORTENTS")))
      (if (vl-catch-all-error-p s)
        (setq s (vl-catch-all-apply 'vla-AddObject (list dic "ACAD_SORTENTS" "AcDbSortentsTable"))))
      (if (not (vl-catch-all-error-p s))
        (setq r (vl-catch-all-apply 'vlax-invoke
                  (if ref
                    (list s 'MoveAbove (list (vlax-ename->vla-object e)) (vlax-ename->vla-object ref))
                    (list s 'MoveToBottom (list (vlax-ename->vla-object e)))))))))
  (if (or (vl-catch-all-error-p dic) (vl-catch-all-error-p s) (vl-catch-all-error-p r))
    (if ref
      (vl-cmdf "_.DRAWORDER" e "" "_Above" ref "")
      (vl-cmdf "_.DRAWORDER" e "" "_Back"))))

;; Recorta la vista de la imagen al polígono (WCS)
(defun orto:clip (e pts / obj l arr r os)
  (setq obj (vlax-ename->vla-object e))
  (foreach p (append pts (list (car pts))) (setq l (cons (cadr p) (cons (car p) l))))
  (setq l (reverse l)
        arr (vlax-make-safearray vlax-vbDouble (cons 0 (1- (length l)))))
  (vlax-safearray-fill arr l)
  (setq r (vl-catch-all-apply
            '(lambda ()
               (vla-ClipBoundary obj (vlax-make-variant arr))
               (vla-put-ClippingEnabled obj :vlax-true)
               (vla-get-ClippingEnabled obj))
            nil))
  (if (or (vl-catch-all-error-p r) (not (eq r :vlax-true)))
    (progn   ; con el comando (si ActiveX no pudo)
      (setq os (getvar "OSMODE"))
      (setvar "OSMODE" 0)
      (command "_.IMAGECLIP" e "_N" "_P")
      (foreach p pts (command (trans (list (car p) (cadr p) 0.0) 0 1)))
      (command "")
      (while (> (getvar "CMDACTIVE") 0) (command ""))
      (setvar "OSMODE" os))))

;; Quita una imagen del dibujo; si nadie más usa su archivo, lo desenlaza
(defun orto:quitar (e / def n ss i dic nom)
  (setq def (cdr (assoc 340 (entget e))))
  (entdel e)
  (setq n 0 i 0 ss (ssget "_X" '((0 . "IMAGE"))))
  (if ss
    (repeat (sslength ss)
      (if (eq (cdr (assoc 340 (entget (ssname ss i)))) def) (setq n (1+ n)))
      (setq i (1+ i))))
  (if (= n 0)
    (progn
      (setq dic (dictsearch (namedobjdict) "ACAD_IMAGE_DICT"))
      (while (and dic (not nom))
        (if (and (= (caar dic) 3) (eq (cdr (cadr dic)) def)) (setq nom (cdar dic)))
        (setq dic (cdr dic)))
      (if nom (vl-cmdf "_.-IMAGE" "_Detach" nom)))))

(defun orto:zoom (e / mn mx o)
  (setq o (vlax-ename->vla-object e))
  (if (not (vl-catch-all-error-p (vl-catch-all-apply 'vla-GetBoundingBox (list o 'mn 'mx))))
    (vl-catch-all-apply 'vla-ZoomWindow (list (vlax-get-acad-object) mn mx))))

;; (archivo formato) del nombre elegido; sin extensión conocida, la de ext
(defun orto:salida-de (r ext / i)
  (setq i (strcase (cond ((vl-filename-extension r)) ("")) T))
  (cond
    ((member i '(".tif" ".tiff")) (list r ".tif"))
    ((member i '(".jp2" ".j2k")) (list r ".jp2"))
    ((= i ".png") (list r ".png"))
    ((member i '(".jpg" ".jpeg")) (list r ".jpg"))
    (T (list (strcat r ext) ext))))

;; ¿El archivo nuevo (o su archivo de mundo) pisaría la ortofoto original?
(defun orto:pisa-original-p (sal src)
  (or (orto:misma-ruta-p (car sal) src)
      (orto:misma-ruta-p (car (orto:mundos (car sal))) (car (orto:mundos src)))))

;; Archivo de salida: por omisión en la carpeta del dibujo,
;; <nombre>_RECORTE.<tif|jp2>, sin pisar uno que ya exista. Si se elige la
;; ortofoto original (o un nombre que pisaría su archivo de mundo), lo dice
;; y vuelve a preguntar.
(defun orto:pedir-salida (src / ext dir base nom i r sal)
  (setq ext (strcase (cond ((vl-filename-extension src)) ("")) T)
        ext (if (member ext '(".jp2" ".j2k")) ".jp2" ".tif")
        dir (if (= (getvar "DWGTITLED") 1) (getvar "DWGPREFIX") (orto:barra (vl-filename-directory src)))
        base (strcat dir (vl-filename-base src) "_RECORTE")
        nom (strcat base ext)
        i 1)
  (while (orto:existe nom) (setq i (1+ i) nom (strcat base "_" (itoa i) ext)))
  (while (and (setq r (getfiled "Guardar la ortofoto recortada (TIF/PNG sin pérdida, JP2 sin pérdida o comprimido)"
                                nom (if (= ext ".jp2") "jp2;tif;png;jpg" "tif;jp2;png;jpg") 1))
              (orto:pisa-original-p (setq sal (orto:salida-de r ext)) src))
    (princ "\nEse nombre pisaría la ortofoto original (o su archivo de mundo): escriba otro nombre para el recorte."))
  (if r sal))

;;; ---------------------------------------------------------------------
;;; Recorte (lo usan RORTO e IORTO). e = IMAGE; src = su archivo.
;;; Devuelve la imagen recortada (ename) o nil.
;;; ---------------------------------------------------------------------
(defun orto:recortar (e src / ed z ins u v w h bin inf nb pts win xs ys loc sal fmt out cmp tmp bitacora
                        ni ullr lin rc ne lento t0 seg)
  (setq ed (entget e)
        z (cadddr (assoc 10 ed))
        ins (list (cadr (assoc 10 ed)) (caddr (assoc 10 ed)))
        u (list (cadr (assoc 11 ed)) (caddr (assoc 11 ed)))
        v (list (cadr (assoc 12 ed)) (caddr (assoc 12 ed)))
        w (fix (+ 0.5 (cadr (assoc 13 ed))))
        h (fix (+ 0.5 (caddr (assoc 13 ed)))))
  (cond
    ((null (setq bin (orto:gdal "recortar"))) (princ "\nSin GDAL no se puede recortar.") nil)
    ((null (setq inf (orto:info bin src))) nil)
    ((orto:otra-imagen-p w h (nth 0 inf) (nth 1 inf))
     (princ (strcat "\nEse archivo mide " (itoa (nth 0 inf)) " x " (itoa (nth 1 inf)) " píxeles y la imagen del dibujo "
                    (itoa w) " x " (itoa h) ": no es la misma ortofoto. No se recorta."))
     nil)
    (T
     (if (or (/= (nth 0 inf) w) (/= (nth 1 inf) h))   ; AutoCAD y GDAL ven otro tamaño: misma área
       (setq u (mapcar '(lambda (x) (* x (/ (float w) (nth 0 inf)))) u)
             v (mapcar '(lambda (x) (* x (/ (float h) (nth 1 inf)))) v)
             w (nth 0 inf) h (nth 1 inf)))
     (setq nb (nth 2 inf))
     (princ (strcat "\nOrtofoto: " src "\n  " (itoa w) " x " (itoa h) " píxeles, " (itoa nb)
                    (if (= nb 1) " banda" " bandas") (if (nth 3 inf) " + transparencia" "")
                    " (" (nth 4 inf) ")" (if (nth 6 inf) (strcat "; GDAL la lee con " (nth 6 inf)) "") "."))
     (cond
       ((null (setq pts (orto:pedir-poligono))) nil)
       ((null (setq win (orto:ventana pts ins u v w h))) (princ "\nEl polígono no toca la ortofoto.") nil)
       (T
        (setq xs (nth 2 win) ys (nth 3 win) loc (nth 5 win))
        (princ (strcat "\nSe conservan " (itoa xs) " x " (itoa ys) " píxeles ("
                       (rtos (/ (* 100.0 xs ys) (* (float w) h)) 2 1) " % de la ortofoto)."))
        (cond
          ((not (setq lento (orto:revisar-jp2 src inf xs ys))) (princ "\nRecorte cancelado: no se hizo nada.") nil)
          ((null (setq sal (orto:pedir-salida src))) nil)
          (T
           (setq out (car sal) fmt (cadr sal))
           (if (= fmt ".jp2")
             (progn
               (initget "SinPerdida Comprimido")
               (setq cmp (= (getkword "\nCalidad del JP2 [SinPerdida/Comprimido] <SinPerdida>: ") "Comprimido"))))
           (if (= fmt ".jpg")
             (princ "\nAviso: el JPG pierde algo de calidad; para conservarla use TIF, PNG o JP2."))
           (if (and (= fmt ".tif") (> (* (float xs) ys (if (>= nb 3) 3 1)) 3.5e9))
             (princ "\nAviso: el recorte es muy grande para TIF (AutoCAD no lee TIF de más de 4 GB); conviene JP2."))
           (setq tmp (orto:temp) bitacora (strcat tmp "gdal.log"))
           (foreach f (list bitacora (strcat tmp "paso1.vrt") (strcat tmp "paso2.vrt") (strcat tmp "poligono.csv"))
             (orto:borrar f))
           (cond
             ((not (orto:borrar out))
              (princ "\nNo se puede reemplazar ese archivo (¿está abierto o insertado en el dibujo?). Use otro nombre.")
              nil)
             ((not (orto:escribir-lineas (strcat tmp "poligono.csv") (orto:csv loc)))
              (princ (strcat "\nNo se pudo escribir en " tmp)) nil)
             (T
              (setq ni (orto:punto (list (nth 0 win) (nth 4 win)) ins u v)
                    ullr (if (orto:norte-p u v) (orto:ullr ni u v xs ys))
                    lin (orto:linea-recorte bin (orto:env bin) src tmp win
                                            (orto:opciones fmt nb cmp ullr) out bitacora))
              (orto:escribir-lineas (strcat tmp "ultimo_recorte.txt") (list (strcat "cmd.exe /s /c \"" lin "\"")))
              (princ (strcat "\nRecortando con GDAL en una ventana aparte: dice qué paso va, con su avance de 0 a 100,"
                             "\n  y se cierra sola al terminar."
                             (if (and (>= (orto:segundos-recorte xs ys) 60) (/= lento 'LENTO))
                               (strcat "\n  Es un recorte grande (" (rtos (/ (* (float xs) ys) 1.0e6) 2 0)
                                       " millones de píxeles): puede tardar " (orto:duracion (orto:segundos-recorte xs ys))
                                       " (más o menos, según la computadora).")
                               "")))
              (setq t0 (getvar "DATE")
                    rc (orto:ejecutar lin 1)
                    seg (* 86400.0 (- (getvar "DATE") t0)))
              (cond
                ((or (null rc) (and (numberp rc) (/= rc 0)) (not (orto:existe out)))
                 (princ (orto:informe-fallo (orto:bitacora (orto:leer-lineas bitacora)) seg rc))
                 (princ (strcat "\n  (La línea completa quedó en " tmp "ultimo_recorte.txt, y lo que dijo GDAL en "
                                bitacora ")"))
                 (orto:borrar out)   ; lo que haya quedado a medias
                 nil)
                ((progn   ; archivo de mundo (.tfw, .j2w...) para QGIS y para IORTO
                   (orto:escribir-lineas (car (orto:mundos out)) (mapcar 'orto:num (orto:mundo ni u v ys)))
                   (null (setq ne (orto:insertar (orto:espacio-de e) out ni u v z))))
                 (princ (strcat "\nEl archivo quedó guardado en " out)) nil)
                (T
                 (foreach pr '(Layer Brightness Contrast Fade)
                   (vl-catch-all-apply
                     '(lambda (de a p) (vlax-put-property a p (vlax-get-property de p)))
                     (list (vlax-ename->vla-object e) (vlax-ename->vla-object ne) pr)))
                 (if (= fmt ".png")
                   (vl-catch-all-apply 'vla-put-Transparency (list (vlax-ename->vla-object ne) :vlax-true)))
                 ;; contorno del recorte, sin salirse de la imagen nueva
                 (orto:clip ne (mapcar '(lambda (p)
                                          (orto:punto (list (max 0.0 (min xs (car p))) (max 0.0 (min ys (cadr p))))
                                                      ni u v))
                                       loc))
                 (orto:orden-dibujo ne e)
                 (setq ed (entget ne))
                 (if (not (and (= (fix (+ 0.5 (cadr (assoc 13 ed)))) xs) (= (fix (+ 0.5 (caddr (assoc 13 ed)))) ys)))
                   (princ "\nAviso: AutoCAD lee el archivo nuevo con otro tamaño; revise su posición."))
                 (princ (strcat "\nListo en " (orto:tiempo seg) ", guardada: " out "\n  " (itoa xs) " x " (itoa ys) " píxeles, "
                                (orto:megas out) ", en el mismo lugar y recortada al polígono."))
                 (initget "Si No")
                 (if (= (getkword "\n¿Quitar la ortofoto original del dibujo? (el archivo no se borra) [Si/No] <No>: ") "Si")
                   (orto:quitar e))
                 ne)))))))))))

;;; ---------------------------------------------------------------------
;;; Comandos
;;; ---------------------------------------------------------------------
(defun c:RORTO (/ *error* doc ce e lay src)
  (setq doc (vla-get-ActiveDocument (vlax-get-acad-object)) ce (getvar "CMDECHO"))
  (defun *error* (m)
    (if ce (setvar "CMDECHO" ce))
    (vla-EndUndoMark doc)
    (redraw)
    (if (not (orto:cancelado-p m)) (princ (strcat "\nError: " m)))
    (princ))
  (vla-StartUndoMark doc)
  (setvar "CMDECHO" 0)
  (if (setq e (orto:elegir-imagen "\nSeleccione la ortofoto a recortar: "))
    (if (= 4 (logand 4 (cdr (assoc 70 (tblsearch "LAYER" (setq lay (cdr (assoc 8 (entget e)))))))))
      (princ (strcat "\nLa capa " lay " está bloqueada; desbloquéela y repita."))
      (if (setq src (orto:ruta-imagen e))
        (orto:recortar e src)
        (princ "\nSin el archivo de la imagen no se puede recortar.")))
    )
  (setvar "CMDECHO" ce)
  (vla-EndUndoMark doc)
  (princ))

(defun c:IORTO (/ *error* doc ce src m bin inf esp e ed w h col origen)
  (setq doc (vla-get-ActiveDocument (vlax-get-acad-object)) ce (getvar "CMDECHO"))
  (defun *error* (m)
    (if ce (setvar "CMDECHO" ce))
    (vla-EndUndoMark doc)
    (redraw)
    (if (not (orto:cancelado-p m)) (princ (strcat "\nError: " m)))
    (princ))
  (vla-StartUndoMark doc)
  (setvar "CMDECHO" 0)
  (if (setq src (getfiled "Importar ortofoto"
                          (cond ((getenv "MEMO_ORTO_CARPETA")) ((getvar "DWGPREFIX")))
                          "jp2;tif;tiff;j2k;ecw;sid;jpg;jpeg;png;bmp" 0))
    (progn
      (setenv "MEMO_ORTO_CARPETA" (orto:barra (vl-filename-directory src)))
      ;; georreferencia: archivo de mundo o, si no hay, la de la imagen (GDAL)
      (foreach f (orto:mundos src)
        (if (and (null m) (orto:existe f)) (setq m (orto:mundo-de-lineas (orto:leer-lineas f)))))
      (if (and (null m) (setq bin (orto:gdal "leer la georreferencia de la imagen (no tiene archivo de mundo)")))
        (setq inf (orto:info bin src)))
      (setq esp (if (and (= (getvar "TILEMODE") 0) (= (getvar "CVPORT") 1))
                  (vla-get-PaperSpace doc) (vla-get-ModelSpace doc)))
      (princ "\nInsertando la ortofoto...")
      (if (setq e (orto:insertar esp src '(0.0 0.0) '(1.0 0.0) '(0.0 1.0) 0.0))
        (progn
          (setq ed (entget e) w (cadr (assoc 13 ed)) h (caddr (assoc 13 ed)))
          (cond
            (m (setq col (orto:desde-mundo m h) origen "su archivo de mundo"))
            ((and inf (nth 5 inf))
             (setq col (orto:desde-gt (nth 5 inf) (nth 1 inf)) origen "la georreferencia de la imagen")
             (if (or (/= (fix (+ 0.5 w)) (nth 0 inf)) (/= (fix (+ 0.5 h)) (nth 1 inf)))
               (setq col (list (car col)
                               (mapcar '(lambda (x) (* x (/ (float (nth 0 inf)) w))) (cadr col))
                               (mapcar '(lambda (x) (* x (/ (float (nth 1 inf)) h))) (caddr col))))))
            (T
             (princ (if bin
                      "\nLa ortofoto no tiene georreferencia (ni archivo de mundo .j2w/.tfw ni datos GeoTIFF/GeoJP2)."
                      "\nNo hay archivo de mundo (.j2w/.tfw...) y sin GDAL (QGIS) no se puede leer la georreferencia interna."))
             (setq col (list (cond ((getpoint "\nPunto de inserción (esquina inferior izquierda) <0,0>: "))
                                   ('(0.0 0.0 0.0))))
                   col (list (list (car (trans (car col) 1 0)) (cadr (trans (car col) 1 0)))
                             (progn (initget 6) (cond ((getdist "\nTamaño de un píxel en unidades del dibujo <1>: ")) (1.0))))
                   col (list (car col) (list (cadr col) 0.0) (list 0.0 (cadr col)))
                   origen nil)))
          (orto:colocar e (car col) (cadr col) (caddr col) 0.0)
          (vl-catch-all-apply 'vla-Add (list (vla-get-Layers doc) "ORTOFOTO"))
          (vl-catch-all-apply 'vla-put-Layer (list (vlax-ename->vla-object e) "ORTOFOTO"))
          (orto:orden-dibujo e nil)
          (orto:zoom e)
          (princ (strcat "\nOrtofoto insertada en la capa ORTOFOTO"
                         (if origen (strcat ", en su lugar según " origen) "")
                         " (" (itoa (fix (+ 0.5 w))) " x " (itoa (fix (+ 0.5 h))) " píxeles)."))
          (initget "Si No")
          (if (= (getkword "\n¿Recortarla ahora con un polígono? [Si/No] <No>: ") "Si")
            (orto:recortar e src))))))
  (setvar "CMDECHO" ce)
  (vla-EndUndoMark doc)
  (princ))

(princ "\nMemoPRO ortofotos v1.4: IORTO importa una ortofoto en su lugar; RORTO la recorta con un polígono y guarda sólo lo recortado.")
(princ)

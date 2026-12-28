;;; =====================================================================
;;;  MEMO_Cargador.lsp  -  MemoPRO 3.2.20
;;;  ARCHIVO GENERADO: no editar a mano; edite herramientas/catalogo.py
;;;
;;;  Un solo cargador para todos los LISP. NO carga los 50 archivos al
;;;  abrir cada dibujo: define cada comando como "stub" y el archivo real
;;;  se carga la primera vez que se usa el comando (carga bajo demanda).
;;;  Si existen versiones compiladas (MEMO_COMPILAR) de esta misma versión,
;;;  carga los .fas en lugar de los .lsp (sólo AutoCAD).
;;;  Funciona en AutoCAD 2018+ y ZWCAD 2018+, en inglés o en español.
;;; =====================================================================
(vl-load-com)

;;; ---------------------------------------------------------------------
;;; Programa: AutoCAD o ZWCAD
;;; ---------------------------------------------------------------------
(defun memo:es-zwcad (/ app nombre)
  (setq app (vl-catch-all-apply 'vlax-get-acad-object nil)
        nombre (if (vl-catch-all-error-p app) nil (vl-catch-all-apply 'vla-get-FullName (list app))))
  (wcmatch (strcase (strcat (vl-princ-to-string (getvar "PRODUCT")) " "
                            (vl-princ-to-string (getvar "PROGRAM")) " "
                            (if (= (type nombre) 'STR) nombre "")))
           "*ZWCAD*,*ZWSOFT*"))
(setq memo:*zw* (memo:es-zwcad))
(setq memo:*programa* (if memo:*zw* "ZWCAD" "AUTOCAD"))

;;; ---------------------------------------------------------------------
;;; Copias instaladas: si hay más de una (por ejemplo, una vieja en el
;;; perfil del usuario y otra nueva en Program Files), se usa SIEMPRE la
;;; de versión más alta, aunque la vieja se haya cargado antes.
;;; ---------------------------------------------------------------------
(defun memo:ver-num (v / n p r)
  ;; "2.5.2" -> 20502 ; sin versión -> 0
  (setq n 0 r 0)
  (if (and v (/= v ""))
    (progn
      (setq v (strcat v "."))
      (repeat 3
        (if (setq p (vl-string-search "." v))
          (setq r (+ (* r 100) (atoi (substr v 1 p))) v (substr v (+ p 2)))
          (setq r (* r 100))))))
  r)

(defun memo:leer-version (dir / f v)
  (if (and (setq f (findfile (strcat dir "/MEMO_VERSION.txt"))) (setq f (open f "r")))
    (progn (setq v (read-line f)) (close f)))
  (if v v "0"))

(defun memo:ruta-soporte (/ sp pre)
  (setq sp (vl-catch-all-apply
             '(lambda () (vla-get-SupportPath (vla-get-Files (vla-get-Preferences (vlax-get-acad-object))))) nil)
        pre (getvar "ACADPREFIX"))
  (strcat (if (= (type pre) 'STR) pre "") ";" (if (= (type sp) 'STR) sp "")))

(defun memo:copias (/ dirs pos txt d res)
  (setq dirs nil txt (memo:ruta-soporte))
  (while (and txt (/= txt ""))
    (if (setq pos (vl-string-search ";" txt))
      (setq dirs (cons (substr txt 1 pos) dirs) txt (substr txt (+ pos 2)))
      (setq dirs (cons txt dirs) txt "")))
  ;; carpeta desde la que se cargó este archivo (MemoPRO.mnl o MemoPRO_Instalar.lsp)
  (if (= (type memo:*dir-cargador*) 'STR) (setq dirs (cons memo:*dir-cargador* dirs)))
  (if memo:*zw*
    ;; ZWCAD: la copia que deja INSTALAR.bat en %APPDATA%\MemoPRO
    (if (getenv "APPDATA") (setq dirs (cons (strcat (getenv "APPDATA") "/MemoPRO") dirs)))
    ;; AutoCAD: los bundles del Autoloader
    (foreach e '("APPDATA" "ProgramFiles" "ProgramData")
      (if (getenv e)
        (foreach b '("MemoPRO.bundle" "MEMO_SISTEMA.bundle")   ; nombre actual y el anterior
          (setq dirs (cons (strcat (getenv e) "/Autodesk/ApplicationPlugins/" b "/Contents") dirs))))))
  (foreach d dirs
    (setq d (vl-string-right-trim "/" (vl-string-translate "\\" "/" d)))
    (if (and (/= d "") (findfile (strcat d "/MEMO_Cargador.lsp")) (not (assoc (strcase d) res)))
      (setq res (cons (list (strcase d) d (memo:leer-version d)) res))))
  (reverse res))

;; Carpeta que hay que borrar para quitar una copia: el .bundle completo si
;; la copia es la carpeta Contents de un bundle.
;; El "." de wcmatch es cualquier signo: también reconoce un bundle copiado a
;; mano con otro nombre (por ejemplo MEMO_SISTEMA_bundle dentro de Support).
(defun memo:carpeta-a-borrar (d)
  (if (wcmatch (strcase d) "*.BUNDLE/CONTENTS")
    (setq d (substr d 1 (- (strlen d) 9))))
  (vl-string-translate "/" "\\" d))

;; Copias de versión anterior: pueden trabar el arranque del programa. Se
;; avisa cuáles son y qué carpeta quitar. Las de la misma versión (la copia
;; de %APPDATA%\MemoPRO que deja INSTALAR.bat) no se avisan: no estorban.
(defun memo:aviso-copias (/ viejas)
  (setq viejas (vl-remove-if-not
                 '(lambda (c) (< (memo:ver-num (caddr c)) (memo:ver-num (caddr memo:*mejor*))))
                 memo:*copias*))
  (if viejas
    (progn
      (princ "\nMEMO: ATENCIÓN, hay copias anteriores de MemoPRO instaladas:")
      (foreach c memo:*copias*
        (princ (strcat "\n   versión " (if (= (caddr c) "0") "anterior a 2.5.2" (caddr c)) "  " (cadr c))))
      (princ (strcat "\n   Se usa la " (caddr memo:*mejor*) ". Las anteriores pueden trabar el arranque de "
                     (if memo:*zw* "ZWCAD" "AutoCAD") ".\n   Cierre el programa y "
                     (if (vl-some '(lambda (c) (not (wcmatch (car c) "*.BUNDLE/CONTENTS"))) viejas)
                       "quite estas carpetas (si guardó ahí LISP suyos, muévalas a otro lugar en vez de borrarlas):"
                       "borre estas carpetas:")))
      (foreach c viejas (princ (strcat "\n     " (memo:carpeta-a-borrar (cadr c))))))))

(setq memo:*copias* (memo:copias))
(setq memo:*mejor* nil)
(foreach c memo:*copias*
  (if (or (null memo:*mejor*) (> (memo:ver-num (caddr c)) (memo:ver-num (caddr memo:*mejor*))))
    (setq memo:*mejor* c)))

;;; Registrar si no hay nada cargado o si lo cargado es una versión anterior
(if (or (not memo:cargado) (< (memo:ver-num memo:version) (memo:ver-num "3.2.20")))
  (progn
    (setq memo:*reemplazando* (if memo:cargado memo:version))
    (setq memo:version "3.2.20" memo:cargado nil)
    (setq memo:raiz (if memo:*mejor* (cadr memo:*mejor*)))
    (if (not memo:raiz)
      (progn
        (setq memo:raiz (findfile "MEMO_Cargador.lsp"))
        (if memo:raiz
          (setq memo:raiz (vl-string-translate "\\" "/" (vl-filename-directory memo:raiz))))))
    (setq memo:archivos-cargados nil memo:num-comandos 0 memo:*mapa* nil memo:*stubs* nil memo:*ya-definidos* nil
          memo:*envueltos* nil memo:*marca-abierta* nil)
    (setq memo:dir-fas (strcat (vl-string-translate "\\" "/" (cond ((getenv "APPDATA")) ((getvar "TEMPPREFIX")) ("C:/")))
                               "/MEMO_SISTEMA/FAS/"))

    ;; Valores configurables: (CLAVE "defecto" "descripción" "NUM|TXT" "opciones")
    (setq memo:*cfg-def* '(
      ("TABLA_PORTAPAPELES" "SI" "Tablas: tomar datos del portapapeles (SI/NO/PREGUNTAR)" "TXT" "SI,NO,PREGUNTAR")
      ("DESHACER_AGRUPADO" "SI" "Un solo Deshacer por comando y restaurar variables con ESC" "TXT" "SI,NO")
      ("COP_ANCHO_NO" "0.5" "COP: ancho columna No." "NUM" "")
      ("COP_ANCHO_CODIGO" "4.6641" "COP: ancho No.+Código" "NUM" "")
      ("COP_ANCHO_CONCEPTO" "21.1083" "COP: ancho Concepto" "NUM" "")
      ("COP_ANCHO_UNIDAD" "2.0596" "COP: ancho Unidad" "NUM" "")
      ("COP_ANCHO_PRECIO" "2.0596" "COP: ancho Precio" "NUM" "")
      ("ASI_ANCHO_NO" "0.9841" "ASI: ancho No." "NUM" "")
      ("ASI_ANCHO_CODIGO" "1.7887" "ASI: ancho Código" "NUM" "")
      ("ASI_ANCHO_DESCRIPCION" "14.8620" "ASI: ancho Descripción" "NUM" "")
      ("ASI_ANCHO_UNIDAD" "1.1700" "ASI: ancho Unidad" "NUM" "")
      ("ASI_ANCHO_PU" "1.7250" "ASI: ancho P.U." "NUM" "")
      ("ASI_ANCHO_CANTIDAD" "1.6997" "ASI: ancho Cantidad" "NUM" "")
      ("ASI_ANCHO_IMPORTE" "1.9849" "ASI: ancho Importe" "NUM" "")
      ("CSSA_ANCHO_TOTAL" "24.0964" "CSSA: ancho total de la tabla" "NUM" "")
      ("BACHEO_ESPESOR" "0.10" "Bacheo: espesor para volumen en EXR (m)" "NUM" "")
      ("BACHEO_CALLE" "" "Bacheo: última calle usada en EXR" "TXT" "")
      ("MALLA_METODO" "ENTRECURVAS" "Malla desde curvas: ENTRECURVAS (nuevo) o IDW (anterior)" "TXT" "ENTRECURVAS,IDW")
      ("MALLA_RADIO" "0" "Malla desde curvas: distancia máx. de búsqueda (0 = automática)" "NUM" "")
      ("MALLA_CURVA_CERO" "NO" "Malla: usar curvas y puntos con elevación 0 (SI para batimetría)" "TXT" "SI,NO")
      ("MALLA_LADO_MAX" "0" "Malla desde puntos: lado máximo de los triángulos (0 = sin límite)" "NUM" "")
      ("MALLA_RELLENO_TALUD" "50" "Malla rellenando hasta el borde: porcentaje en talud desde donde termina la interpolación (negativo = baja; también en el cuadro de MLL)" "NUM" "")
      ("MALLA_ARROYO_TRAMO" "0" "Malla siguiendo un arroyo: largo de un tramo sin puntos para proyectarlo (0 = automático: 30 m o 3 anchos)" "NUM" "")
      ("MALLA_ARROYO_DIST" "0" "Malla siguiendo un arroyo: distancia máx. por fuera del polígono para tomar un punto como de la orilla (0 = automática)" "NUM" "")
      ("MALLA_ARROYO_FONDO" "10" "Malla siguiendo un arroyo: de orilla a orilla baja hacia el centro (%) (0 = recto; también en el cuadro de MLL)" "NUM" "")
      ("EA_ASIGNACION" "RECUADRO" "EA: asignar áreas por RECUADRO de sección o CERCANO" "TXT" "RECUADRO,CERCANO")
      ("EA_CAPA_RECUADRO" "*" "EA: capa(s) de los recuadros de sección (* = todas)" "TXT" "")
      ("EA_TIPOS_CORTE" "CORTE,EXCAVACION,DESMONTE" "EA resumen: tipos que son CORTE" "TXT" "")
      ("EA_TIPOS_RELLENO" "RELLENO,TERRAPLEN,NUCLEO,CORAZA,SUBRASANTE" "EA resumen: tipos que son RELLENO" "TXT" "")
      ("EA_COEF_ABUND" "1.00" "EA resumen: coeficiente de abundamiento del corte" "NUM" "")
      ("EA_TIPO_SUBBASE" "*SUBBASE*,*SUB-BASE*,*SUB BASE*" "EA: patrón de texto/capa del tipo SUBBASE" "TXT" "")
      ("EA_TIPO_SUBRASANTE" "*SUBRASANTE*,*SUB-RASANTE*" "EA: patrón de texto/capa del tipo SUBRASANTE" "TXT" "")
      ("EA_TIPO_CARPETA" "*CARPETA*" "EA: patrón de texto/capa del tipo CARPETA" "TXT" "")
      ("EA_TIPO_EXCAVACION" "*EXCAVACION*,*EXCAVACIÓN*" "EA: patrón de texto/capa del tipo EXCAVACION" "TXT" "")
      ("EA_TIPO_DESMONTE" "*DESMONTE*" "EA: patrón de texto/capa del tipo DESMONTE" "TXT" "")
      ("EA_TIPO_TERRAPLEN" "*TERRAPLEN*,*TERRAPLÉN*" "EA: patrón de texto/capa del tipo TERRAPLEN" "TXT" "")
      ("EA_TIPO_RELLENO" "*RELLENO*" "EA: patrón de texto/capa del tipo RELLENO" "TXT" "")
      ("EA_TIPO_CORAZA" "*CORAZA*" "EA: patrón de texto/capa del tipo CORAZA" "TXT" "")
      ("EA_TIPO_NUCLEO" "*NUCLEO*,*NÚCLEO*" "EA: patrón de texto/capa del tipo NUCLEO" "TXT" "")
      ("EA_TIPO_ARENA" "*ARENA*" "EA: patrón de texto/capa del tipo ARENA" "TXT" "")
      ("EA_TIPO_CORTE" "*CORTE*" "EA: patrón de texto/capa del tipo CORTE" "TXT" "")
      ("EA_TIPO_AFINE" "*AFINE*" "EA: patrón de texto/capa del tipo AFINE" "TXT" "")
      ("EA_TIPO_BASE" "*BASE*" "EA: patrón de texto/capa del tipo BASE" "TXT" "")
      ("AREA_ULTIMO" "HA" "MAREA: última herramienta usada" "TXT" "HA,AH,AC,AS,CAS,EA")
      ("AREA_ESCRITURA" "NUMERO" "Áreas: NUMERO (cambia sólo el número) o COMPLETO" "TXT" "NUMERO,COMPLETO")
      ("AREA_PREFIJO" "A=" "Áreas: prefijo del texto completo" "TXT" "")
      ("AREA_SUFIJO" "m2" "Áreas: sufijo (NINGUNO = sin sufijo)" "TXT" "")
      ("AREA_PREF_TIPO" "SI" "Áreas: prefijo AREA DE <TIPO>= si se conoce el tipo" "TXT" "SI,NO")
      ("AREA_MAYUSCULAS" "NO" "Áreas: texto completo en mayúsculas" "TXT" "SI,NO")
      ("AREA_DECIMALES" "2" "Áreas y EA: decimales del área" "NUM" "")
      ("AREA_MOVER_CAPA" "NO" "Áreas: pasar el texto a la capa del hatch" "TXT" "SI,NO")
      ("AREA_DIST_MAX" "50" "Áreas y EA: distancia máx. texto-hatch (sin recuadro)" "NUM" "")
      ("AREA_ALTURA_TEXTO" "0.15" "CAS: altura de texto" "NUM" "")
      ("TABLA_ULTIMO" "Obras" "MTABLA: último formato usado" "TXT" "")
    ))

    ;; ¿Hay FAS compilados para ESTA versión?
    (defun memo:fas-vigente-p (/ f v)
      (if (and (setq f (findfile (strcat memo:dir-fas "version.txt")))
               (setq f (open f "r")))
        (progn (setq v (read-line f)) (close f) (= v memo:version))))
    (setq memo:usar-fas (and (not memo:*zw*) (memo:fas-vigente-p)))   ; ZWCAD: siempre los .lsp

    ;; Ruta real a cargar (.fas compilado o .lsp)
    (defun memo:ruta (rel / fas)
      (setq fas (strcat memo:dir-fas (vl-filename-base rel) ".fas"))
      (if (and memo:usar-fas (findfile fas))
        fas
        (strcat memo:raiz "/LISP/" rel ".lsp")))

    ;; Carga el archivo real y ejecuta el comando solicitado
    (defun memo:cargar (rel cmd / ruta res)
      (setq ruta (memo:ruta rel))
      (cond
        ((member rel memo:archivos-cargados)
         (princ (strcat "\nMEMO: " rel " se cargó pero no define el comando " cmd)))
        ((not (findfile ruta))
         (princ (strcat "\nMEMO: no se encuentra " ruta)))
        (T
         (setq memo:archivos-cargados (cons rel memo:archivos-cargados))
         (setq res (vl-catch-all-apply 'load (list ruta)))
         (if (vl-catch-all-error-p res)
           (princ (strcat "\nMEMO: error al cargar " rel ": " (vl-catch-all-error-message res)))
           (progn
             (memo:envolver (cadr (assoc rel memo:*mapa*)))
             (eval (list (read (strcat "C:" cmd))))))))
      (princ))

    ;; Define los comandos de un archivo como stubs que lo cargan al primer uso
    (defun memo:al (rel cmds / sym)
      (setq memo:*mapa* (cons (list rel cmds) memo:*mapa*))
      (foreach cmd cmds
        (setq sym (read (strcat "C:" cmd)))
        ;; Si otro LISP cargado antes ya definía el comando, se reemplaza por
        ;; la versión MEMO (la que esperan los botones) y se avisa.
        (if (and (eval sym) (not memo:*reemplazando*))
          (setq memo:*ya-definidos* (cons cmd memo:*ya-definidos*)))
        (eval (list 'defun sym nil (list 'memo:cargar rel cmd)))
        (setq memo:*stubs* (cons (cons cmd (vl-princ-to-string (eval sym))) memo:*stubs*))
        (setq memo:num-comandos (1+ memo:num-comandos))))

    ;; T si el comando todavía es el stub (su archivo no lo definió)
    (defun memo:es-stub-p (cmd / s)
      (and (setq s (assoc cmd memo:*stubs*))
           (= (cdr s) (vl-princ-to-string (eval (read (strcat "C:" cmd)))))))

    (if memo:raiz
      (progn
        ;; Biblioteca común (siempre)
        (if (vl-catch-all-error-p (vl-catch-all-apply 'load (list (memo:ruta "Sistema/MEMO_Lib"))))
          (princ "\nMEMO: no se pudo cargar la biblioteca MEMO_Lib."))
        (memo:al "Estimaciones/COP_ConceptosObrasPublicas" '("COP" "LIMPIARTABLA"))
        (memo:al "Estimaciones/ASI_ConceptosAsipona" '("ASI"))
        (memo:al "Estimaciones/CSSA_ConceptosSSA" '("LIMPIARCSSA" "CSSA"))
        (memo:al "Estimaciones/LC_LimpiarConceptos" '("LCO"))
        (memo:al "Estimaciones/IJPG_CadAJpg" '("IJPG" "IJPG-EMF" "IJPG-PC3"))
        (memo:al "Bacheo/MEMO_Bacheo" '("RS" "RSC" "AEC" "RC2" "RSHATCH" "RS-CONFIG" "RENUMERARVECINO" "BNUM" "COTB" "EXRCSV" "VERLISTA" "VERXDATA" "AXD" "EXR" "HR" "BTR"))
        (memo:al "Secciones/EL_Elevacion" '("ELTN"))
        (memo:al "Secciones/R00_CambiaNumeros" '("R00"))
        (memo:al "Secciones/MEMO_Areas" '("HA" "AC" "AS" "CAS" "MAREA"))
        (memo:al "Secciones/EA_ExportarEstArea" '("EA" "HAEA-EXPORT" "AH"))
        (memo:al "Textos/CT_Toolbox" '("CTB" "CTE" "CTP" "IPT" "CTN" "STV"))
        (memo:al "Textos/CTT_CambiaTexto" '("CTX"))
        (memo:al "Textos/ALIT_AlinearTexto" '("ALIT"))
        (memo:al "Textos/PTE_Pendiente" '("PTE"))
        (memo:al "Textos/UL_MayMin" '("UL"))
        (memo:al "Textos/PS_PrefijoSufijo" '("PS" "PREFSUFIND" "VERPREFSUF" "LIMPIARPREFSUF" "SETPREFSUF"))
        (memo:al "Textos/RTT_RotarTexto" '("RTT"))
        (memo:al "Textos/ST_SumaTextos" '("ST" "ST-TEST"))
        (memo:al "Textos/CTAF_TextoAltoAncho" '("CTAF" "CTF" "CTAF2"))
        (memo:al "Textos/CORM_CoordenadasATexto" '("COR" "COR2" "CORM"))
        (memo:al "Hatch/SPH_SeparaFusionaHatch" '("SEPARAHATCH" "SPH" "FUSIONHATCH" "FH"))
        (memo:al "Hatch/CHS_HatchSimilar" '("CHS"))
        (memo:al "VistasLayout/CV_CrearVistas" '("CV"))
        (memo:al "VistasLayout/AV_GuardarRestaurarVistas" '("AV" "GV"))
        (memo:al "VistasLayout/BV_BorrarVistas" '("BV"))
        (memo:al "VistasLayout/CL_ClonarLayout" '("CLO"))
        (memo:al "VistasLayout/CFTL_ConfigurarLayouts" '("CFTL"))
        (memo:al "VistasLayout/SL_SuprimirLayouts" '("SL"))
        (memo:al "Topografia/ICE_ImportarPuntos" '("ICE"))
        (memo:al "Topografia/PCC_PuntosCivilACapas" '("PCC"))
        (memo:al "Topografia/UPP_UnirPuntosPol" '("UPP" "UPPA"))
        (memo:al "Topografia/MP_MallaPuntos" '("MALLA-PUNTOS" "MLL" "EXP" "EXPORTAR-PUNTOS"))
        (memo:al "Topografia/XY_ExportarCoordPol" '("X-Y"))
        (memo:al "Topografia/CPEC_ColorearPorElevacion" '("CPEC"))
        (memo:al "Topografia/CCN_CurvasNivel" '("CCN" "CCNT" "COLZ" "CCNAYUDA" "CCNTEST"))
        (memo:al "Topografia/ECN_ElevacionCurvas" '("ECN-DUPLICADOS" "ECN-P" "ECN-M" "ECN-ETIQ" "ECN-ETIQM" "ECN-QUITAR" "ECN-RECOLOR" "ECN-LIMPIA" "ECN-DESHACER" "ECN-LISTA" "ECN-CONFIG" "ETM" "ECN"))
        (memo:al "Topografia/BPOL_BorraPol" '("BPOL"))
        (memo:al "Topografia/CLIPIT" '("CLIPIT"))
        (memo:al "Topografia/ORTO_Ortofotos" '("RORTO" "IORTO"))
        (memo:al "Batimetria/XYZ_Tools" '("XYZRESTAURAR" "XYZAYUDA" "XYZLOTES" "XYZBORRAR" "XYZ" "IXYZ" "PZ" "XYZUNIR" "P-Z" "IZ" "OZ" "ZM" "XYZU" "EXYZ" "XYZEXPORTAR" "XYZTEST"))
        (memo:al "Batimetria/PIT_PuntoInsTexto" '("PIT"))
        (memo:al "Batimetria/PERFIL_Transversal" '("PERFIL"))
        (memo:al "Batimetria/BNP_BordesNube" '("BNP" "BORDESNUBE"))
        (memo:al "Batimetria/HYP_LineasBordes" '("LNWP" "LNWT" "RLNW" "ILNW" "ELNW" "IBRD" "EBRD"))
        (memo:al "Batimetria/RSON_ReducirSondajes" '("RSON"))
        (memo:al "Batimetria/TCOLOR_TablaColores" '("TCOLOR" "-TCOLOR"))
        (memo:al "Bloques/IBC_BloquesEnCapa" '("IBC"))
        (memo:al "Bloques/IBCZ_BloquesEnCapaEscala" '("IBCZ" "ARBOLES" "RAP" "DES" "IBPV" "IBTM" "CFE" "VERBLOQUES" "VERCAPAS" "CONFIGESCALAS"))
        (memo:al "Bloques/IBM_BloquesMultiples" '("IBM"))
        (memo:al "Sistema/MEMO_Unificados" '("MTABLA" "MBACHEO" "MEMO_CONFIG"))
        (setq memo:*mapa* (reverse memo:*mapa*))
        (if memo:*reemplazando*
          (princ (strcat "\nMEMO: se reemplazó la versión " memo:*reemplazando* " cargada antes por la " memo:version ".")))
        (memo:aviso-copias)
        ;; menús de versiones anteriores cargados con CUILOAD (quedan guardados)
        (if (and (not memo:*zw*) (vl-some 'menugroup '("MEMO" "MEMO_SISTEMA")))
          (princ "\nMEMO: sigue cargado el menú anterior (MEMO o MEMO_SISTEMA). Para quitarlo escriba una vez MEMO_QUITAR_ANTERIOR."))
        (if memo:*ya-definidos*
          (progn
            (princ "\nMEMO: otro LISP cargado antes ya definía estos comandos; se usa la versión MEMO:")
            (princ "\n      ")
            (foreach c (reverse memo:*ya-definidos*) (princ (strcat c " ")))
            (princ "\n      (revise APPLOAD > Conjunto de inicio y quite los LISP viejos)")))
        (setq memo:cargado T)
        (princ (strcat "\nMemoPRO " memo:version " listo en " (if memo:*zw* "ZWCAD" "AutoCAD") ": " (itoa memo:num-comandos)
                       " comandos" (if memo:usar-fas " (compilados)" "")
                       ". Escriba MEMOPRO para elegir un comando o MEMO_AYUDA para ver la lista.")))
      (princ "\nMEMO: no se encontró MEMO_Cargador.lsp en las rutas de soporte."))))

;;; ---------------------------------------------------------------------
;;; Comandos propios del sistema
;;; ---------------------------------------------------------------------
(defun c:MEMO_AYUDA ()
  (textscr)
  (princ (strcat "\n========== MemoPRO " memo:version " =========="))
  (princ "\n\n### MEMOPRO")
  (princ "\n  -- Textos")
  (princ "\n   CTB              Caja de herramientas de texto (diálogo con 6 herramientas).")
  (princ "\n   ALIT             Alinea textos (TEXT/MTEXT) en vertical u horizontal.")
  (princ "\n   PTE              Rotula la pendiente entre dos puntos.")
  (princ "\n   UL               Cambia entre mayúsculas y minúsculas.")
  (princ "\n   PS               Agrega prefijo y/o sufijo a varios textos.")
  (princ "\n   RTT              Rota textos sobre su punto medio.")
  (princ "\n   IPT              Iguala propiedades de texto.")
  (princ "\n   COR              Actualiza textos con coordenadas (decimales y prefijo).")
  (princ "\n   CORM             Actualiza textos E/N/Z con las coordenadas de varios puntos.")
  (princ "\n   ST               Suma los valores numéricos de los textos seleccionados.")
  (princ "\n   CTAF             Cambia altura y factor de ancho de textos.")
  (princ "\n   CTE              Copia texto con opción de estilo.")
  (princ "\n   CTP              Copia texto con propiedades (texto / todo / sólo rotación).")
  (princ "\n   CTN              Copia texto con numeración automática (V-1, V-2, V-3...).")
  (princ "\n   STV              Suma o resta un valor a textos numéricos.")
  (princ "\n   CTX              Cambia los textos seleccionados por un texto tecleado (Enter = usar el texto copiado).")
  (princ "\n   COR2             Coordenadas rápido (3 decimales, con prefijo).")
  (princ "\n   PREFSUFIND       Agrega prefijo/sufijo texto por texto.")
  (princ "\n   SETPREFSUF       Establece los valores por defecto de PS.")
  (princ "\n  -- Secciones")
  (princ "\n   ELTN             Coloca elevaciones de terreno natural en secciones (escala vertical 1:1000 o 1:100).")
  (princ "\n   R00              Cambia números de los textos por 00.00 (conserva 'M2').")
  (princ "\n   MAREA            Cuadro de diálogo de áreas: elige la herramienta y cómo escribir el área.")
  (princ "\n   HA               Hatch o área cerrada -> su texto, uno tras otro (Enter = terminar). Formato según MAREA.")
  (princ "\n   AS               Área entre la línea de terreno y la de corte, con su fórmula por trapecios.")
  (princ "\n   AC               Tocar dentro de los contornos y sumar por tipo (AC=, ACA=, AB=, ASR=, AT=); respeta tus capas.")
  (princ "\n   EA               Secciones: etiquetar por capa y exportar a Excel con hoja RESUMEN (cuadro de diálogo).")
  (princ "\n   AH               Hatches seleccionados -> su texto del mismo tipo (motor de EA, por recuadro de sección).")
  (princ "\n   HAEA-EXPORT      Sólo exporta las áreas a Excel/CSV.")
  (princ "\n  -- Hatch")
  (princ "\n   FH               Fusiona varios hatches en uno solo con el patrón de referencia.")
  (princ "\n   SPH              Separa un hatch compuesto en un hatch por frontera.")
  (princ "\n   CHS              Crea un hatch con las propiedades de otro.")
  (princ "\n   AH               Hatches seleccionados -> su texto del mismo tipo (motor de EA, por recuadro de sección).")
  (princ "\n  -- Estimaciones")
  (princ "\n   COP              Tabla de conceptos de 5 columnas (No. | Código | Concepto | Unidad | Precio). Lee lo copiado en Excel (portapapeles).")
  (princ "\n   ASI              Tabla de conceptos de 7 columnas (No. | Código | Descripción | Unidad | P.U. | Cantidad | Importe) con total. Lee el portapapeles.")
  (princ "\n   CSSA             Tabla de conceptos formato SSA (No. | Concepto | Unidad | Cantidad) con recuadros. Lee el portapapeles.")
  (princ "\n   IJPG             Exporta el área seleccionada a imagen JPG/PNG con recorte exacto.")
  (princ "\n   CAS              Generador: triángulos, trapecios, rectángulos, círculos con su fórmula y el área total.")
  (princ "\n   LCO              Borra TEXT y MTEXT de la capa CONCEPTOS.")
  (princ "\n   MTABLA           Tabla de conceptos desde el portapapeles: detecta el formato (5 col. Obras Públicas, 7 Asipona, 4 SSA) y llama a COP/ASI/CSSA.")
  (princ "\n   LIMPIARTABLA     Borra textos de las capas CONCEPTOS y ENCABEZADOS (tablas COP/ASI).")
  (princ "\n   LIMPIARCSSA      Borra los elementos creados por CSSA.")
  (princ "\n   IJPG-EMF         Exporta el área seleccionada a EMF vectorial sin bordes.")
  (princ "\n   IJPG-PC3         Configura el trazador PC3 para JPG/PNG.")
  (princ "\n  -- Bacheo")
  (princ "\n   RS               Dibuja rectángulos (baches) de cualquier medida, con cotas por fuera y hatch individual en capa Hatch_Bache.")
  (princ "\n   BNUM             Renumera los rectángulos seleccionados por vecino más cercano.")
  (princ "\n   COTB             Anota largo y ancho de cada rectángulo en la capa GEOMETRIA_RECTANGULOS.")
  (princ "\n   EXR              Llena el formato Generador de Bacheo (Excel): No., largo y ancho en bloques de 5 columnas x 22; área, volumen y acumulados por fórmula.")
  (princ "\n   BTR              Borra los textos que quedan dentro de los rectángulos seleccionados.")
  (princ "\n   HR               Sin preguntas: sombreado SÓLIDO al 70% de transparencia en todos los baches (reemplaza los anteriores).")
  (princ "\n   MBACHEO          Bacheo paso a paso: Dibujar > Numerar > Cotar > Hatch > Exportar.")
  (princ "\n   RSC              Crea cotas con 2 decimales (estilo de RS).")
  (princ "\n   AEC              Actualiza el estilo de cota usado por RS.")
  (princ "\n   RC2              Redondea cotas existentes a 2 decimales.")
  (princ "\n   RSHATCH          Vuelve a aplicar el hatch a polilíneas existentes.")
  (princ "\n   RS-CONFIG        Configura patrón, escala, ángulo, color y capa del hatch de RS.")
  (princ "\n   VERLISTA         Muestra la lista de rectángulos en memoria.")
  (princ "\n   AXD              Asigna XDATA (número, largo, ancho) a rectángulos existentes.")
  (princ "\n   EXRCSV           Exportación anterior a CSV: número, largo, ancho, área, volumen y acumulado.")
  (princ "\n  -- Vistas / Layout")
  (princ "\n   CV               Crea vistas en capa VISTAS a partir de puntos.")
  (princ "\n   GV               Guarda la vista actual con número o nombre.")
  (princ "\n   AV               Restaura una vista guardada.")
  (princ "\n   BV               Lista y borra vistas guardadas.")
  (princ "\n   CLO              Copia el layout activo N veces con prefijo.")
  (princ "\n   SL               Elimina layouts seleccionados de una lista.")
  (princ "\n   CFTL             Configura página de varios layouts a la vez (copiar de uno existente).")
  (princ "\n  -- Topografía")
  (princ "\n   BPOL             Borra/recorta objetos por un objeto cerrado.")
  (princ "\n   ICE              Importa puntos desde TXT/CSV/XYZ con capas y etiquetas.")
  (princ "\n   UPP              Une puntos con una polilínea.")
  (princ "\n   PCC              Clasifica puntos y textos de CivilCAD en capas.")
  (princ "\n   COLZ             Colorea curvas, puntos y textos por elevación o profundidad, con las paletas de MemoPRO o una tabla de color de HYPACK (.HCF); también guarda la tabla como .HCF (no modifica geometría).")
  (princ "\n   ECN              Asigna elevación a curvas de nivel y las etiqueta (menú principal).")
  (princ "\n   MALLA-PUNTOS     Genera malla de puntos desde puntos con elevación (red de triángulos, también siguiendo un arroyo) o desde curvas de nivel, con coloreo y etiquetas.")
  (princ "\n   CLIPIT           Recorta una imagen con una polilínea cerrada (rectángulo o polígono).")
  (princ "\n   IORTO            Inserta una ortofoto (JP2, TIF, ECW, SID, JPG, PNG) en su lugar y a su escala, con su archivo de mundo o su georreferencia interna, en la capa ORTOFOTO y al fondo.")
  (princ "\n   RORTO            Recorta una ortofoto del dibujo con un polígono y guarda un archivo nuevo sólo con lo recortado, sin perder calidad (TIF, JP2, PNG o JPG); la original no se modifica. Usa GDAL (QGIS u OSGeo4W).")
  (princ "\n   UPPA             UPP con referencia a objetos automática (nodo, punto medio, intersección).")
  (princ "\n   EXPORTAR-PUNTOS  Exporta los puntos seleccionados (Enter = los de la malla) a XYZ con espacios para HYPACK, CSV o TXT, eligiendo la carpeta.")
  (princ "\n   TCOLOR           Elige la tabla de colores (.HCF de HYPACK) que usan todos los comandos que colorean por elevación o profundidad: COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC y ECN. Rango: el mismo estilo de colores con otro mínimo, máximo e intervalo. También lista las bandas y dibuja la leyenda.")
  (princ "\n   CPEC             Colorea puntos AutoCAD según su elevación (con la tabla de colores de TCOLOR si está activa).")
  (princ "\n   ECN-P            ECN: propagación de elevación por clic.")
  (princ "\n   ECN-M            ECN: método manual.")
  (princ "\n   ECN-ETIQ         ECN: etiquetas automáticas con intervalo.")
  (princ "\n   ECN-ETIQM        ECN: etiqueta manual con intervalo.")
  (princ "\n   ECN-RECOLOR      ECN: colorear por elevación.")
  (princ "\n   ECN-DUPLICADOS   ECN: limpia etiquetas duplicadas.")
  (princ "\n   ECN-CONFIG       ECN: configurar parámetros.")
  (princ "\n   ECN-DESHACER     ECN: deshace el último coloreo.")
  (princ "\n   ECN-LISTA        ECN: lista curvas por capa/elevación.")
  (princ "\n  -- Hidrografía")
  (princ "\n   IXYZ             Importa archivos XYZ con simbología por profundidad.")
  (princ "\n   PZ               Procesa puntos XYZ de un archivo o del dibujo: invertir, offset, rangos de Z, eliminar rango, Z mín/máx.")
  (princ "\n   XYZU             Une varios archivos XYZ.")
  (princ "\n   EXYZ             Exporta puntos seleccionados a XYZ.")
  (princ "\n   PIT              Convierte cifras de sondaje escritas como texto (TEXT, MTEXT, bloques) en puntos con su Z: lee -18 36, 18,36 y el decimal más chico (en el mismo MTEXT o en un texto aparte); capa, color (o tabla TCOLOR), signo de profundidad, no duplica, selecciona lo que no pudo leer y exporta a XYZ.")
  (princ "\n   PERFIL           Genera secciones transversales batimétricas con retícula y área.")
  (princ "\n   RSON             Reduce sondajes ya dibujados (puntos con su etiqueta, etiquetas solas y bloques con atributo): sin encimar etiquetas para el plano, del más somero al más profundo, o uno por celda. Los quitados van a una capa _ELIMINADOS apagada o se borran.")
  (princ "\n   TCOLOR           Elige la tabla de colores (.HCF de HYPACK) que usan todos los comandos que colorean por elevación o profundidad: COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC y ECN. Rango: el mismo estilo de colores con otro mínimo, máximo e intervalo. También lista las bandas y dibuja la leyenda.")
  (princ "\n   COLZ             Colorea curvas, puntos y textos por elevación o profundidad, con las paletas de MemoPRO o una tabla de color de HYPACK (.HCF); también guarda la tabla como .HCF (no modifica geometría).")
  (princ "\n   BNP              Borde exterior e islas de una nube de puntos (POINT), como en una superficie de Civil 3D: quita los triángulos con lados más largos que la longitud máxima y dibuja polilíneas cerradas 2D o 3D.")
  (princ "\n   LNWP             Líneas planeadas de HYPACK paralelas a un eje (línea o polilínea): separación, lado, cantidad, nombres; se pueden recortar o ajustar al borde de un polígono y exportar a .LNW.")
  (princ "\n   LNWT             Líneas planeadas de HYPACK transversales a un eje, nombradas con su cadenamiento (0+020); se pueden recortar o ajustar al borde de un polígono y exportar a .LNW.")
  (princ "\n   RLNW             Recorta líneas planeadas ya dibujadas a un polígono (lo de adentro, o lo de afuera con un borde Outside) o las ajusta a su borde; el rótulo del nombre se mueve al nuevo inicio.")
  (princ "\n   ILNW             Importa las líneas planeadas de un archivo .LNW de HYPACK, con su nombre.")
  (princ "\n   ELNW             Exporta líneas y polilíneas a un archivo .LNW de HYPACK (2 decimales, como HYPACK).")
  (princ "\n   IBRD             Importa un borde .BRD de HYPACK; Inside en la capa HYP_BORDE y Outside (islas) en HYP_BORDE_OUTSIDE.")
  (princ "\n   EBRD             Exporta una polilínea cerrada o círculo como borde .BRD de HYPACK, Inside (se quedan los puntos de adentro) u Outside (islas).")
  (princ "\n   X-Y              Exporta las coordenadas X Y de una polilínea a TXT.")
  (princ "\n   XYZLOTES         Lista los lotes importados.")
  (princ "\n   XYZBORRAR        Borra un lote importado.")
  (princ "\n   XYZAYUDA         Ayuda de XYZ-Tools.")
  (princ "\n   XYZ              Igual que IXYZ: abre el cuadro de importar XYZ.")
  (princ "\n   P-Z              Panel de IZ, OZ y ZM (lo mismo hace PZ con Fuente Puntos del dibujo).")
  (princ "\n   IZ               Invierte el signo de Z de los puntos seleccionados.")
  (princ "\n   OZ               Suma una distancia a la Z de los puntos seleccionados.")
  (princ "\n   ZM               Muestra Z mínima y máxima de la selección.")
  (princ "\n  -- Bloques")
  (princ "\n   IBM              Copia un bloque de referencia a múltiples puntos.")
  (princ "\n   IBC              Inserta bloques en los puntos de capas *-Punto detectando la escala.")
  (princ "\n   IBCZ             Inserta bloques en capa con escalas definidas.")
  (princ "\n   ARBOLES          Inserta 'Arbol' (escala 760.32).")
  (princ "\n   RAP              Inserta 'RAP'.")
  (princ "\n   DES              Inserta 'Descarga'.")
  (princ "\n   IBPV             Inserta 'PV Existente'.")
  (princ "\n   IBTM             Inserta 'Poste de TM'.")
  (princ "\n   CFE              Inserta 'Poste de CFE'.")
  (princ "\n   VERBLOQUES       Muestra los bloques existentes en el dibujo.")
  (princ "\n   VERCAPAS         Muestra las capas finales requeridas.")
  (princ "\n   CONFIGESCALAS    Muestra las escalas configuradas.")
  (princ "\n  -- MEMO")
  (princ "\n   MEMOPRO          Cuadro con todos los comandos por grupo y con buscador: elige uno y se ejecuta (útil en ZWCAD, que no tiene las fichas).")
  (princ "\n   MEMO_AYUDA       Lista todos los comandos del MemoPRO por categoría.")
  (princ "\n   MEMO_CONFIG      Anchos de tablas, espesor de bacheo, uso del portapapeles, etc.")
  (princ "\n   MEMO_INFO        Muestra versión, carpeta y archivos cargados del MemoPRO.")
  (princ "\n   MEMO_VERIFICAR   Carga todos los archivos y comprueba que cada comando exista (usar en un dibujo nuevo).")
  (princ "\n   MEMO_COMPILAR    Sólo AutoCAD: compila los LISP a FAS en %APPDATA%\\MEMO_SISTEMA\\FAS para cargar más rápido.")
  (princ "\n   MEMO_QUITAR_ANTERIOR Descarga el menú anterior 'MEMO' (Memo.cuix) para que no se duplique.")
  (princ "\n   MEMO_MENU        Carga el menú MemoPRO si no está cargado: fichas en AutoCAD; menú y barras de herramientas en ZWCAD.")
  (princ "\n\nComandos renombrados por chocar con tu acad.pgp:")
  (princ "\n   EL    -> ELTN                   (tu alias ELIPSE)")
  (princ "\n   RV    -> BNUM                   (tu alias REVOLUCION)")
  (princ "\n   CC    -> RSC                    (tu alias CERRARCINTA)")
  (princ "\n   PV    -> IBPV                   (tu alias PTOVISTA)")
  (princ "\n   TM    -> IBTM                   (tu alias TILEMODE)")
  (princ "\n   CL    -> CLO                    (tu alias LINEACENTRO)")
  (princ "\n   LC    -> LCO                    (tu alias LINEACENTRO)")
  (princ "\n   CT    -> CTB                    (tu alias TXTC / CTABLESTYLE)")
  (princ "\n   CTT   -> CTX                    (tu alias ADMATRB)")
  (princ "\n   MP    -> (eliminado; use MLL)   (tu alias EMPALME)")
  (princ "\n\nTip: pase el cursor sobre los botones de MemoPRO en la cinta para ver la descripción.")
  (princ))

(defun c:MEMO_INFO ()
  (princ (strcat "\nMemoPRO " memo:version "  en " (if memo:*zw* "ZWCAD" "AutoCAD")
                 " (" (vl-princ-to-string (getvar "ACADVER")) ")"))
  (princ (strcat "\nCarpeta: " (if memo:raiz memo:raiz "(no encontrada)")))
  (princ "\nCopias instaladas:")
  (foreach c (memo:copias)
    (princ (strcat "\n   versión " (if (= (caddr c) "0") "anterior a 2.5.2" (caddr c)) "  " (cadr c))))
  (princ (strcat "\nComandos registrados: " (itoa memo:num-comandos)))
  (if memo:*ya-definidos*
    (progn
      (princ "\nYa los definía otro LISP (ahora usan la versión MEMO):")
      (foreach c (reverse memo:*ya-definidos*) (princ (strcat " " c)))))
  (princ (strcat "\nCompilados (FAS): " (if memo:usar-fas (strcat "SÍ, en " memo:dir-fas) "no (se usan los .lsp)")))
  (princ (strcat "\nBiblioteca MEMO_Lib: " (if memo:portapapeles "cargada" "NO cargada")))
  (princ (strcat "\nDeshacer agrupado y ESC seguro: "
                 (if (= (strcase (memo:cfg "DESHACER_AGRUPADO")) "NO") "desactivado" "activo")
                 "  |  Portapapeles en tablas: " (memo:cfg "TABLA_PORTAPAPELES")))
  (princ "\nArchivos ya cargados en este dibujo:")
  (if memo:archivos-cargados
    (foreach a (reverse memo:archivos-cargados) (princ (strcat "\n  " a)))
    (princ "\n  (ninguno todavía: se cargan al usar cada comando)"))
  (princ (strcat "\nMenú " (memo:grupo-menu) ": " (if (menugroup (memo:grupo-menu)) "cargado" "NO cargado (escriba MEMO_MENU)")))
  (princ))

(defun c:MEMO_QUITAR_ANTERIOR (/ old n)
  ;; Descarga el menú viejo 'MEMO' (Memo.cuix con rutas fijas a AutoCAD 2024/2026)
  (setq old (getvar "CMDECHO"))
  (setvar "CMDECHO" 0)
  (setq n 0)
  (foreach g '("MEMO" "MEMO_SISTEMA")      ; menús de versiones anteriores
    (if (menugroup g)
      (progn (command (if memo:*zw* "_.MENUUNLOAD" "_.CUIUNLOAD") g) (setq n (1+ n))
             (princ (strcat "\nMenú anterior " g " descargado.")))))
  (setvar "CMDECHO" old)
  (if (= n 0) (princ "\nNo hay menús anteriores cargados. Nada que hacer."))
  (princ))

;;; Menú desplegable MEMO creado con ActiveX (no necesita el CUIX)
(setq memo:*menu-def* '(
  ("Textos" ("Copiar texto (CTB)" "CTB" "Caja de herramientas de texto (diálogo con 6 herramientas).") ("Alinear (ALIT)" "ALIT" "Alinea textos (TEXT/MTEXT) en vertical u horizontal.") ("Pendiente (PTE)" "PTE" "Rotula la pendiente entre dos puntos.") ("May/Min (UL)" "UL" "Cambia entre mayúsculas y minúsculas.") ("Prefijo/Sufijo (PS)" "PS" "Agrega prefijo y/o sufijo a varios textos.") ("Rotar texto (RTT)" "RTT" "Rota textos sobre su punto medio.") ("Igualar prop. (IPT)" "IPT" "Iguala propiedades de texto.") ("Coord. punto (COR)" "COR" "Actualiza textos con coordenadas (decimales y prefijo).") ("Coordenadas (CORM)" "CORM" "Actualiza textos E/N/Z con las coordenadas de varios puntos.") ("Sumar textos (ST)" "ST" "Suma los valores numéricos de los textos seleccionados.") ("Alto/Ancho (CTAF)" "CTAF" "Cambia altura y factor de ancho de textos.") ("Copia + estilo (CTE)" "CTE" "Copia texto con opción de estilo.") ("Copia + prop. (CTP)" "CTP" "Copia texto con propiedades (texto / todo / sólo rotación).") ("Copia numerada (CTN)" "CTN" "Copia texto con numeración automática (V-1, V-2, V-3...).") ("Sumar valor (STV)" "STV" "Suma o resta un valor a textos numéricos.") ("Cambiar texto (CTX)" "CTX" "Cambia los textos seleccionados por un texto tecleado (Enter = usar el texto copiado).") ("Coord. rápida (COR2)" "COR2" "Coordenadas rápido (3 decimales, con prefijo).") ("Pref/Suf indiv. (PREFSUFIND)" "PREFSUFIND" "Agrega prefijo/sufijo texto por texto.") ("Config. Pref/Suf (SETPREFSUF)" "SETPREFSUF" "Establece los valores por defecto de PS."))
  ("Secciones" ("Elevación T.N. (ELTN)" "ELTN" "Coloca elevaciones de terreno natural en secciones (escala vertical 1:1000 o 1:100).") ("Números 00.00 (R00)" "R00" "Cambia números de los textos por 00.00 (conserva 'M2').") ("Áreas (MAREA)" "MAREA" "Cuadro de diálogo de áreas: elige la herramienta y cómo escribir el área.") ("Área a texto (HA)" "HA" "Hatch o área cerrada -> su texto, uno tras otro (Enter = terminar). Formato según MAREA.") ("Área terreno-corte (AS)" "AS" "Área entre la línea de terreno y la de corte, con su fórmula por trapecios.") ("Áreas contorno (AC)" "AC" "Tocar dentro de los contornos y sumar por tipo (AC=, ACA=, AB=, ASR=, AT=); respeta tus capas.") ("Exportar áreas (EA)" "EA" "Secciones: etiquetar por capa y exportar a Excel con hoja RESUMEN (cuadro de diálogo).") ("Hatches a texto (AH)" "AH" "Hatches seleccionados -> su texto del mismo tipo (motor de EA, por recuadro de sección).") ("Sólo exportar (HAEA-EXPORT)" "HAEA-EXPORT" "Sólo exporta las áreas a Excel/CSV."))
  ("Hatch" ("Fusionar (FH)" "FH" "Fusiona varios hatches en uno solo con el patrón de referencia.") ("Separar (SPH)" "SPH" "Separa un hatch compuesto en un hatch por frontera.") ("Hatch similar (CHS)" "CHS" "Crea un hatch con las propiedades de otro.") ("Hatches a texto (AH)" "AH" "Hatches seleccionados -> su texto del mismo tipo (motor de EA, por recuadro de sección)."))
  ("Estimaciones" ("Obras Públicas (COP)" "COP" "Tabla de conceptos de 5 columnas (No. | Código | Concepto | Unidad | Precio). Lee lo copiado en Excel (portapapeles).") ("Asipona (ASI)" "ASI" "Tabla de conceptos de 7 columnas (No. | Código | Descripción | Unidad | P.U. | Cantidad | Importe) con total. Lee el portapapeles.") ("SSA (CSSA)" "CSSA" "Tabla de conceptos formato SSA (No. | Concepto | Unidad | Cantidad) con recuadros. Lee el portapapeles.") ("CAD a JPG (IJPG)" "IJPG" "Exporta el área seleccionada a imagen JPG/PNG con recorte exacto.") ("Figuras con fórmula (CAS)" "CAS" "Generador: triángulos, trapecios, rectángulos, círculos con su fórmula y el área total.") ("Limpiar conceptos (LCO)" "LCO" "Borra TEXT y MTEXT de la capa CONCEPTOS.") ("Tabla Excel (MTABLA)" "MTABLA" "Tabla de conceptos desde el portapapeles: detecta el formato (5 col. Obras Públicas, 7 Asipona, 4 SSA) y llama a COP/ASI/CSSA.") ("Limpiar tabla (LIMPIARTABLA)" "LIMPIARTABLA" "Borra textos de las capas CONCEPTOS y ENCABEZADOS (tablas COP/ASI).") ("Limpiar SSA (LIMPIARCSSA)" "LIMPIARCSSA" "Borra los elementos creados por CSSA.") ("CAD a EMF (IJPG-EMF)" "IJPG-EMF" "Exporta el área seleccionada a EMF vectorial sin bordes.") ("Trazador JPG (IJPG-PC3)" "IJPG-PC3" "Configura el trazador PC3 para JPG/PNG."))
  ("Bacheo" ("Rectángulo (RS)" "RS" "Dibuja rectángulos (baches) de cualquier medida, con cotas por fuera y hatch individual en capa Hatch_Bache.") ("Renumerar (BNUM)" "BNUM" "Renumera los rectángulos seleccionados por vecino más cercano.") ("Cotar baches (COTB)" "COTB" "Anota largo y ancho de cada rectángulo en la capa GEOMETRIA_RECTANGULOS.") ("Generador Excel (EXR)" "EXR" "Llena el formato Generador de Bacheo (Excel): No., largo y ancho en bloques de 5 columnas x 22; área, volumen y acumulados por fórmula.") ("Borrar textos (BTR)" "BTR" "Borra los textos que quedan dentro de los rectángulos seleccionados.") ("Sombrear baches (HR)" "HR" "Sin preguntas: sombreado SÓLIDO al 70% de transparencia en todos los baches (reemplaza los anteriores).") ("Flujo bacheo (MBACHEO)" "MBACHEO" "Bacheo paso a paso: Dibujar > Numerar > Cotar > Hatch > Exportar.") ("Cotas 2 dec. (RSC)" "RSC" "Crea cotas con 2 decimales (estilo de RS).") ("Estilo cota (AEC)" "AEC" "Actualiza el estilo de cota usado por RS.") ("Redondear cotas (RC2)" "RC2" "Redondea cotas existentes a 2 decimales.") ("Re-hatch (RSHATCH)" "RSHATCH" "Vuelve a aplicar el hatch a polilíneas existentes.") ("Config. RS (RS-CONFIG)" "RS-CONFIG" "Configura patrón, escala, ángulo, color y capa del hatch de RS.") ("Ver lista (VERLISTA)" "VERLISTA" "Muestra la lista de rectángulos en memoria.") ("Asignar XDATA (AXD)" "AXD" "Asigna XDATA (número, largo, ancho) a rectángulos existentes.") ("Exportar CSV (EXRCSV)" "EXRCSV" "Exportación anterior a CSV: número, largo, ancho, área, volumen y acumulado."))
  ("Vistas / Layout" ("Crear vistas (CV)" "CV" "Crea vistas en capa VISTAS a partir de puntos.") ("Guardar vista (GV)" "GV" "Guarda la vista actual con número o nombre.") ("Activar vista (AV)" "AV" "Restaura una vista guardada.") ("Borrar vistas (BV)" "BV" "Lista y borra vistas guardadas.") ("Clonar layout (CLO)" "CLO" "Copia el layout activo N veces con prefijo.") ("Suprimir layouts (SL)" "SL" "Elimina layouts seleccionados de una lista.") ("Config. layouts (CFTL)" "CFTL" "Configura página de varios layouts a la vez (copiar de uno existente)."))
  ("Topografía" ("Borra por pol. (BPOL)" "BPOL" "Borra/recorta objetos por un objeto cerrado.") ("Importar puntos (ICE)" "ICE" "Importa puntos desde TXT/CSV/XYZ con capas y etiquetas.") ("Unir puntos (UPP)" "UPP" "Une puntos con una polilínea.") ("Puntos a capas (PCC)" "PCC" "Clasifica puntos y textos de CivilCAD en capas.") ("Color por Z (COLZ)" "COLZ" "Colorea curvas, puntos y textos por elevación o profundidad, con las paletas de MemoPRO o una tabla de color de HYPACK (.HCF); también guarda la tabla como .HCF (no modifica geometría).") ("Elevar curvas (ECN)" "ECN" "Asigna elevación a curvas de nivel y las etiqueta (menú principal).") ("Malla de puntos (MALLA-PUNTOS)" "MALLA-PUNTOS" "Genera malla de puntos desde puntos con elevación (red de triángulos, también siguiendo un arroyo) o desde curvas de nivel, con coloreo y etiquetas.") ("CLIPIT (CLIPIT)" "CLIPIT" "Recorta una imagen con una polilínea cerrada (rectángulo o polígono).") ("Importar ortofoto (IORTO)" "IORTO" "Inserta una ortofoto (JP2, TIF, ECW, SID, JPG, PNG) en su lugar y a su escala, con su archivo de mundo o su georreferencia interna, en la capa ORTOFOTO y al fondo.") ("Recortar ortofoto (RORTO)" "RORTO" "Recorta una ortofoto del dibujo con un polígono y guarda un archivo nuevo sólo con lo recortado, sin perder calidad (TIF, JP2, PNG o JPG); la original no se modifica. Usa GDAL (QGIS u OSGeo4W).") ("Unir puntos (osnap) (UPPA)" "UPPA" "UPP con referencia a objetos automática (nodo, punto medio, intersección).") ("Exportar puntos (EXPORTAR-PUNTOS)" "EXPORTAR-PUNTOS" "Exporta los puntos seleccionados (Enter = los de la malla) a XYZ con espacios para HYPACK, CSV o TXT, eligiendo la carpeta.") ("Tabla de colores (TCOLOR)" "TCOLOR" "Elige la tabla de colores (.HCF de HYPACK) que usan todos los comandos que colorean por elevación o profundidad: COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC y ECN. Rango: el mismo estilo de colores con otro mínimo, máximo e intervalo. También lista las bandas y dibuja la leyenda.") ("Color por Z (CPEC)" "CPEC" "Colorea puntos AutoCAD según su elevación (con la tabla de colores de TCOLOR si está activa).") ("Propagar (ECN-P)" "ECN-P" "ECN: propagación de elevación por clic.") ("Manual (ECN-M)" "ECN-M" "ECN: método manual.") ("Etiquetas auto (ECN-ETIQ)" "ECN-ETIQ" "ECN: etiquetas automáticas con intervalo.") ("Etiqueta manual (ECN-ETIQM)" "ECN-ETIQM" "ECN: etiqueta manual con intervalo.") ("Recolorear (ECN-RECOLOR)" "ECN-RECOLOR" "ECN: colorear por elevación.") ("Duplicados (ECN-DUPLICADOS)" "ECN-DUPLICADOS" "ECN: limpia etiquetas duplicadas.") ("Config. ECN (ECN-CONFIG)" "ECN-CONFIG" "ECN: configurar parámetros.") ("Deshacer ECN (ECN-DESHACER)" "ECN-DESHACER" "ECN: deshace el último coloreo.") ("Listar (ECN-LISTA)" "ECN-LISTA" "ECN: lista curvas por capa/elevación."))
  ("Hidrografía" ("Importar XYZ (IXYZ)" "IXYZ" "Importa archivos XYZ con simbología por profundidad.") ("Procesar XYZ (PZ)" "PZ" "Procesa puntos XYZ de un archivo o del dibujo: invertir, offset, rangos de Z, eliminar rango, Z mín/máx.") ("Unir XYZ (XYZU)" "XYZU" "Une varios archivos XYZ.") ("Exportar XYZ (EXYZ)" "EXYZ" "Exporta puntos seleccionados a XYZ.") ("Punto en texto (PIT)" "PIT" "Convierte cifras de sondaje escritas como texto (TEXT, MTEXT, bloques) en puntos con su Z: lee -18 36, 18,36 y el decimal más chico (en el mismo MTEXT o en un texto aparte); capa, color (o tabla TCOLOR), signo de profundidad, no duplica, selecciona lo que no pudo leer y exporta a XYZ.") ("Perfil transv. (PERFIL)" "PERFIL" "Genera secciones transversales batimétricas con retícula y área.") ("Reducir sondajes (RSON)" "RSON" "Reduce sondajes ya dibujados (puntos con su etiqueta, etiquetas solas y bloques con atributo): sin encimar etiquetas para el plano, del más somero al más profundo, o uno por celda. Los quitados van a una capa _ELIMINADOS apagada o se borran.") ("Tabla de colores (TCOLOR)" "TCOLOR" "Elige la tabla de colores (.HCF de HYPACK) que usan todos los comandos que colorean por elevación o profundidad: COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC y ECN. Rango: el mismo estilo de colores con otro mínimo, máximo e intervalo. También lista las bandas y dibuja la leyenda.") ("Color por Z (COLZ)" "COLZ" "Colorea curvas, puntos y textos por elevación o profundidad, con las paletas de MemoPRO o una tabla de color de HYPACK (.HCF); también guarda la tabla como .HCF (no modifica geometría).") ("Bordes de nube (BNP)" "BNP" "Borde exterior e islas de una nube de puntos (POINT), como en una superficie de Civil 3D: quita los triángulos con lados más largos que la longitud máxima y dibuja polilíneas cerradas 2D o 3D.") ("Líneas paralelas (LNWP)" "LNWP" "Líneas planeadas de HYPACK paralelas a un eje (línea o polilínea): separación, lado, cantidad, nombres; se pueden recortar o ajustar al borde de un polígono y exportar a .LNW.") ("Transversales (LNWT)" "LNWT" "Líneas planeadas de HYPACK transversales a un eje, nombradas con su cadenamiento (0+020); se pueden recortar o ajustar al borde de un polígono y exportar a .LNW.") ("Recortar líneas (RLNW)" "RLNW" "Recorta líneas planeadas ya dibujadas a un polígono (lo de adentro, o lo de afuera con un borde Outside) o las ajusta a su borde; el rótulo del nombre se mueve al nuevo inicio.") ("Importar .LNW (ILNW)" "ILNW" "Importa las líneas planeadas de un archivo .LNW de HYPACK, con su nombre.") ("Exportar .LNW (ELNW)" "ELNW" "Exporta líneas y polilíneas a un archivo .LNW de HYPACK (2 decimales, como HYPACK).") ("Importar borde (IBRD)" "IBRD" "Importa un borde .BRD de HYPACK; Inside en la capa HYP_BORDE y Outside (islas) en HYP_BORDE_OUTSIDE.") ("Exportar borde (EBRD)" "EBRD" "Exporta una polilínea cerrada o círculo como borde .BRD de HYPACK, Inside (se quedan los puntos de adentro) u Outside (islas).") ("Coord. polígono (X-Y)" "X-Y" "Exporta las coordenadas X Y de una polilínea a TXT.") ("Lotes (XYZLOTES)" "XYZLOTES" "Lista los lotes importados.") ("Borrar lote (XYZBORRAR)" "XYZBORRAR" "Borra un lote importado.") ("Ayuda XYZ (XYZAYUDA)" "XYZAYUDA" "Ayuda de XYZ-Tools.") ("XYZ-Tools (XYZ)" "XYZ" "Igual que IXYZ: abre el cuadro de importar XYZ.") ("Puntos Z (P-Z)" "P-Z" "Panel de IZ, OZ y ZM (lo mismo hace PZ con Fuente Puntos del dibujo).") ("Invertir Z (IZ)" "IZ" "Invierte el signo de Z de los puntos seleccionados.") ("Offset Z (OZ)" "OZ" "Suma una distancia a la Z de los puntos seleccionados.") ("Z mín/máx (ZM)" "ZM" "Muestra Z mínima y máxima de la selección."))
  ("Bloques" ("Bloques múltiples (IBM)" "IBM" "Copia un bloque de referencia a múltiples puntos.") ("Bloques en capa (IBC)" "IBC" "Inserta bloques en los puntos de capas *-Punto detectando la escala.") ("Bloques escala (IBCZ)" "IBCZ" "Inserta bloques en capa con escalas definidas.") ("Árboles (ARBOLES)" "ARBOLES" "Inserta 'Arbol' (escala 760.32).") ("RAP (RAP)" "RAP" "Inserta 'RAP'.") ("Descarga (DES)" "DES" "Inserta 'Descarga'.") ("PV existente (IBPV)" "IBPV" "Inserta 'PV Existente'.") ("Poste TM (IBTM)" "IBTM" "Inserta 'Poste de TM'.") ("Poste CFE (CFE)" "CFE" "Inserta 'Poste de CFE'.") ("Ver bloques (VERBLOQUES)" "VERBLOQUES" "Muestra los bloques existentes en el dibujo.") ("Ver capas (VERCAPAS)" "VERCAPAS" "Muestra las capas finales requeridas.") ("Ver escalas (CONFIGESCALAS)" "CONFIGESCALAS" "Muestra las escalas configuradas."))
  ("MEMO" ("Todos los comandos (MEMOPRO)" "MEMOPRO" "Cuadro con todos los comandos por grupo y con buscador: elige uno y se ejecuta (útil en ZWCAD, que no tiene las fichas).") ("Ayuda (MEMO_AYUDA)" "MEMO_AYUDA" "Lista todos los comandos del MemoPRO por categoría.") ("Configurar (MEMO_CONFIG)" "MEMO_CONFIG" "Anchos de tablas, espesor de bacheo, uso del portapapeles, etc.") ("Info (MEMO_INFO)" "MEMO_INFO" "Muestra versión, carpeta y archivos cargados del MemoPRO.") ("Verificar (MEMO_VERIFICAR)" "MEMO_VERIFICAR" "Carga todos los archivos y comprueba que cada comando exista (usar en un dibujo nuevo).") ("Compilar (MEMO_COMPILAR)" "MEMO_COMPILAR" "Sólo AutoCAD: compila los LISP a FAS en %APPDATA%\\MEMO_SISTEMA\\FAS para cargar más rápido.") ("Quitar menú viejo (MEMO_QUITAR_ANTERIOR)" "MEMO_QUITAR_ANTERIOR" "Descarga el menú anterior 'MEMO' (Memo.cuix) para que no se duplique.") ("Mostrar menú (MEMO_MENU)" "MEMO_MENU" "Carga el menú MemoPRO si no está cargado: fichas en AutoCAD; menú y barras de herramientas en ZWCAD."))
))

(defun memo:menu-activex (/ acad menus menu sub r)
  (setq r (vl-catch-all-apply
    '(lambda ()
       (setq acad (vlax-get-acad-object)
             menus (vla-get-Menus (vla-Item (vla-get-MenuGroups acad) 0)))
       (if (vl-catch-all-error-p (setq menu (vl-catch-all-apply 'vla-Item (list menus "MemoPRO"))))
         (progn
           (setq menu (vla-Add menus "MemoPRO"))
           (foreach sec memo:*menu-def*
             (setq sub (vla-AddSubMenu menu (vla-get-Count menu) (car sec)))
             (foreach it (cdr sec)
               (vla-AddMenuItem sub (vla-get-Count sub) (car it) (strcat "^C^C" (cadr it) " "))))))
       (if (= (vla-get-OnMenuBar menu) :vlax-false)
         (vla-InsertInMenuBar menu (vla-get-Count (vla-get-MenuBar acad))))
       (vl-catch-all-apply 'setvar '("MENUBAR" 1))
       T)
    nil))
  (if (vl-catch-all-error-p r)
    (princ (strcat "\nNo se pudo crear el menú desplegable: " (vl-catch-all-error-message r)))
    (princ "\nMenú desplegable MEMO creado en la barra de menús (arriba)."))
  (princ))

;;; Grupo del menú: AutoCAD usa el CUIX (fichas), ZWCAD el menú clásico MNU
(defun memo:grupo-menu () (if memo:*zw* "MemoPRO_ZW" "MemoPRO"))

;;; Pone en la barra de menús los menús desplegables de un grupo
(defun memo:menu-en-barra (grupo)
  (vl-catch-all-apply
    '(lambda (/ acad m)
       (setq acad (vlax-get-acad-object))
       (vlax-for m (vla-get-Menus (vla-Item (vla-get-MenuGroups acad) grupo))
         (if (= (vla-get-OnMenuBar m) :vlax-false)
           (vla-InsertInMenuBar m (vla-get-Count (vla-get-MenuBar acad))))))
    nil))

;;; ¿Se puede usar (command) y preguntar? No mientras hay otro comando
;;; activo: por ejemplo, cuando MemoPRO_Instalar.lsp se carga con APPLOAD
;;; y su ventana sigue abierta. Entonces el menú se carga sólo con ActiveX.
(defun memo:linea-libre () (= 0 (getvar "CMDACTIVE")))

;;; ZWCAD: menú clásico MemoPRO_ZWCAD.mnu (menú desplegable y barras de
;;; herramientas con iconos). Con el menú se carga MemoPRO_ZWCAD.mnl, que
;;; carga este sistema en cada dibujo.
(defun memo:menu-zwcad (/ mnu old libre n)
  (setq mnu (vl-string-translate "/" "\\" (strcat memo:raiz "/MemoPRO_ZWCAD.mnu"))
        libre (memo:linea-libre))
  (princ "\n=== MEMO_MENU (ZWCAD) ===")
  (cond
    ((menugroup "MemoPRO_ZW")
     (princ "\nEl menú MemoPRO_ZW ya está cargado."))
    ((not (findfile mnu))
     (princ (strcat "\nNo se encuentra " mnu ". Vuelva a ejecutar INSTALAR.bat.")))
    (T
     (princ (strcat "\nCargando " mnu " ..."))
     (vl-catch-all-apply
       '(lambda () (vla-Load (vla-get-MenuGroups (vlax-get-acad-object)) mnu) T)
       nil)
     (if (and libre (not (menugroup "MemoPRO_ZW")))
       (progn
         (setq old (getvar "FILEDIA") n 0)
         (setvar "FILEDIA" 0)
         (command "_.MENULOAD" mnu)
         (while (and (> (getvar "CMDACTIVE") 0) (< (setq n (1+ n)) 5)) (command ""))
         (setvar "FILEDIA" old)))
     (cond
       ((menugroup "MemoPRO_ZW")
        (princ "\nMenú cargado."))
       ((not libre)
        (princ "\nPara cargar el menú: cierre esta ventana (APPLOAD) y escriba MEMO_MENU."))
       (T
        (princ "\n*** ZWCAD no pudo cargar el menú. Se crea el menú desplegable MemoPRO con ActiveX. ***")
        (memo:menu-activex)))))
  (if (menugroup "MemoPRO_ZW")
    (progn
      (memo:menu-en-barra "MemoPRO_ZW")
      (vl-catch-all-apply 'setvar '("MENUBAR" 1))
      (princ "\nArriba, en la barra de menús, está el menú MemoPRO.")
      (princ "\nBarras de herramientas: clic derecho sobre cualquier barra > MemoPRO_ZW >")
      (princ "\n  MemoPRO y una barra por grupo del menú (Textos, Secciones, Hatch, Estimaciones, Bacheo, Vistas / Layout, Topografía, Hidrografía, Bloques).")
      (princ "\nEl comando MEMOPRO abre un cuadro con todos los comandos.")))
  (princ))

;;; Carga y muestra el menú MEMO (fichas y menú desplegable)
(defun c:MEMO_MENU ()
  (if memo:*zw* (memo:menu-zwcad) (memo:menu-autocad))
  (princ))

(defun memo:menu-autocad (/ cuix old libre)
  (setq cuix (vl-string-translate "/" "\\" (strcat memo:raiz "/MemoPRO.cuix"))
        libre (memo:linea-libre))
  (princ "\n=== MEMO_MENU ===")
  (if (not (menugroup "MemoPRO"))
    (progn
      (princ (strcat "\nEl menú MemoPRO no está cargado. Cargando " cuix " ..."))
      (if (not (findfile cuix))
        (princ "\nNO se encuentra el archivo del menú. Reinstale con INSTALAR.bat.")
        (progn
          ;; primero con ActiveX (funciona también dentro de otro comando)
          (vl-catch-all-apply
            '(lambda () (vla-Load (vla-get-MenuGroups (vlax-get-acad-object)) cuix) T)
            nil)
          (if (and libre (not (menugroup "MemoPRO")))
            (progn
              (setq old (getvar "FILEDIA"))
              (setvar "FILEDIA" 0)
              ;; command no se puede usar con apply/vl-catch-all-apply: se llama directo
              (command "_.CUILOAD" cuix)
              (setvar "FILEDIA" old)))
          (cond
            ((menugroup "MemoPRO")
             (princ "\nMenú cargado correctamente."))
            ((not libre)
             (princ "\nPara cargar el menú: cierre esta ventana (APPLOAD) y escriba MEMO_MENU."))
            (T
             (princ "\n*** AutoCAD NO pudo cargar el archivo del menú. ***")
             (princ "\nCopie el mensaje de error que aparece arriba y envíelo.")
             (princ "\nMientras tanto se crea el menú desplegable MEMO en la barra de menús:")
             (memo:menu-activex)))))))
  (if (menugroup "MemoPRO")
    (progn
      ;; el menú desplegable MemoPRO en la barra de menús clásica (sólo ése:
      ;; los demás menús del CUIX son sus submenús)
      (vl-catch-all-apply
        '(lambda (/ acad m)
           (setq acad (vlax-get-acad-object)
                 m (vla-Item (vla-get-Menus (vla-Item (vla-get-MenuGroups acad) "MemoPRO")) "MemoPRO"))
           (if (= (vla-get-OnMenuBar m) :vlax-false)
             (vla-InsertInMenuBar m (vla-get-Count (vla-get-MenuBar acad))))
           T)
        nil)
      (if libre
        (progn
          (initget "Si No")
          (if (/= (getkword "\n¿Mostrar también la barra de menús clásica con el menú MEMO? [Si/No] <Si>: ") "No")
            (vl-catch-all-apply 'setvar '("MENUBAR" 1)))
          (command "_.RIBBON"))
        (progn
          (vl-catch-all-apply 'setvar '("MENUBAR" 1))
          (princ "\nSe activó la barra de menús clásica (para quitarla: MENUBAR y 0).")))
      (princ "\nMenú MemoPRO cargado. Arriba, en la barra de menús, debe verse el menú MemoPRO.")
      (princ "\nSi la ficha MemoPRO no aparece en la cinta:")
      (princ "\n  1. Clic derecho sobre la cinta > Mostrar fichas > marque MemoPRO.")
      (princ "\n  2. Si no está en esa lista: escriba _CUI > a la izquierda, Espacios de trabajo > su espacio actual >")
      (princ "\n     Personalizar espacio de trabajo > en Archivos de personalización parcial: MemoPRO > Cinta de opciones >")
      (princ "\n     Fichas > marque MemoPRO > Hecho > Aceptar.")))
  (princ))

;;; Carga TODOS los archivos y comprueba que cada comando quede definido.
(defun c:MEMO_VERIFICAR (/ ok n res err faltan)
  (princ "\nMEMO_VERIFICAR carga TODOS los archivos en este dibujo")
  (princ "\n(algunos crean estilos o capas al cargarse): úselo en un dibujo nuevo.")
  (initget "Si No")
  (if (/= (getkword "\n¿Continuar? [Si/No] <Si>: ") "No")
    (progn
      (setq ok 0 n 0)
      (foreach par memo:*mapa*
        (setq res nil)
        (if (not (member (car par) memo:archivos-cargados))
          (progn
            (setq res (vl-catch-all-apply 'load (list (memo:ruta (car par)))))
            (setq memo:archivos-cargados (cons (car par) memo:archivos-cargados))
            (if (not (vl-catch-all-error-p res)) (memo:envolver (cadr par)))))
        (if (vl-catch-all-error-p res)
          (setq err (cons (strcat (car par) " -> " (vl-catch-all-error-message res)) err))
          (foreach c (cadr par)
            (setq n (1+ n))
            (if (memo:es-stub-p c)
              (setq faltan (cons (strcat c "  (" (car par) ")") faltan))
              (setq ok (1+ ok))))))
      (textscr)
      (princ "\n\n=========== RESULTADO MEMO_VERIFICAR ===========")
      (princ (strcat "\nArchivos: " (itoa (length memo:*mapa*))
                     "    Comandos correctos: " (itoa ok) " de " (itoa n)))
      (princ (strcat "\nBiblioteca MEMO_Lib: " (if memo:portapapeles "OK" "NO CARGADA")))
      (foreach e (reverse err) (princ (strcat "\n  ERROR AL CARGAR: " e)))
      (foreach f (reverse faltan) (princ (strcat "\n  NO DEFINIDO:     " f)))
      (if (and (not err) (not faltan)) (princ "\n  Todo correcto."))
      (princ "\n================================================")))
  (princ))

;;; ---------------------------------------------------------------------
;;; MEMOPRO: cuadro con TODOS los comandos por grupo y con buscador.
;;; Sirve en AutoCAD y en ZWCAD (que no tiene las fichas de la cinta).
;;; ---------------------------------------------------------------------
(setq memo:*lz-grupo* 0 memo:*lz-cmd* 0 memo:*lz-buscar* "" memo:*lz-vista* nil)

;; Comandos a mostrar: los del grupo elegido o, si hay texto en Buscar,
;; todos los que lo contienen (nombre, comando o descripción)
(defun memo:lz-lista (/ txt res)
  (setq txt (strcase memo:*lz-buscar*))
  (if (= txt "")
    (cdr (nth memo:*lz-grupo* memo:*menu-def*))
    (progn
      (foreach sec memo:*menu-def*
        (foreach it (cdr sec)
          (if (and (vl-string-search txt (strcase (strcat (car it) " " (caddr it))))
                   (not (assoc (car it) res)))
            (setq res (cons it res)))))
      (reverse res))))

(defun memo:lz-desc (/ it)
  (setq it (nth memo:*lz-cmd* memo:*lz-vista*))
  (set_tile "desc" (if it (caddr it) "")))

(defun memo:lz-llenar ()
  (setq memo:*lz-vista* (memo:lz-lista))
  (start_list "cmds")
  (foreach it memo:*lz-vista* (add_list (car it)))
  (end_list)
  (if (>= memo:*lz-cmd* (length memo:*lz-vista*)) (setq memo:*lz-cmd* 0))
  (if memo:*lz-vista* (set_tile "cmds" (itoa memo:*lz-cmd*)))
  (memo:lz-desc))

(defun c:MEMOPRO (/ dcl r it)
  (setq dcl (memo:dcl-abrir
              (list "memopro : dialog {"
                    (strcat "  label = \"MemoPRO " memo:version " - Todos los comandos\";")
                    "  : row {"
                    "    : list_box { key = \"grupos\"; label = \"Grupo\"; width = 24; height = 20; }"
                    "    : column {"
                    "      : edit_box { key = \"buscar\"; label = \"Buscar (Enter):\"; edit_width = 30; }"
                    "      : list_box { key = \"cmds\"; label = \"Comando (doble clic = ejecutar)\"; width = 58; height = 18; }"
                    "    }"
                    "  }"
                    "  : text { key = \"desc\"; width = 84; }"
                    "  : row { alignment = centered; fixed_width = true;"
                    "    : button { key = \"accept\"; label = \"Ejecutar\"; width = 12; is_default = true; }"
                    "    : button { key = \"cancel\"; label = \"Cancelar\"; width = 12; is_cancel = true; }"
                    "  }"
                    "}")))
  (cond
    ((not dcl) (princ "\nNo se pudo crear el cuadro de MemoPRO (carpeta temporal)."))
    ((not (new_dialog "memopro" (car dcl)))
     (memo:dcl-cerrar dcl)
     (princ "\nNo se pudo abrir el cuadro de MemoPRO."))
    (T
     (start_list "grupos")
     (foreach sec memo:*menu-def* (add_list (car sec)))
     (end_list)
     (if (>= memo:*lz-grupo* (length memo:*menu-def*)) (setq memo:*lz-grupo* 0))
     (set_tile "grupos" (itoa memo:*lz-grupo*))
     (set_tile "buscar" memo:*lz-buscar*)
     (memo:lz-llenar)
     (action_tile "grupos" "(setq memo:*lz-grupo* (atoi $value) memo:*lz-cmd* 0 memo:*lz-buscar* \"\") (set_tile \"buscar\" \"\") (memo:lz-llenar)")
     (action_tile "buscar" "(setq memo:*lz-buscar* $value memo:*lz-cmd* 0) (memo:lz-llenar)")
     (action_tile "cmds" "(setq memo:*lz-cmd* (atoi $value)) (memo:lz-desc) (if (= $reason 4) (done_dialog 1))")
     (action_tile "accept" "(done_dialog 1)")
     (setq r (start_dialog))
     (memo:dcl-cerrar dcl)
     (if (and (= r 1) (setq it (nth memo:*lz-cmd* memo:*lz-vista*)))
       (progn
         (princ (strcat "\nMemoPRO: " (cadr it)))
         (memo:llamar (cadr it))))))
  (princ))

;;; Compila todos los LISP a FAS (carga más rápida, código protegido).
(defun c:MEMO_COMPILAR (/ base ok mal res f lista)
  (if (or memo:*zw* (not vlisp-compile))
    (princ (strcat "\n" (if memo:*zw* "ZWCAD" "Esta versión de AutoCAD")
                   " no tiene vlisp-compile: se siguen usando los .lsp (funcionan igual)."))
    (progn
      (setq base (vl-string-right-trim "/" (vl-filename-directory (vl-string-right-trim "/" memo:dir-fas))))
      (vl-mkdir base)
      (vl-mkdir (strcat base "/FAS"))
      (setq ok 0 lista (cons "Sistema/MEMO_Lib" (mapcar 'car memo:*mapa*)))
      (foreach rel lista
        (princ (strcat "\nCompilando " rel "..."))
        (setq res (vl-catch-all-apply 'vlisp-compile
                    (list 'st (strcat memo:raiz "/LISP/" rel ".lsp")
                              (strcat memo:dir-fas (vl-filename-base rel) ".fas"))))
        (if (and res (not (vl-catch-all-error-p res)))
          (setq ok (1+ ok))
          (setq mal (cons rel mal))))
      (if (and (> ok 0) (setq f (open (strcat memo:dir-fas "version.txt") "w")))
        (progn (write-line memo:version f) (close f)))
      (textscr)
      (princ (strcat "\n\nCompilados: " (itoa ok) " de " (itoa (length lista)) " en " memo:dir-fas))
      (foreach m (reverse mal) (princ (strcat "\n  No se compiló (se usará el .lsp): " m)))
      (princ "\nLos FAS se usan desde el próximo dibujo que abras.")
      (princ "\nPara volver a los .lsp, borre la carpeta FAS. Al actualizar el sistema se ignoran solos.")))
  (princ))

(princ)

;;; MemoPRO 3.2.20 - archivo generado por construir_bundle.py
;;; Origen: @fuente/TCOLOR_TablaColores.lsp

;;; =====================================================================
;;; TCOLOR - Tabla de colores de MemoPRO (formato .HCF de HYPACK)
;;; Rango: el mismo estilo de colores con otro mínimo, máximo e intervalo.
;;; La tabla que se elige o cambia aquí es de este dibujo (se guarda en el
;;; DWG; cada dibujo tiene la suya); los dibujos sin tabla propia usan la
;;; tabla por defecto (botón "Asignarla por defecto"). La usan todos los comandos que colorean por
;;; elevación o profundidad: COLZ, XYZ-Tools (IXYZ), MALLA-PUNTOS, CPEC, ECN,
;;; PIT y ESON.
;;; Funciones de la tabla: MEMO_Lib (memo:tc-...).
;;; =====================================================================

;; Nombre de la tabla por defecto (dibujos sin tabla propia)
(defun tcolor:defecto (/ r)
  (setq r (getenv "MEMO_CCN_HCF"))
  (if (and r (/= r "")) (vl-filename-base r) "ninguna"))

(defun tcolor:estado ()
  (princ (strcat "\nTabla de colores de este dibujo: " (memo:tc-resumen)))
  (if (and (/= (memo:tc-ruta) "") (null (memo:tc-bandas)))
    (princ (strcat "\n  " (memo:tc-ruta) ": " (memo:tc-leer-archivo (memo:tc-ruta)))))
  (princ (strcat "\nPor defecto (dibujos sin tabla propia): "
                 (tcolor:defecto)))
  (princ (strcat "\nLos comandos colorean con la tabla: " (if (memo:tc-usar-p) "Si" "No")
                 " (COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC, ECN)")))

(defun tcolor:elegir (/ ruta r)
  (setq ruta (getfiled "Tabla de colores de este dibujo (.HCF de HYPACK)" (memo:tc-ultima) "hcf" 0))
  (if ruta
    (if (= (type (setq r (memo:tc-leer-archivo ruta))) 'STR)
      (princ (strcat "\n" (vl-filename-base ruta) ".HCF no es una tabla de colores: " r "."))
      (memo:tc-poner ruta))))

;; Lista de bandas en la ventana de texto
;; Una línea por banda: "  1. menos de -1.00   RGB 255,0,255"
(defun tcolor:renglones (/ i ant n r)
  (setq i 1 ant nil n (length (memo:tc-bandas)))
  (foreach x (memo:tc-bandas)
    (setq r (cons (strcat (if (< i 10) " " "") (itoa i) ". "
      (cond ((null ant) (strcat "menos de " (rtos (car x) 2 2)))
            ((= i n) (strcat (rtos ant 2 2) " o más"))
            (T (strcat (rtos ant 2 2) " a " (rtos (car x) 2 2))))
      "   RGB " (itoa (car (cadr x))) "," (itoa (cadr (cadr x))) "," (itoa (caddr (cadr x)))) r))
    (setq ant (car x) i (1+ i)))
  (reverse r))

(defun tcolor:lista ()
  (foreach s (tcolor:renglones) (princ (strcat "\n  " s)))
  (princ (strcat "\n  (" (if (memo:tc-profundidad-p) "profundidad: Z negativa = hondo" "cota: Z tal cual") ")")))

;; Leyenda: un cuadro de color y el rango de cada banda (los cuadros son
;; polilíneas gruesas: se rellenan igual en AutoCAD y ZWCAD)
(defun tcolor:leyenda (/ p h d y i ant n txt)
  (setq d (* 2.5 (max 1.0 (getvar "DIMSCALE"))))
  (if (setq p (getpoint "\nEsquina de arriba a la izquierda de la leyenda: "))
    (progn
      (setq h (cond ((getdist p (strcat "\nAltura del texto <" (rtos d 2 2) ">: "))) (d))
            y (cadr p) i 1 ant nil n (length (memo:tc-bandas)))
      (entmake (list '(0 . "TEXT") '(8 . "LEYENDA_TABLA") '(62 . 7) (list 10 (car p) (+ y (* 0.6 h)) 0.0) (cons 40 h)
        (cons 1 (strcat "TABLA " (strcase (memo:tc-nombre)) (if (memo:tc-profundidad-p) " (PROFUNDIDAD)" " (COTA)")))
        (cons 7 (getvar "TEXTSTYLE"))))
      (foreach x (memo:tc-bandas)
        (setq y (- y (* 1.6 h)))
        (entmake (list '(0 . "LWPOLYLINE") '(100 . "AcDbEntity") '(8 . "LEYENDA_TABLA") '(62 . 256)
          (cons 420 (memo:tc-420 (cadr x))) '(100 . "AcDbPolyline") '(90 . 2) '(70 . 0) (cons 43 (* 1.2 h))
          (list 10 (car p) (+ y (* 0.6 h))) (list 10 (+ (car p) (* 2 h)) (+ y (* 0.6 h)))))
        (setq txt (cond ((null ant) (strcat "< " (rtos (car x) 2 2)))
                        ((= i n) (strcat ">= " (rtos ant 2 2)))
                        (T (strcat (rtos ant 2 2) " - " (rtos (car x) 2 2)))))
        (entmake (list '(0 . "TEXT") '(8 . "LEYENDA_TABLA") '(62 . 7) (list 10 (+ (car p) (* 2.6 h)) (+ y (* 0.1 h)) 0.0)
          (cons 40 h) (cons 1 txt) (cons 7 (getvar "TEXTSTYLE"))))
        (setq ant (car x) i (1+ i)))
      (princ (strcat "\nLeyenda de " (itoa n) " bandas en la capa LEYENDA_TABLA.")))))

;; Rango de la tabla de ahora: (mínimo máximo intervalo decimales)
(defun tcolor:actual (/ b v0 paso)
  (setq b (memo:tc-bandas) v0 (caar b) paso (- (car (cadr b)) v0))
  (list v0 (car (nth (- (length b) 2) b)) paso (memo:tc-decimales (abs paso))))

;; Qué saldría con ese rango: texto para el cuadro o la línea de comandos
(defun tcolor:info-rango (v0 vm paso / r d)
  (cond
    ((not (and v0 vm paso)) "Escriba números en mínimo, máximo e intervalo.")
    ((= (type (setq r (memo:tc-valores v0 vm paso))) 'STR) (strcat "No se puede: " r "."))
    (T (setq d (memo:tc-decimales paso))
       (strcat (itoa (length (car r))) " bandas de " (rtos v0 2 d) " a " (rtos (cadr r) 2 d) " cada " (rtos paso 2 d)
               (if (equal (cadr r) vm 1e-9) "" " (máximo ajustado al intervalo)")))))

;; Guarda la tabla con el rango nuevo (mismo estilo de colores) como otro
;; .HCF y la deja en uso. Devuelve T, o nil si no se guardó.
(defun tcolor:guardar-rango (v0 vm paso / r d bandas ruta f nombre)
  (if (= (type (setq r (memo:tc-valores v0 vm paso))) 'STR)
    (progn (princ (strcat "\nNo se cambió el rango: " r ".")) nil)
    (progn
      (setq d (memo:tc-decimales paso))
      (if (not (equal (cadr r) vm 1e-9))
        (princ (strcat "\nEl máximo queda en " (rtos (cadr r) 2 d) " (múltiplo del intervalo).")))
      (setq vm (cadr r) bandas (memo:tc-estirar (memo:tc-bandas) (car r))
            nombre (strcat (vl-filename-directory (memo:tc-ruta)) "\\" (memo:tc-nombre) " " (rtos v0 2 d) " a " (rtos vm 2 d) ".hcf"))
      (princ (strcat "\n" (itoa (length bandas)) " bandas de " (rtos v0 2 d) " a " (rtos vm 2 d) " cada " (rtos paso 2 d) "."))
      (setq ruta (getfiled "Guardar la tabla con el rango nuevo" nombre "hcf" 1))
      (cond
        ((null ruta) (princ "\nNo se guardó; la tabla sigue igual.") nil)
        ((setq f (open ruta "w"))
          (foreach s (memo:tc-texto bandas v0 vm paso (memo:tc-cola (memo:tc-ruta))) (write-line s f))
          (close f)
          (memo:tc-poner ruta)
          T)
        (T (princ (strcat "\nNo se pudo escribir " ruta ".")) nil)))))

;; Rango en la línea de comandos
(defun tcolor:rango (/ a v0 vm paso d)
  (setq a (tcolor:actual) v0 (car a) vm (cadr a) paso (caddr a) d (cadddr a))
  (princ (strcat "\nRango de ahora: de " (rtos v0 2 d) " a " (rtos vm 2 d) " cada " (rtos paso 2 d)
                 " (" (itoa (length (memo:tc-bandas))) " bandas). Los colores se reparten en el rango nuevo."))
  (setq v0 (cond ((getreal (strcat "\nMínimo <" (rtos v0 2 d) ">: "))) (v0))
        vm (cond ((getreal (strcat "\nMáximo <" (rtos vm 2 d) ">: "))) (vm))
        paso (cond ((getreal (strcat "\nIntervalo <" (rtos paso 2 d) ">: "))) (paso)))
  (if (tcolor:guardar-rango v0 vm paso) (tcolor:estado)))

;;; ---------------------------------------------------------------------
;;; Cuadro de diálogo (TCOLOR). En la línea de comandos: -TCOLOR
;;; ---------------------------------------------------------------------
(defun tcolor:dcl (/ ruta f)
  (setq ruta (vl-filename-mktemp "tcolor" nil ".dcl"))
  (if (setq f (open ruta "w"))
    (progn
      (foreach s (list
        "tcolor : dialog { label = \"TCOLOR - Tabla de colores (.HCF de HYPACK)\";"
        "  : boxed_column { label = \"Tabla\";"
        "    : text { key = \"tabla\"; width = 62; }"
        "    : text { key = \"ruta\"; width = 62; }"
        "    : row { : button { key = \"elegir\"; label = \"Elegir tabla .HCF...\"; }"
        "            : button { key = \"defecto\"; label = \"Asignarla por defecto\"; }"
        "            : button { key = \"volver\"; label = \"Usar la de por defecto\"; } }"
        "    : text { key = \"pordefecto\"; width = 62; } }"
        "  : boxed_column { label = \"Rango (el mismo estilo de colores repartido en el rango nuevo)\";"
        "    : row {"
        "      : edit_box { key = \"vmin\"; label = \"Minimo\"; edit_width = 8; }"
        "      : edit_box { key = \"vmax\"; label = \"Maximo\"; edit_width = 8; }"
        "      : edit_box { key = \"paso\"; label = \"Intervalo\"; edit_width = 8; } }"
        "    : text { key = \"info\"; width = 62; }"
        "    : row { : button { key = \"rango\"; label = \"Guardar como tabla nueva...\"; }"
        "            : spacer { width = 20; } } }"
        "  : boxed_column { label = \"Uso\";"
        "    : popup_list { key = \"zmode\"; label = \"Z de los objetos\"; width = 50; }"
        "    : toggle { key = \"usar\"; label = \"Los comandos colorean con esta tabla (COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC, ECN)\"; } }"
        "  : list_box { key = \"bandas\"; label = \"Bandas\"; height = 14; width = 62; fixed_width_font = true; }"
        "  : row {"
        "    : button { key = \"leyenda\"; label = \"Dibujar leyenda <\"; }"
        "    : button { key = \"accept\"; label = \"Aceptar\"; is_default = true; }"
        "    : button { key = \"cancel\"; label = \"Cancelar\"; is_cancel = true; } }"
        "}") (write-line s f))
      (close f)
      ruta)))

(defun tcolor:num (k) (distof (vl-string-translate "," "." (get_tile k)) 2))

(defun tcolor:ver-rango ()
  (set_tile "info" (tcolor:info-rango (tcolor:num "vmin") (tcolor:num "vmax") (tcolor:num "paso"))))

;; Llena el cuadro con la tabla de ahora y los ajustes (zmode usar) que se
;; llevan en el cuadro
(defun tcolor:llenar (zmode usar / a d)
  (set_tile "tabla" (strcat "Tabla: " (memo:tc-resumen)))
  (set_tile "ruta" (if (= (memo:tc-ruta) "") "Elija una tabla .HCF (se hace en el Editor Tabla Color de HYPACK)." (memo:tc-ruta)))
  (set_tile "pordefecto" (strcat "Por defecto (dibujos sin tabla propia): "
                                 (tcolor:defecto)))
  (if (not (memo:tc-propia-p)) (mode_tile "volver" 1))
  (if (= (memo:tc-ruta) "") (mode_tile "defecto" 1))
  (start_list "zmode") (add_list "Profundidad: Z negativa = hondo") (add_list "Cota: Z tal cual") (end_list)
  (set_tile "zmode" zmode)
  (set_tile "usar" usar)
  (start_list "bandas")
  (if (memo:tc-bandas) (foreach s (tcolor:renglones) (add_list s)))
  (end_list)
  (if (memo:tc-bandas)
    (progn
      (setq a (tcolor:actual) d (cadddr a))
      (set_tile "vmin" (rtos (car a) 2 d)) (set_tile "vmax" (rtos (cadr a) 2 d)) (set_tile "paso" (rtos (caddr a) 2 d))
      (tcolor:ver-rango))
    (foreach k '("vmin" "vmax" "paso" "rango" "leyenda" "usar") (mode_tile k 1))))

;; Lo que el usuario dejó en Z y Usar (variables de tcolor:dialogo)
(defun tcolor:ui () (setq zmode (get_tile "zmode") usar (get_tile "usar")))

(defun tcolor:dialogo (/ dcl id code zmode usar r)
  (memo:tc-olvidar)
  (setq zmode (if (memo:tc-profundidad-p) "0" "1")
        usar (if (= (memo:tc-usar) "Si") "1" "0")
        dcl (tcolor:dcl) code 2)
  (if (or (null dcl) (< (setq id (load_dialog dcl)) 0))
    (progn (princ "\nNo se pudo abrir el cuadro; use -TCOLOR.") (c:-TCOLOR))
    (progn
      (while (> code 1)
        (if (not (new_dialog "tcolor" id)) (setq code 0)
          (progn
            (tcolor:llenar zmode usar)
            (action_tile "vmin" "(tcolor:ver-rango)")
            (action_tile "vmax" "(tcolor:ver-rango)")
            (action_tile "paso" "(tcolor:ver-rango)")
            (action_tile "elegir" "(tcolor:ui)(done_dialog 2)")
            (action_tile "rango" "(tcolor:ui)(setq r (list (tcolor:num \"vmin\") (tcolor:num \"vmax\") (tcolor:num \"paso\")))(done_dialog 3)")
            (action_tile "leyenda" "(tcolor:ui)(done_dialog 4)")
            (action_tile "defecto" "(tcolor:ui)(done_dialog 5)")
            (action_tile "volver" "(done_dialog 6)")
            (action_tile "accept" "(tcolor:ui)(done_dialog 1)")
            (action_tile "cancel" "(done_dialog 0)")
            (setq code (start_dialog))
            (cond
              ((= code 2) (tcolor:elegir) (if (memo:tc-bandas) (setq usar "1")))
              ((= code 3)
                (if (and (car r) (cadr r) (caddr r))
                  (if (tcolor:guardar-rango (car r) (cadr r) (caddr r)) (setq usar "1"))
                  (alert "Escriba números en mínimo, máximo e intervalo.")))
              ((= code 4)
                (memo:tc-poner-z (/= zmode "1"))
                (tcolor:leyenda))
              ((= code 5)
                (memo:tc-poner-z (/= zmode "1"))
                (memo:tc-poner-usar (and (= usar "1") (memo:tc-bandas)))
                (memo:tc-asignar-defecto)
                (princ (strcat "\n" (memo:tc-nombre) " queda por defecto para los dibujos sin tabla propia.")))
              ((= code 6)
                (memo:tc-quitar-propia)
                (setq zmode (if (memo:tc-profundidad-p) "0" "1") usar (if (= (memo:tc-usar) "Si") "1" "0"))
                (princ "\nEste dibujo usa la tabla por defecto."))))))
      (unload_dialog id)
      (vl-file-delete dcl)
      (if (= code 1)
        (progn
          (memo:tc-poner-z (/= zmode "1"))
          (memo:tc-poner-usar (and (= usar "1") (memo:tc-bandas)))
          (tcolor:estado))))))

(defun c:TCOLOR () (tcolor:dialogo) (princ))

(defun c:-TCOLOR (/ op)
  (memo:tc-olvidar)
  (tcolor:estado)
  (while
    (progn
      (initget "Tabla Rango Z Usar Lista Leyenda Defecto")
      (setq op (getkword (strcat "\n[Tabla/Rango/Z " (if (memo:tc-profundidad-p) "Profundidad" "Cota")
                                 "/Usar " (memo:tc-usar)
                                 "/Lista/Leyenda/Defecto] <salir>: "))))
    (cond
      ((= op "Tabla") (tcolor:elegir) (tcolor:estado))
      ((= op "Defecto")
        (initget "Asignar Volver")
        (if (= (getkword "\n[Asignar esta tabla por defecto/Volver a la de por defecto en este dibujo] <Asignar>: ") "Volver")
          (memo:tc-quitar-propia)
          (if (= (memo:tc-ruta) "") (princ "\nPrimero elija la tabla (opción Tabla).") (memo:tc-asignar-defecto)))
        (tcolor:estado))
      ((= op "Z")
        (initget "Profundidad Cota")
        (memo:tc-poner-z
          (/= (getkword "\nZ de los objetos [Profundidad (Z negativa = hondo)/Cota (Z tal cual)] <Profundidad>: ") "Cota"))
        (tcolor:estado))
      ((= op "Usar")
        (cond
          ((= (memo:tc-usar) "Si") (memo:tc-poner-usar nil))
          ((memo:tc-bandas) (memo:tc-poner-usar T))
          (T (tcolor:elegir)))
        (tcolor:estado))
      ((null (memo:tc-bandas)) (princ "\nPrimero elija la tabla (opción Tabla)."))
      ((= op "Rango") (tcolor:rango))
      ((= op "Lista") (tcolor:lista))
      ((= op "Leyenda") (tcolor:leyenda))))
  (princ))

(princ)

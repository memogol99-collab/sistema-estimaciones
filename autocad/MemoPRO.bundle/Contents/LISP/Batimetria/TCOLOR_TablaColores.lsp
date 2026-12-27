;;; MemoPRO 3.2.19 - archivo generado por construir_bundle.py
;;; Origen: @fuente/TCOLOR_TablaColores.lsp

;;; =====================================================================
;;; TCOLOR - Tabla de colores de MemoPRO (formato .HCF de HYPACK)
;;; La tabla que se elige aquí la usan todos los comandos que colorean por
;;; elevación o profundidad: COLZ, XYZ-Tools (IXYZ), MALLA-PUNTOS, CPEC y ECN.
;;; Funciones de la tabla: MEMO_Lib (memo:tc-...).
;;; =====================================================================

(defun tcolor:estado ()
  (princ (strcat "\nTabla de colores: " (memo:tc-resumen)))
  (if (and (/= (memo:tc-ruta) "") (null (memo:tc-bandas)))
    (princ (strcat "\n  " (memo:tc-ruta) ": " (memo:tc-leer-archivo (memo:tc-ruta)))))
  (princ (strcat "\nLos comandos colorean con la tabla: " (if (memo:tc-usar-p) "Si" "No")
                 " (COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC, ECN)")))

(defun tcolor:elegir (/ ruta r)
  (setq ruta (getfiled "Tabla de colores (.HCF de HYPACK)" (memo:tc-ruta) "hcf" 0))
  (if ruta
    (if (= (type (setq r (memo:tc-leer-archivo ruta))) 'STR)
      (princ (strcat "\n" (vl-filename-base ruta) ".HCF no es una tabla de colores: " r "."))
      (progn
        (setenv "MEMO_CCN_HCF" ruta)
        (setenv "MEMO_TABLA_USAR" "Si")
        (memo:tc-olvidar)))))

;; Lista de bandas en la ventana de texto
(defun tcolor:lista (/ b i ant)
  (setq i 1 ant nil)
  (foreach x (memo:tc-bandas)
    (princ (strcat "\n  " (if (< i 10) " " "") (itoa i) ". "
      (cond ((null ant) (strcat "menos de " (rtos (car x) 2 2)))
            ((= i (length (memo:tc-bandas))) (strcat (rtos ant 2 2) " o más"))
            (T (strcat (rtos ant 2 2) " a " (rtos (car x) 2 2))))
      "   RGB " (itoa (car (cadr x))) "," (itoa (cadr (cadr x))) "," (itoa (caddr (cadr x)))))
    (setq ant (car x) i (1+ i)))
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

(defun c:TCOLOR (/ op)
  (memo:tc-olvidar)
  (tcolor:estado)
  (while
    (progn
      (initget "Tabla Z Usar Lista Leyenda")
      (setq op (getkword (strcat "\n[Tabla/Z " (if (memo:tc-profundidad-p) "Profundidad" "Cota")
                                 "/Usar " (if (= (getenv "MEMO_TABLA_USAR") "Si") "Si" "No")
                                 "/Lista/Leyenda] <salir>: "))))
    (cond
      ((= op "Tabla") (tcolor:elegir) (tcolor:estado))
      ((= op "Z")
        (initget "Profundidad Cota")
        (setenv "MEMO_TABLA_Z"
          (cond ((getkword "\nZ de los objetos [Profundidad (Z negativa = hondo)/Cota (Z tal cual)] <Profundidad>: "))
                ("Profundidad")))
        (tcolor:estado))
      ((= op "Usar")
        (cond
          ((= (getenv "MEMO_TABLA_USAR") "Si") (setenv "MEMO_TABLA_USAR" "No"))
          ((memo:tc-bandas) (setenv "MEMO_TABLA_USAR" "Si"))
          (T (tcolor:elegir)))
        (tcolor:estado))
      ((null (memo:tc-bandas)) (princ "\nPrimero elija la tabla (opción Tabla)."))
      ((= op "Lista") (tcolor:lista))
      ((= op "Leyenda") (tcolor:leyenda))))
  (princ))

(princ)

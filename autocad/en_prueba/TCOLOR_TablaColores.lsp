;;; =====================================================================
;;; TCOLOR v1.2 (PRUEBA, archivo solo): tabla de colores de MemoPRO
;;; Generado por herramientas/armar_tcolor_prueba.py desde fuente/.
;;; Cárguelo con APPLOAD. Trae lo que necesita de MEMO_Lib (funciones
;;; memo:tc-...), así que funciona con o sin MemoPRO cargado.
;;; TCOLOR: cuadro de diálogo.  -TCOLOR: [Tabla/Rango/Z/Usar/Lista/Leyenda]
;;; =====================================================================

;; igual que en MEMO_Lib
(defun memo:split (txt sep / pos res)
  (while (setq pos (vl-string-search sep txt))
    (setq res (cons (substr txt 1 pos) res)
          txt (substr txt (+ pos 1 (strlen sep))))
  )
  (reverse (cons txt res))
)
;; igual que en MEMO_Lib
(defun memo:reemplazar (txt viejo nuevo / pos res)
  (setq res "")
  (while (setq pos (vl-string-search viejo txt))
    (setq res (strcat res (substr txt 1 pos) nuevo)
          txt (substr txt (+ pos 1 (strlen viejo)))))
  (strcat res txt)
)

;;; ---------------------------------------------------------------------
;;; Tabla de colores de MemoPRO (formato .HCF de HYPACK)
;;; La elige TCOLOR y la usan todos los comandos que colorean por
;;; elevación (COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC, ECN).
;;; La tabla es de cada dibujo (cada uno tiene su rango de elevaciones y se
;;; puede trabajar con varios a la vez): se guarda en el dibujo, en el
;;; diccionario MEMO_TCOLOR, y viaja con el DWG:
;;;   RUTA  ruta del .HCF
;;;   HCF   copia de sus renglones (si el archivo ya no está, se usa ésta)
;;;   USAR  "Si": los comandos colorean con la tabla
;;;   Z     "Profundidad" (Z negativa = hondo, de fábrica) o "Cota"
;;; Un dibujo sin tabla propia usa la tabla por defecto, guardada en el
;;; registro (MEMO_CCN_HCF, MEMO_TABLA_USAR, MEMO_TABLA_Z: los mismos
;;; nombres de antes, así la tabla que ya se usaba queda por defecto).
;;; Elegir, cambiar el rango, Z o Usar en TCOLOR lo guarda en el dibujo;
;;; "Por defecto" la asigna para los dibujos sin tabla propia.
;;; .HCF: N, mínimo, máximo, intervalo y N renglones "valor color": el 1º
;;; es la banda de abajo (< valor), cada uno pinta desde el valor anterior
;;; hasta el suyo y el último (máximo + 0.01) es la de arriba. Color:
;;; COLORREF de Windows (rojo + verde*256 + azul*65536).
;;; ---------------------------------------------------------------------
(setq memo:*tc-cache* nil)

(defun memo:tc-dic (crear / d)
  (cond
    ((cdr (assoc -1 (dictsearch (namedobjdict) "MEMO_TCOLOR"))))
    ((and crear (setq d (entmakex '((0 . "DICTIONARY") (100 . "AcDbDictionary")))))
      (dictadd (namedobjdict) "MEMO_TCOLOR" d)
      d)))

;; Renglones (grupos 1) de una clave del dibujo, o nil
(defun memo:tc-lineas (k / d r)
  (if (setq d (memo:tc-dic nil))
    (foreach x (dictsearch d k) (if (= (car x) 1) (setq r (cons (cdr x) r)))))
  (reverse r))
;; ¿Este dibujo tiene su propia tabla?
(defun memo:tc-propia-p (/ r) (setq r (car (memo:tc-lineas "RUTA"))) (and r (/= r "")))
(setq memo:*tc-env* '(("RUTA" . "MEMO_CCN_HCF") ("USAR" . "MEMO_TABLA_USAR") ("Z" . "MEMO_TABLA_Z")))
;; Ajuste de la tabla: el del dibujo si tiene la suya, si no el de por defecto
(defun memo:tc-get (k)
  (if (memo:tc-propia-p) (car (memo:tc-lineas k)) (getenv (cdr (assoc k memo:*tc-env*)))))

;; Guarda en el dibujo una clave con un texto o una lista de textos
(defun memo:tc-put (k v / d x)
  (if (setq d (memo:tc-dic T))
    (progn
      (if (setq x (dictremove d k)) (entdel x))
      (dictadd d k (entmakex (append '((0 . "XRECORD") (100 . "AcDbXrecord"))
                                     (mapcar '(lambda (s) (cons 1 s)) (if (listp v) v (list v))))))
      v)))

(defun memo:tc-ruta () (cond ((memo:tc-get "RUTA")) ("")))
(defun memo:tc-profundidad-p () (/= (memo:tc-get "Z") "Cota"))
(defun memo:tc-usar () (cond ((memo:tc-get "USAR")) ("No")))
;; Antes de cambiar algo en un dibujo que usa la de por defecto, la copia
;; al dibujo: lo que se cambia queda en este dibujo, no en los demás
(defun memo:tc-hacer-propia (/ r u z)
  (if (and (not (memo:tc-propia-p)) (/= (memo:tc-ruta) ""))
    (progn
      (setq r (memo:tc-ruta) u (memo:tc-usar) z (memo:tc-profundidad-p))
      (memo:tc-put "RUTA" r)
      (memo:tc-put "HCF" (cond ((memo:tc-archivo r)) ("")))
      (memo:tc-put "USAR" u)
      (memo:tc-put "Z" (if z "Profundidad" "Cota"))
      (memo:tc-olvidar))))
;; Si no cambia nada, no se toca (el dibujo sigue con la de por defecto)
(defun memo:tc-poner-usar (si)
  (if (/= (memo:tc-usar) (if si "Si" "No"))
    (progn (memo:tc-hacer-propia) (memo:tc-put "USAR" (if si "Si" "No")))))
(defun memo:tc-poner-z (profundidad)
  (if (not (eq (memo:tc-profundidad-p) (and profundidad T)))
    (progn (memo:tc-hacer-propia) (memo:tc-put "Z" (if profundidad "Profundidad" "Cota")))))
;; Para proponer al elegir: la de ahora, si no la de por defecto
(defun memo:tc-ultima () (cond ((/= (memo:tc-ruta) "") (memo:tc-ruta)) ((getenv "MEMO_CCN_HCF")) ("")))

;; La tabla de este dibujo (con su Z y Usar) queda por defecto para los
;; dibujos sin tabla propia
(defun memo:tc-asignar-defecto ()
  (setenv "MEMO_CCN_HCF" (memo:tc-ruta))
  (setenv "MEMO_TABLA_USAR" (memo:tc-usar))
  (setenv "MEMO_TABLA_Z" (if (memo:tc-profundidad-p) "Profundidad" "Cota")))

;; Este dibujo deja su tabla y vuelve a la de por defecto
(defun memo:tc-quitar-propia (/ d)
  (if (setq d (memo:tc-dic nil))
    (foreach k '("RUTA" "HCF" "USAR" "Z")
      (setq k (dictremove d k))
      (if k (entdel k))))
  (memo:tc-olvidar))

;; Renglones de un archivo, o nil
(defun memo:tc-archivo (ruta / f s r)
  (if (and ruta (/= ruta "") (setq f (open ruta "r")))
    (progn
      (while (setq s (read-line f)) (setq r (cons s r)))
      (close f)
      (reverse r))))

;; Este dibujo usa la tabla ruta (ya revisada): la guarda con su copia y la usa
(defun memo:tc-poner (ruta)
  (memo:tc-hacer-propia)
  (memo:tc-put "RUTA" ruta)
  (memo:tc-put "HCF" (memo:tc-archivo ruta))
  (memo:tc-put "USAR" "Si")
  (memo:tc-olvidar))

;; Renglones de un .HCF -> ((valor (r g b)) ...), o un texto con el problema
(defun memo:tc-leer (renglones / n l p v c bandas ant)
  (setq l renglones n (distof (vl-string-trim " \t" (if (car l) (car l) "")) 2))
  (if (or (null n) (/= n (fix n)) (< n 3))
    "el primer renglón no es el número de bandas"
    (progn
      (setq l (cdr (cdddr l)))
      (repeat (fix n)
        (setq p (memo:split (vl-string-trim " \t" (memo:reemplazar (if (car l) (car l) "") "\t" " ")) " ")
              p (vl-remove "" p) l (cdr l)
              v (if (car p) (distof (car p) 2)) c (if (cadr p) (distof (cadr p) 2)))
        (if (and v c (= c (fix c)) (>= c 0) (< c 16777216) (or (null ant) (> v ant)))
          (setq bandas (cons (list v (list (rem (fix c) 256) (rem (/ (fix c) 256) 256) (rem (/ (fix c) 65536) 256))) bandas)
                ant v)
          (setq n 0)))
      (if (= n 0) "un renglón de color no es \"valor color\" o no va de menor a mayor" (reverse bandas)))))

(defun memo:tc-leer-archivo (ruta / l)
  (if (setq l (memo:tc-archivo ruta)) (memo:tc-leer l) "no se pudo abrir"))

;; Bandas de la tabla de este dibujo (se leen una vez por dibujo y ruta), o
;; nil. Si el .HCF ya no está, la copia guardada en el dibujo.
(defun memo:tc-bandas (/ r k)
  (setq k (list (getvar "DWGPREFIX") (getvar "DWGNAME") (memo:tc-ruta)))
  (if (not (equal (car memo:*tc-cache*) k))
    (setq r (if (= (caddr k) "") "" (memo:tc-leer-archivo (caddr k)))
          r (if (and (= (type r) 'STR) (memo:tc-lineas "HCF")) (memo:tc-leer (memo:tc-lineas "HCF")) r)
          memo:*tc-cache* (list k (if (listp r) r))))
  (cadr memo:*tc-cache*))

(defun memo:tc-olvidar () (setq memo:*tc-cache* nil))

;; ¿Los comandos colorean con la tabla?
(defun memo:tc-usar-p () (and (= (memo:tc-usar) "Si") (memo:tc-bandas)))

(defun memo:tc-nombre () (vl-filename-base (memo:tc-ruta)))

;; Número de banda (1 = la de abajo) de una Z, como en HYPACK
(defun memo:tc-banda (z / d b i n)
  (setq d (if (memo:tc-profundidad-p) (- z) z) b (memo:tc-bandas) n (length b) i 1)
  (if (< d (caar b))
    1
    (progn
      (setq b (cdr b) i 2)
      (while (and (< i n) (>= d (caar b))) (setq b (cdr b) i (1+ i)))
      i)))

;; Color (r g b) de una Z con la tabla
(defun memo:tc-rgb (z) (cadr (nth (1- (memo:tc-banda z)) (memo:tc-bandas))))
;; Lugar (1 = la Z más baja) de la banda de una Z en memo:tc-clases
(defun memo:tc-indice-z (z)
  (if (memo:tc-profundidad-p) (- (1+ (length (memo:tc-bandas))) (memo:tc-banda z)) (memo:tc-banda z)))

;; Pone el color verdadero rgb a una entidad (y a sus atributos)
(defun memo:tc-colorear (e rgb / d)
  (entmod (memo:tc-color-data (entget e) rgb))
  (if (= (cdr (assoc 66 (entget e))) 1)
    (progn
      (setq d (entnext e))
      (while (and d (= (cdr (assoc 0 (entget d))) "ATTRIB"))
        (entmod (memo:tc-color-data (entget d) rgb))
        (setq d (entnext d)))))
  (entupd e))

;; Quita el color verdadero (para volver a un color de índice o PorCapa)
(defun memo:tc-quitar-420 (e aci / o)
  (if (assoc 420 (entget e))
    (progn
      (setq o (vl-catch-all-apply 'vlax-ename->vla-object (list e)))
      (if (not (vl-catch-all-error-p o)) (vl-catch-all-apply 'vla-put-color (list o (if aci aci 256)))))))

;; Color verdadero (grupo 420: rojo*65536 + verde*256 + azul)
(defun memo:tc-420 (rgb) (+ (* 65536 (car rgb)) (* 256 (cadr rgb)) (caddr rgb)))

;; Datos de una entidad con ese color verdadero (quita 62 y 420 de antes)
(defun memo:tc-color-data (d rgb)
  (append (vl-remove-if '(lambda (x) (member (car x) '(62 420 430))) d)
          (list '(62 . 256) (cons 420 (memo:tc-420 rgb)))))

;; Clases en Z (nombre bajo alto rgb [UNDER/OVER]), de la Z menor a la mayor,
;; para comandos que trabajan con intervalos de cota: <prefijo>_BAJO (abierta
;; abajo), <prefijo>_01, _02... y <prefijo>_ALTO (abierta arriba). Con
;; Profundidad las bandas se voltean. Los límites se corren un pelo para que
;; una Z justo en el límite caiga en la misma banda que en HYPACK.
(defun memo:tc-clases (prefijo / b n i ant r e k)
  (setq b (memo:tc-bandas) n (length b) i 1 e 1e-9)
  (foreach x b
    (setq r (cons
      (if (memo:tc-profundidad-p)
        (cond ((= i 1) (list nil (- (car x)) 1e99 (cadr x) 'OVER))
              ((= i n) (list nil -1e99 (+ (- ant) e) (cadr x) 'UNDER))
              (T (list nil (+ (- (car x)) e) (+ (- ant) e) (cadr x))))
        (cond ((= i 1) (list nil -1e99 (car x) (cadr x) 'UNDER))
              ((= i n) (list nil (- ant e) 1e99 (cadr x) 'OVER))
              ((= i (1- n)) (list nil ant (- (car x) e) (cadr x)))
              (T (list nil ant (car x) (cadr x)))))
      r))
    (setq ant (car x) i (1+ i)))
  (if (not (memo:tc-profundidad-p)) (setq r (reverse r)))
  (setq k -1)
  (mapcar
    '(lambda (c)
       (setq k (1+ k))
       (cons (strcat prefijo "_" (cond ((= k 0) "BAJO") ((= k (1- n)) "ALTO") ((< k 10) (strcat "0" (itoa k))) (T (itoa k))))
             (cdr c)))
    r))

;; Los comandos con lista de colores (XYZ-Tools, COLZ) ponen la tabla al
;; abrir su cuadro sólo si se eligió o cambió desde la última vez, para no
;; deshacer lo que el usuario escogió en ese cuadro.
(setq memo:*tc-vistos* nil)
(defun memo:tc-estado () (list (getvar "DWGPREFIX") (getvar "DWGNAME") (memo:tc-ruta) (memo:tc-usar) (memo:tc-get "Z")))
(defun memo:tc-nuevo-p (quien / a)
  (setq a (assoc quien memo:*tc-vistos*))
  (if (equal (cdr a) (memo:tc-estado))
    nil
    (progn
      (setq memo:*tc-vistos* (cons (cons quien (memo:tc-estado)) (vl-remove a memo:*tc-vistos*)))
      (memo:tc-usar-p))))

;; --- Cambiar el rango con el mismo estilo de colores (TCOLOR, Rango) ---

;; Renglones del .HCF que van después de las bandas (las 5 zonas y los
;; colores personales de HYPACK), tal cual, o nil
(defun memo:tc-cola (ruta / f s r n i)
  (if (and ruta (setq f (open ruta "r")))
    (progn
      (while (setq s (read-line f)) (setq r (cons s r)))
      (close f)
      (setq r (reverse r) n (distof (vl-string-trim " \t" (if (car r) (car r) "")) 2))
      (if (and n (> (length r) (+ 4 (fix n))))
        (progn (setq i (+ 4 (fix n))) (repeat i (setq r (cdr r))) r)))))

;; Decimales para escribir el intervalo sin perderlo (2 a 4)
(defun memo:tc-decimales (paso / d)
  (setq d 2)
  (while (and (< d 4) (> (abs (- (* paso (expt 10.0 d)) (fix (+ 0.5 (* paso (expt 10.0 d)))))) 1e-6))
    (setq d (1+ d)))
  d)

;; Valores de las bandas de vmin a vmax cada paso, como HYPACK: vmin,
;; vmin+paso... vmax y vmax+0.01. El máximo se ajusta a un múltiplo del
;; intervalo. Devuelve (valores vmax) o un texto con el problema.
(defun memo:tc-valores (vmin vmax paso / k vals i v)
  (cond
    ((not (> paso 0)) "el intervalo debe ser mayor que cero")
    ((not (> vmax vmin)) "el máximo debe ser mayor que el mínimo")
    ((> (setq k (fix (+ 0.5 (/ (- vmax vmin) paso)))) 254) "serían más de 256 bandas; use un intervalo mayor")
    (T
      (if (< k 1) (setq k 1))
      (setq vmax (+ vmin (* k paso)) vals (list vmin) i 1)
      (repeat k
        ;; -1 + 5*0.2 da -0.0000000000000002: que sea 0
        (setq v (+ vmin (* i paso)) vals (cons (if (< (abs v) (* paso 1e-6)) 0.0 v) vals) i (1+ i)))
      (list (reverse (cons (+ vmax 0.01) vals)) vmax))))

;; Las bandas de la tabla con valores nuevos: los colores de la tabla se
;; reparten en las bandas nuevas (el mismo estilo, de la primera a la última)
(defun memo:tc-estirar (bandas valores / n m j u k f a b)
  (setq n (length bandas) m (length valores) j 0)
  (mapcar
    '(lambda (v)
       (setq u (if (> m 1) (/ (* j (1- n)) (float (1- m))) 0.0)
             k (min (fix u) (- n 2)) f (- u k)
             a (cadr (nth k bandas)) b (cadr (nth (1+ k) bandas)) j (1+ j))
       (list v (mapcar '(lambda (x y) (fix (+ 0.5 x (* f (- y x))))) a b)))
    valores))

;; Renglones de un .HCF (cola = zonas y colores personales; nil = las hace)
(defun memo:tc-texto (bandas vmin vmax paso cola / d n k zonas)
  (setq d (memo:tc-decimales paso) n (length bandas))
  (if (null cola)
    (progn
      (setq k 0)
      (repeat 5
        (setq zonas (cons (itoa (memo:tc-ref (cadr (nth (fix (+ 0.5 (* k (/ (1- n) 4.0)))) bandas)))) zonas) k (1+ k)))
      (setq cola (append '("0" "0") (reverse zonas)))
      (repeat 16 (setq cola (append cola '("16777215"))))))
  (append
    (list (itoa n) (rtos vmin 2 d) (rtos vmax 2 d) (rtos paso 2 d))
    (mapcar '(lambda (x) (strcat (rtos (car x) 2 d) " " (itoa (memo:tc-ref (cadr x))))) bandas)
    cola))

;; COLORREF de Windows (lo que guarda el .HCF): rojo + verde*256 + azul*65536
(defun memo:tc-ref (rgb) (+ (car rgb) (* 256 (cadr rgb)) (* 65536 (caddr rgb))))

;; Texto corto: "Default (37 bandas, profundidad)"
(defun memo:tc-resumen (/ b)
  (if (setq b (memo:tc-bandas))
    (strcat (memo:tc-nombre) " (" (itoa (length b)) " bandas de " (rtos (caar b) 2 2) " a "
            (rtos (car (nth (- (length b) 2) b)) 2 2) ", " (if (memo:tc-profundidad-p) "profundidad" "cota") ")"
            (if (memo:tc-propia-p) " - propia de este dibujo" " - la de por defecto"))
    "ninguna"))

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

(princ "\nTCOLOR v1.2 (prueba) cargado. Escriba TCOLOR (cuadro) o -TCOLOR (linea de comandos).")
(princ)

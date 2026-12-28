;;; =====================================================================
;;; TCOLOR v1.0 (PRUEBA, archivo solo): tabla de colores de MemoPRO
;;; Cárguelo con APPLOAD. Trae lo que necesita de MEMO_Lib (funciones
;;; memo:tc-...), así que funciona con o sin MemoPRO cargado.
;;; Comando: TCOLOR  [Tabla/Rango/Z/Usar/Lista/Leyenda]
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
;;;   MEMO_CCN_HCF    ruta de la tabla
;;;   MEMO_TABLA_USAR "Si": los comandos colorean con la tabla
;;;   MEMO_TABLA_Z    "Profundidad" (Z negativa = hondo, de fábrica) o "Cota"
;;; .HCF: N, mínimo, máximo, intervalo y N renglones "valor color": el 1º
;;; es la banda de abajo (< valor), cada uno pinta desde el valor anterior
;;; hasta el suyo y el último (máximo + 0.01) es la de arriba. Color:
;;; COLORREF de Windows (rojo + verde*256 + azul*65536).
;;; ---------------------------------------------------------------------
(setq memo:*tc-cache* nil)

(defun memo:tc-ruta () (cond ((getenv "MEMO_CCN_HCF")) ("")))
(defun memo:tc-profundidad-p () (/= (getenv "MEMO_TABLA_Z") "Cota"))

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

(defun memo:tc-leer-archivo (ruta / f s r)
  (if (and ruta (/= ruta "") (setq f (open ruta "r")))
    (progn
      (while (setq s (read-line f)) (setq r (cons s r)))
      (close f)
      (memo:tc-leer (reverse r)))
    "no se pudo abrir"))

;; Bandas de la tabla elegida (se leen una vez por ruta), o nil
(defun memo:tc-bandas (/ r)
  (if (/= (car memo:*tc-cache*) (memo:tc-ruta))
    (setq r (memo:tc-leer-archivo (memo:tc-ruta))
          memo:*tc-cache* (list (memo:tc-ruta) (if (listp r) r))))
  (cadr memo:*tc-cache*))

(defun memo:tc-olvidar () (setq memo:*tc-cache* nil))

;; ¿Los comandos colorean con la tabla?
(defun memo:tc-usar-p () (and (= (getenv "MEMO_TABLA_USAR") "Si") (memo:tc-bandas)))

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
(defun memo:tc-estado () (list (memo:tc-ruta) (getenv "MEMO_TABLA_USAR") (getenv "MEMO_TABLA_Z")))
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
            (rtos (car (nth (- (length b) 2) b)) 2 2) ", " (if (memo:tc-profundidad-p) "profundidad" "cota") ")")
    "ninguna"))

;;; =====================================================================
;;; TCOLOR - Tabla de colores de MemoPRO (formato .HCF de HYPACK)
;;; Rango: el mismo estilo de colores con otro mínimo, máximo e intervalo.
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

;; Rango: mínimo, máximo e intervalo nuevos con el mismo estilo de colores.
;; Se guarda como otro .HCF (también se abre en HYPACK) y queda en uso.
(defun tcolor:rango (/ b n v0 vm paso r vals bandas ruta f d nombre)
  (setq b (memo:tc-bandas) n (length b)
        v0 (caar b) vm (car (nth (- n 2) b)) paso (- (car (cadr b)) v0)
        d (memo:tc-decimales (abs paso)))
  (princ (strcat "\nRango de ahora: de " (rtos v0 2 d) " a " (rtos vm 2 d) " cada " (rtos paso 2 d)
                 " (" (itoa n) " bandas). Los colores se reparten en el rango nuevo."))
  (setq v0 (cond ((getreal (strcat "\nMínimo <" (rtos v0 2 d) ">: "))) (v0))
        vm (cond ((getreal (strcat "\nMáximo <" (rtos vm 2 d) ">: "))) (vm))
        paso (cond ((getreal (strcat "\nIntervalo <" (rtos paso 2 d) ">: "))) (paso)))
  (if (= (type (setq r (memo:tc-valores v0 vm paso))) 'STR)
    (princ (strcat "\nNo se cambió el rango: " r "."))
    (progn
      (setq d (memo:tc-decimales paso))
      (if (not (equal (cadr r) vm 1e-9))
        (princ (strcat "\nEl máximo queda en " (rtos (cadr r) 2 d) " (múltiplo del intervalo).")))
      (setq vm (cadr r) bandas (memo:tc-estirar b (car r))
            nombre (strcat (vl-filename-directory (memo:tc-ruta)) "\\" (memo:tc-nombre) " " (rtos v0 2 d) " a " (rtos vm 2 d) ".hcf"))
      (princ (strcat "\n" (itoa (length bandas)) " bandas de " (rtos v0 2 d) " a " (rtos vm 2 d) " cada " (rtos paso 2 d) "."))
      (setq ruta (getfiled "Guardar la tabla con el rango nuevo" nombre "hcf" 1))
      (cond
        ((null ruta) (princ "\nNo se guardó; la tabla sigue igual."))
        ((setq f (open ruta "w"))
          (foreach s (memo:tc-texto bandas v0 vm paso (memo:tc-cola (memo:tc-ruta))) (write-line s f))
          (close f)
          (setenv "MEMO_CCN_HCF" ruta)
          (setenv "MEMO_TABLA_USAR" "Si")
          (memo:tc-olvidar)
          (tcolor:estado))
        (T (princ (strcat "\nNo se pudo escribir " ruta ".")))))))

(defun c:TCOLOR (/ op)
  (memo:tc-olvidar)
  (tcolor:estado)
  (while
    (progn
      (initget "Tabla Rango Z Usar Lista Leyenda")
      (setq op (getkword (strcat "\n[Tabla/Rango/Z " (if (memo:tc-profundidad-p) "Profundidad" "Cota")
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
      ((= op "Rango") (tcolor:rango))
      ((= op "Lista") (tcolor:lista))
      ((= op "Leyenda") (tcolor:leyenda))))
  (princ))

(princ "\nTCOLOR v1.0 (prueba) cargado. Escriba TCOLOR.")
(princ)

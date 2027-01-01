;;; ============================================================================
;;; CCN_HCF.lsp - Tablas de color de HYPACK (.HCF) en CCN (MemoPRO)
;;; Se agrega a CCN al construir MemoPRO (parche ccn-hcf).
;;;
;;; Formato .HCF (tabla de color de HYPACK), un dato por renglón:
;;;   N                  número de bandas (con las dos abiertas)
;;;   min max intervalo  (un renglón cada uno)
;;;   N renglones "valor color":
;;;     el 1º es la banda abierta de abajo  (< min),
;;;     los de en medio pintan desde el valor anterior hasta el suyo,
;;;     el último (max + 0.01) es la banda abierta de arriba (>= max).
;;;   El color es un COLORREF de Windows: rojo + verde*256 + azul*65536.
;;;   Al final, renglones de HYPACK (zonas de color y colores personales):
;;;   se guardan tal cual al volver a escribir la tabla.
;;; ============================================================================

(defun ccnh:rgb (c) (list (rem c 256) (rem (/ c 256) 256) (rem (/ c 65536) 256)))
(defun ccnh:ref (rgb) (+ (car rgb) (* 256 (cadr rgb)) (* 65536 (caddr rgb))))

;; Partes de un renglón separadas por espacios o tabuladores
(defun ccnh:partes (s / r p c i)
  (setq r nil p "" i 1)
  (while (<= i (strlen s))
    (setq c (substr s i 1) i (1+ i))
    (if (member c '(" " "\t" "\r"))
      (if (/= p "") (setq r (cons p r) p ""))
      (setq p (strcat p c))))
  (if (/= p "") (setq r (cons p r)))
  (reverse r))

(defun ccnh:num (s) (if s (ccn:setting-number s)))

;; Lee los renglones de un .HCF. Devuelve (bandas trailer) con
;; bandas = ((valor (r g b)) ...), o un texto con el problema.
(defun ccnh:leer (renglones / n l p bandas v c)
  (setq l renglones n (ccnh:num (car l)))
  (cond
    ((or (null n) (/= n (fix n)) (< n 3)) "el primer renglón no es el número de bandas")
    ((not (and (ccnh:num (cadr l)) (ccnh:num (caddr l)) (ccnh:num (cadddr l))))
     "faltan el mínimo, el máximo y el intervalo")
    (T
     (setq l (cdr (cdddr l)))
     (repeat (fix n)
       (setq p (ccnh:partes (if (car l) (car l) "")) l (cdr l)
             v (ccnh:num (car p)) c (ccnh:num (cadr p)))
       (if (and v c (= c (fix c)) (>= c 0) (< c 16777216))
         (setq bandas (cons (list v (ccnh:rgb (fix c))) bandas))
         (setq n nil)))
     (cond
       ((null n) "un renglón de color no es \"valor color\"")
       (T (setq bandas (reverse bandas) v (caar bandas))
          (foreach b (cdr bandas) (if (and v (<= (car b) v)) (setq v nil) (if v (setq v (car b)))))
          (if v (list bandas l) "los valores no van de menor a mayor"))))))

(defun ccnh:leer-archivo (ruta / f s r)
  (if (setq f (open ruta "r"))
    (progn
      (while (setq s (read-line f)) (setq r (cons s r)))
      (close f)
      (ccnh:leer (reverse r)))
    "no se pudo abrir"))

;; Clases de CCN a partir de las bandas: (nombre bajo alto rgb [UNDER/OVER])
(defun ccnh:clases (bandas lot prefijo / r ant i n b nom)
  (setq n (length bandas) i 1 ant nil)
  (foreach b bandas
    (setq nom (strcat prefijo "_" lot "_" (if (< i 10) "0" "") (itoa i)))
    (cond
      ((= i 1) (setq r (list (list (strcat prefijo "_" lot "_BAJO") -1e99 (car b) (cadr b) 'UNDER))))
      ((= i n) (setq r (cons (list (strcat prefijo "_" lot "_ALTO") (- ant 1e-9) 1e99 (cadr b) 'OVER) r)))
      ;; la última de en medio termina un pelo antes del máximo: el máximo
      ;; ya es de la banda de arriba, como en HYPACK
      ((= i (1- n)) (setq r (cons (list nom ant (- (car b) 1e-9) (cadr b)) r)))
      (T (setq r (cons (list nom ant (car b) (cadr b)) r))))
    (setq ant (car b) i (1+ i)))
  (reverse r))

;; Colores personales que trae HYPACK al final de sus tablas
(setq ccnh:personales '(7237120 8551700 10524205 11446358 13158500 16777175 16750140 65280
                        4605440 65535 16432845 240 12505830 3298675 170677 85852))

;; Renglones de un .HCF con las clases de CCN (con o sin bandas abiertas)
(defun ccnh:texto (clases trailer / ent med n k zonas)
  (foreach c clases
    (cond
      ((eq (nth 4 c) 'UNDER) (setq ent (cons (list (nth 2 c) (nth 3 c)) ent)))
      ((eq (nth 4 c) 'OVER) (setq ent (cons (list (+ (nth 1 c) 0.01) (nth 3 c)) ent)))
      (T (if (null ent) (setq ent (list (list (nth 1 c) (nth 3 c)))))
         (setq med (cons c med) ent (cons (list (nth 2 c) (nth 3 c)) ent)))))
  (if (not (eq (nth 4 (last clases)) 'OVER))
    (setq ent (cons (list (+ (caar ent) 0.01) (cadar ent)) ent)))
  (setq ent (reverse ent) med (reverse med) n (length ent))
  (if (null trailer)
    (progn
      ;; cinco zonas de color: de la primera banda a la última
      (setq k 0)
      (repeat 5
        (setq zonas (cons (itoa (ccnh:ref (cadr (nth (fix (+ 0.5 (* k (/ (1- n) 4.0)))) ent)))) zonas) k (1+ k)))
      (setq trailer (append '("0" "0") (reverse zonas) (mapcar 'itoa ccnh:personales)))))
  (append
    (list (itoa n) (rtos (nth 1 (car med)) 2 2) (rtos (nth 2 (last med)) 2 2)
          (rtos (- (nth 2 (car med)) (nth 1 (car med))) 2 2))
    (mapcar '(lambda (e) (strcat (rtos (car e) 2 2) " " (itoa (ccnh:ref (cadr e))))) ent)
    trailer))

;; ---------------------------------------------------------------------------
;; En CCN
;; ---------------------------------------------------------------------------
;; La tabla es la del dibujo (TCOLOR, MEMO_Lib); sin MEMO_Lib, la del registro
(defun ccnh:ruta () (if memo:tc-ruta (memo:tc-ruta) (cond ((getenv "MEMO_CCN_HCF")) (""))))
(setq *ccnh:trailer* nil)

(defun ccnh:tabla (/ r)
  (if (= (ccnh:ruta) "") (ccn:fail "Elija la tabla de HYPACK con el botón Tabla .HCF."))
  (setq r (ccnh:leer-archivo (ccnh:ruta)))
  (if (= (type r) 'STR) (ccn:fail (strcat "Tabla " (vl-filename-base (ccnh:ruta)) ".HCF: " r ".")))
  (setq *ccnh:trailer* (cadr r))
  (car r))

;; Paleta "2" = tabla de HYPACK; las otras, como siempre
(defun ccn:classes (cfg stats lot)
  (if (= (ccn:get "palette" cfg) "2")
    (ccnh:clases (ccnh:tabla) lot (ccn:get "prefix" cfg))
    (ccn:classes-base cfg stats lot)))

;; ---------------------------------------------------------------------------
;; Elevación de cada objeto
;;   Z de los objetos (zmode): 0 cota (Z tal cual), 1 profundidad (Z negativa
;;     = hondo). Sólo cambia la Z geométrica: puntos, curvas y la Z de textos
;;     y bloques.
;;   Textos (textmode): 0 el número del texto tal cual, 1 la Z geométrica del
;;     texto, 2 el número del texto con el signo cambiado. Las etiquetas de
;;     sondajes ya suelen ir en profundidad (XYZ-Tools: valor absoluto).
;; ---------------------------------------------------------------------------
(defun ccnh:geo (z cfg)
  (if (and z (= (ccn:get "zmode" cfg) "1") (not *ccn:shared*)) (- z) z))

(defun ccnh:num-texto (z cfg)
  (if (and z (= (ccn:get "textmode" cfg) "2")) (- z) z))

;; Bloque (sondaje con atributo): el primer atributo visible con número; con
;; Z geométrica, la Z del punto de inserción. Sin número: no se colorea.
(defun ccnh:insert-z (en cfg / sub d z)
  (if (= (ccn:get "textmode" cfg) "1")
    (ccnh:geo (caddr (trans (cdr (assoc 10 (entget en))) en 0)) cfg)
    (progn
      (setq sub (entnext en))
      (while (and sub (null z) (setq d (entget sub)) (= (cdr (assoc 0 d)) "ATTRIB"))
        (if (= 0 (logand 1 (cond ((cdr (assoc 70 d))) (T 0))))
          (setq z (ccn:text-number (ccn:full-text d))))
        (setq sub (entnext sub)))
      (ccnh:num-texto z cfg))))

(defun ccn:elevation (en cfg / kind)
  (setq kind (cdr (assoc 0 (entget en))))
  (cond
    ((= kind "INSERT") (ccnh:insert-z en cfg))
    ((and (member kind '("TEXT" "MTEXT")) (/= (ccn:get "textmode" cfg) "1"))
     (ccnh:num-texto (ccn:elevation-z en (ccn:put "textmode" "0" cfg)) cfg))
    (T (ccnh:geo (ccn:elevation-z en cfg) cfg))))

;; Colorea el objeto y, si es un bloque, sus atributos (cada uno al registro
;; para deshacer si algo falla). El contenido del bloque toma el color sólo
;; si está dibujado PorBloque.
(defun ccnh:colorear (en data rgb / sub d ok)
  (setq ok (entmod (ccn:color-data data rgb)))
  (if (and ok (= (cdr (assoc 0 data)) "INSERT"))
    (progn
      (setq sub (entnext en))
      (while (and sub (setq d (entget sub)) (= (cdr (assoc 0 d)) "ATTRIB"))
        (if (entmod (ccn:color-data d rgb)) (setq *ccn:journal* (cons d *ccn:journal*)))
        (setq sub (entnext sub)))
      (entupd en)))
  ok)

;; El rango de Z de la referencia, para ver en el cuadro si el signo es el
;; correcto (por ejemplo, profundidades positivas para una tabla de HYPACK)
;; Con la tabla HYPACK las bandas son las de la tabla: Método, Clases,
;; Intervalo, Desde y Hasta no se usan (se apagan)
(defun ccnh:modos (/ m)
  (if (not *ccn:shared*)
    (progn
      (setq m (if (= (get_tile "palette") "2") 1 0))
      (foreach k '("classmode" "classes" "step" "base" "top") (mode_tile k m)))))

;; Al cambiar Z de los objetos o Textos: el rango del cuadro con lo nuevo
(defun ccnh:recalcular (stats / r)
  (setq r (ccn:try 'ccn:validate (list *ccn:ui*)))
  (if (vl-catch-all-error-p r) (progn (alert (ccn:errmsg r)) stats) (ccn:reference-stats r)))

(defun ccnh:rango (stats / s)
  (setq s (cdr (assoc 'eligible stats)))
  (if (and s (cadr s))
    (strcat (if (= (ccn:get "zmode" *ccn:ui*) "1") " Profundidad de " " Z de ")
            (rtos (cadr s) 2 2) " a " (rtos (caddr s) 2 2) ".")
    ""))

;; ---------------------------------------------------------------------------
;; Base de la escala y objetos a colorear
;; ---------------------------------------------------------------------------
(defun ccnh:base-def () (cond ((getenv "MEMO_CCN_BASE")) ("Mismos")))
(defun ccnh:objetos-def () (cond ((getenv "MEMO_CCN_OBJETOS")) ("Todo")))
(setq *ccnh:base* "Puntos")

(defun ccn:choose-reference (cfg / op)
  (initget "Puntos Curvas XYZ Mismos")
  (setq op (cond ((getkword (strcat "\nBase para la escala de colores (Mismos = los objetos a colorear;"
                                     " con tabla HYPACK da igual) [Puntos/Curvas/XYZ/Mismos] <" (ccnh:base-def) ">: ")))
                 ((ccnh:base-def))))
  (setenv "MEMO_CCN_BASE" op)
  (if (= op "Mismos")
    (progn
      (setq *ccn:refss* nil *ccn:shared* nil *ccn:sharedpalette* nil *ccn:refkind* "Mismos"
            *ccn:refname* "Rango de los objetos a colorear")
      T)
    (progn (setq *ccnh:base* op) (ccn:choose-reference-base cfg))))

(defun ccn:choose-target (/ op)
  (initget "Todo Curvas CurvasEtiquetas Etiquetas Sondajes")
  (setq op (cond ((getkword (strcat "\nObjetos a colorear (Sondajes = puntos, textos y bloques con atributo)"
                                     " [Todo/Curvas/CurvasEtiquetas/Etiquetas/Sondajes] <" (ccnh:objetos-def) ">: ")))
                 ((ccnh:objetos-def))))
  (setenv "MEMO_CCN_OBJETOS" op)
  (princ "\nSeleccione AHORA los objetos a colorear: ")
  (ssget (list (cons 0 (cond ((= op "Curvas") "LWPOLYLINE,POLYLINE")
                             ((= op "Etiquetas") "TEXT,MTEXT,INSERT")
                             ((= op "CurvasEtiquetas") "LWPOLYLINE,POLYLINE,TEXT,MTEXT,INSERT")
                             ((= op "Sondajes") "POINT,TEXT,MTEXT,INSERT")
                             (T "LWPOLYLINE,POLYLINE,POINT,TEXT,MTEXT,INSERT"))))))

(defun ccnh:resumen (/ r)
  (if (= (ccnh:ruta) "")
    "Tabla HYPACK: sin elegir."
    (progn
      (setq r (ccnh:leer-archivo (ccnh:ruta)))
      (if (= (type r) 'STR)
        (strcat "Tabla " (vl-filename-base (ccnh:ruta)) ": " r)
        (strcat "Tabla " (vl-filename-base (ccnh:ruta)) ": " (itoa (length (car r))) " bandas de "
                (rtos (car (car (car r))) 2 2) " a " (rtos (car (nth (- (length (car r)) 2) (car r))) 2 2))))))

(defun ccnh:nombre-paleta (cfg)
  (strcat (cond ((= (ccn:get "palette" cfg) "2") (strcat "HYPACK " (vl-filename-base (ccnh:ruta))))
                ((= (ccn:get "palette" cfg) "1") "BATIMETRICO")
                (T "TOPOGRAFICO"))
          (if (and (= (ccn:get "zmode" cfg) "1") (not *ccn:shared*)) " | PROFUNDIDAD" "")))

;; Botón Tabla .HCF: elegir la tabla y usarla
(defun ccnh:elegir (/ ruta r)
  (setq ruta (getfiled "Tabla de color de HYPACK" (if memo:tc-ultima (memo:tc-ultima) (ccnh:ruta)) "hcf" 0))
  (if ruta
    (if (= (type (setq r (ccnh:leer-archivo ruta))) 'STR)
      (alert (strcat (vl-filename-base ruta) ".HCF no es una tabla de color de HYPACK: " r "."))
      (progn
        (if memo:tc-poner (memo:tc-poner ruta) (setenv "MEMO_CCN_HCF" ruta))
        (setq *ccn:ui* (ccn:put "palette" "2" *ccn:ui*))
        (princ (strcat "\n" (ccnh:resumen)))))))

;; La tabla de colores de MemoPRO (TCOLOR) es la misma de la paleta "2": si se
;; eligió o cambió desde la última vez, COLZ abre con ella y con su Z
(defun ccnh:con-tabla (ui)
  (if (and memo:tc-nuevo-p (memo:tc-nuevo-p "COLZ"))
    (ccn:put "zmode" (if (memo:tc-profundidad-p) "1" "0") (ccn:put "palette" "2" ui))
    ui))

;; Al colorear con la tabla, los demás comandos la usan también, con la misma Z
(defun ccnh:sincronizar (ui)
  (if (= (ccn:get "palette" ui) "2")
    (progn
      (if memo:tc-poner-usar
        (progn
          (memo:tc-poner-usar T)
          (memo:tc-poner-z (= (ccn:get "zmode" ui) "1"))
          (memo:tc-nuevo-p "COLZ"))))))

;; Botón Guardar .HCF: las clases de ahora como tabla de HYPACK
(defun ccnh:guardar (clases / ruta f)
  (setq ruta (getfiled "Guardar como tabla de color de HYPACK" "Color.hcf" "hcf" 1))
  (if ruta
    (if (setq f (open ruta "w"))
      (progn
        (foreach s (ccnh:texto clases (if (= (ccn:get "palette" *ccn:ui*) "2") *ccnh:trailer*)) (write-line s f))
        (close f)
        (alert (strcat "Tabla guardada: " ruta "\n" (itoa (length clases)) " bandas.\nEn HYPACK: Editor Tabla Color, File > Open.")))
      (alert (strcat "No se pudo escribir " ruta)))))

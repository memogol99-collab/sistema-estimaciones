;;; MemoPRO 3.2.20 - archivo generado por construir_bundle.py
;;; Origen: @fuente/PIT_PuntoInsTexto.lsp

;;; PIT_PuntoInsTexto.lsp - Punto en texto (PIT) 6.1 para MemoPRO
;;;
;;; Convierte cifras de sondaje escritas como texto en puntos (POINT) con su Z:
;;; TEXT, MTEXT y bloques con atributo. Lee "-18 36", "-18.36", "-18,36",
;;; MTEXT con el decimal más chico (otra altura o apilado) y, si se pide,
;;; junta el entero con su decimal escrito en un texto aparte, más chico.
;;;
;;; Cuadro: capa y color de los puntos (rojo, por capa o tabla TCOLOR), lugar
;;; del punto (inserción o centro del texto), signo (como dice el texto o
;;; profundidad -> Z negativa), no duplicar puntos, borrar los textos usados
;;; y exportar a XYZ (HYPACK) o CSV. Con "Anotar", cada punto nuevo lleva su
;;; etiqueta, con los mismos ajustes que las Etiquetas de IXYZ (altura, factor
;;; de ancho, separación en Y, decimales, estilo, valor absoluto, elevación y
;;; capa), del color del punto. La etiqueta guarda el punto (MEMO_ESON): ESON
;;; la reemplaza si después se vuelven a etiquetar. Al final dice cuántos puntos hizo y deja
;;; seleccionados los textos que no pudo leer.
;;;
;;; Ajustes en MEMO_PIT_* (getenv). Un solo deshacer (U).

(vl-load-com)

;;; ------------------------------------------------------------- ajustes
(setq pit:*marca* nil pit:*claves* nil)
(defun pit:env (k d / v) (if (and (setq v (getenv (strcat "MEMO_PIT_" k))) (/= v "")) v d))

(setq pit:*claves-cfg*
  '(("capa" "CAPA" "PIT_PUNTOS") ("color" "COLOR" "0") ("posicion" "POSICION" "0")
    ("duplicados" "DUPLICADOS" "1") ("signo" "SIGNO" "0") ("zfuente" "ZFUENTE" "0")
    ("juntar" "JUNTAR" "1") ("textos" "TEXTOS" "0") ("exportar" "EXPORTAR" "0")
    ("etiquetas" "ETIQUETAS" "0")))
;; Etiquetas: los mismos ajustes y valores de inicio que las de IXYZ
(setq pit:*claves-etq*
  '(("e_altura" "E_ALTURA" "0.6") ("e_ancho" "E_ANCHO" "0.7") ("e_sep" "E_SEP" "1.2") ("e_dec" "E_DEC" "2")
    ("e_estilo" "E_ESTILO" "MONOTXT4") ("e_abs" "E_ABS" "0") ("e_z" "E_Z" "0") ("e_una" "E_UNA" "1")
    ("e_capa" "E_CAPA" "ETIQUETAS_Z")))

(defun pit:ajustes (/ r)
  (foreach c (append pit:*claves-cfg* pit:*claves-etq*) (setq r (cons (cons (car c) (pit:env (cadr c) (caddr c))) r)))
  (reverse r))
(defun pit:guardar (cfg)
  (foreach c (append pit:*claves-cfg* pit:*claves-etq*) (setenv (strcat "MEMO_PIT_" (cadr c)) (cdr (assoc (car c) cfg)))))
;; Cambia en cfg los valores de las teclas leídas del cuadro
(defun pit:mezclar (cfg nuevos)
  (foreach n nuevos (setq cfg (subst n (assoc (car n) cfg) cfg)))
  cfg)
(defun pit:a (k cfg) (cdr (assoc k cfg)))

;;; ------------------------------------------------------------- cifras
(defun pit:floor (v / n) (setq n (fix v)) (if (and (< v 0) (/= v n)) (1- n) n))

;; s es "[+-]digitos[.digitos]"
(defun pit:numero-p (s / i c n pto dig)
  (setq i 1 n (strlen s) dig 0)
  (if (and (> n 0) (member (substr s 1 1) '("-" "+"))) (setq i 2))
  (while (and i (<= i n))
    (setq c (substr s i 1))
    (cond ((wcmatch c "#") (setq dig (1+ dig) i (1+ i)))
          ((and (= c ".") (not pto) (> dig 0) (< i n)) (setq pto T i (1+ i)))
          (T (setq i nil))))
  (and i (> dig 0)))

;; s es un entero, con o sin signo (en wcmatch "." es cualquier signo: no se usa)
(defun pit:entero-p (s) (and (pit:numero-p s) (not (vl-string-search "." s))))
;; s sólo tiene dígitos (un decimal escrito aparte)
(defun pit:digitos-p (s) (and (pit:entero-p s) (not (member (substr s 1 1) '("-" "+")))))

;; Cadena -> número, o nil. "-18 36" -> -18.36; "18,36" -> 18.36
(defun pit:cifra (s / p u)
  (setq s (vl-string-trim " \t" s))
  (cond
    ((pit:numero-p s) (atof s))
    ((and (setq p (vl-string-search "," s)) (not (vl-string-search "," s (1+ p)))
          (pit:numero-p (setq u (vl-string-subst "." "," s))))
      (atof u))
    ((and (vl-string-search " " s) (pit:numero-p (setq u (vl-string-subst "." " " s))))
      (atof u))))

;; ¿r termina en dígito y no tiene punto? (ahí puede empezar el decimal)
(defun pit:falta-punto-p (r)
  (and (> (strlen r) 0) (wcmatch (substr r (strlen r) 1) "#") (not (vl-string-search "." r))))

;; Quita los códigos de MTEXT. Un cambio de altura (\H) o un apilado (\S)
;; justo después de los dígitos de una cifra sin punto es su decimal.
(defun pit:limpiar-mtext (s / r i n c c2 j decimal)
  (setq r "" i 1 n (strlen s))
  (while (<= i n)
    (setq c (substr s i 1))
    (cond
      ((= c "\\")
        (setq c2 (substr s (1+ i) 1))
        (cond
          ((member (strcase c2) '("P" "~")) (setq r (strcat r " ") i (+ i 2)))
          ((member c2 '("\\" "{" "}")) (setq r (strcat r c2) i (+ i 2)))
          ((= (strcase c2) "S")
            (setq j (vl-string-search ";" s i))
            (if (pit:falta-punto-p r) (setq r (strcat r ".")))
            (setq r (strcat r (vl-list->string
                                (vl-remove-if-not '(lambda (k) (and (>= k 48) (<= k 57)))
                                  (vl-string->list (substr s (+ i 2) (if j (- j i 1) n)))))))
            (setq i (if j (+ j 2) (1+ n))))
          ((member (strcase c2) '("H" "F" "C" "T" "Q" "W" "A"))
            (if (and (= (strcase c2) "H") (pit:falta-punto-p r)) (setq decimal T))
            (setq j (vl-string-search ";" s i) i (if j (+ j 2) (1+ n))))
          (T (setq i (+ i 2)))))
      ((member c '("{" "}")) (setq i (1+ i)))
      (T
        (if (and decimal (wcmatch c "#")) (setq r (strcat r ".") decimal nil))
        (if (not (wcmatch c "#")) (setq decimal nil))
        (setq r (strcat r c) i (1+ i)))))
  r)

;;; ------------------------------------------------------------- geometría
(defun pit:rot (u v a) (list (- (* u (cos a)) (* v (sin a))) (+ (* u (sin a)) (* v (cos a)))))
(defun pit:mundo (o a u v / q) (setq q (pit:rot u v a)) (list (+ (car o) (car q)) (+ (cadr o) (cadr q))))
(defun pit:local (o a p) (pit:rot (- (car p) (car o)) (- (cadr p) (cadr o)) (- a)))

;; Texto completo de un MTEXT (grupos 3 y 1)
(defun pit:mtext-cadena (d / r)
  (setq r "")
  (foreach x d (if (= (car x) 3) (setq r (strcat r (cdr x)))))
  (strcat r (cdr (assoc 1 d))))

;; Un TEXT o MTEXT -> (e cadena o rot (x1 y1 x2 y2) h ins z), o nil
;;   o: origen del marco del texto; caja en ese marco; ins: punto de inserción
;;   (c:PIT le agrega al final su número, para marcarlo como usado)
(defun pit:item (e / d tipo h a o caja ins box w ht at col fila c z j)
  (setq d (entget e) tipo (cdr (assoc 0 d)) h (cond ((cdr (assoc 40 d))) (1.0)))
  (if (<= h 0.0) (setq h 1.0))
  (cond
    ((= tipo "TEXT")
      (setq a (cond ((cdr (assoc 50 d))) (0.0)) o (cdr (assoc 10 d)) z (caddr o)
            j (or (/= 0 (cond ((cdr (assoc 72 d))) (0))) (/= 0 (cond ((cdr (assoc 73 d))) (0))))
            ins (if (and j (cdr (assoc 11 d))) (cdr (assoc 11 d)) o)
            box (textbox d))
      (setq caja (if box (list (car (car box)) (cadr (car box)) (car (cadr box)) (cadr (cadr box)))
                     (list 0.0 0.0 (* 0.8 h (strlen (cdr (assoc 1 d)))) h)))
      (list e (cdr (assoc 1 d)) o a caja h ins z))
    ((= tipo "MTEXT")
      (setq ins (cdr (assoc 10 d)) z (caddr ins)
            a (cond ((cdr (assoc 50 d)))
                    ((cdr (assoc 11 d)) (angle '(0.0 0.0) (cdr (assoc 11 d))))
                    (0.0))
            w (cond ((cdr (assoc 42 d))) ((* 0.8 h (strlen (pit:mtext-cadena d)))))
            ht (cond ((cdr (assoc 43 d))) (h))
            at (cond ((cdr (assoc 71 d))) (1))
            col (rem (1- at) 3) fila (/ (1- at) 3)
            ;; esquina inferior izquierda en el marco del punto de inserción
            o (pit:mundo ins a (* -0.5 w col) (- (* 0.5 ht fila) ht)))
      (list e (pit:limpiar-mtext (pit:mtext-cadena d)) (list (car o) (cadr o) z) a (list 0.0 0.0 w ht) h ins z))))

(defun pit:centro (it / c)
  (setq c (nth 4 it))
  (pit:mundo (nth 2 it) (nth 3 it) (/ (+ (car c) (caddr c)) 2.0) (/ (+ (cadr c) (cadddr c)) 2.0)))

;;; ------------------------------------------------------------- claves (tabla hash con símbolos)
(defun pit:clave (pref a b) (read (strcat "PIT:" pref (vl-string-translate ".-" "DM" a) "_" (vl-string-translate ".-" "DM" b))))
(defun pit:poner (k v)
  (if (null (eval k)) (setq pit:*claves* (cons k pit:*claves*)))
  (set k v))
(defun pit:limpiar-claves () (foreach s pit:*claves* (set s nil)) (setq pit:*claves* nil))
(defun pit:clave-xy (p) (pit:clave "P" (rtos (car p) 2 2) (rtos (cadr p) 2 2)))
(defun pit:clave-celda (p g) (pit:clave "G" (itoa (pit:floor (/ (car p) g))) (itoa (pit:floor (/ (cadr p) g)))))

;;; ------------------------------------------------------------- juntar el decimal aparte
;; items: lista de items. Devuelve ((entero decimal cadena) ...) de los pares
;; entero + decimal (más chico, justo a la derecha del entero).
(defun pit:pares (items / g hmax decs i k cand mejor sc u v c caja h dk r ix iy dx dy res usados)
  (setq hmax 0.0)
  (foreach it items (setq hmax (max hmax (nth 5 it))))
  (setq g (* 2.0 hmax))
  ;; los que pueden ser decimales, por celda
  (foreach it items
    (if (pit:digitos-p (vl-string-trim " " (nth 1 it)))
      (progn (setq k (pit:clave-celda (pit:centro it) g)) (pit:poner k (cons it (eval k))))))
  (foreach it items
    (setq i (vl-string-trim " " (nth 1 it)) caja (nth 4 it) h (nth 5 it) mejor nil)
    (if (and (pit:entero-p i) (not (eval (pit:clave "U" (itoa (nth 8 it)) "0"))))
      (progn
        (setq c (pit:mundo (nth 2 it) (nth 3 it) (caddr caja) (/ (+ (cadr caja) (cadddr caja)) 2.0))
              ix (pit:floor (/ (car c) g)) iy (pit:floor (/ (cadr c) g)))
        (foreach dx '(-1 0 1)
          (foreach dy '(-1 0 1)
            (foreach dk (eval (pit:clave "G" (itoa (+ ix dx)) (itoa (+ iy dy))))
              (if (and (not (eq dk it)) (<= (nth 5 dk) (* 0.85 h))
                       (not (eval (pit:clave "U" (itoa (nth 8 dk)) "0"))))
                (progn
                  (setq cand (pit:local (nth 2 it) (nth 3 it) (pit:centro dk))
                        u (- (car cand) (/ (- (caddr (nth 4 dk)) (car (nth 4 dk))) 2.0))
                        v (cadr cand))
                  (if (and (>= u (- (caddr caja) (* 0.5 h))) (<= u (+ (caddr caja) (* 0.8 h)))
                           (>= v (- (cadr caja) (* 0.5 h))) (<= v (+ (cadddr caja) (* 0.5 h))))
                    (progn
                      (setq sc (+ (abs (- u (caddr caja))) (* 0.5 (abs (- v (/ (+ (cadr caja) (cadddr caja)) 2.0))))))
                      (if (or (null mejor) (< sc (car mejor))) (setq mejor (list sc dk))))))))))
        (if mejor
          (progn
            (setq dk (cadr mejor))
            (pit:poner (pit:clave "U" (itoa (nth 8 it)) "0") T)
            (pit:poner (pit:clave "U" (itoa (nth 8 dk)) "0") T)
            (setq res (cons (list it dk (strcat i "." (vl-string-trim " " (nth 1 dk)))) res)))))))
  (reverse res))

;;; ------------------------------------------------------------- puntos
;; Crea la capa si no existe, con el color c (1 rojo para los puntos, 7 para etiquetas)
(defun pit:capa (nombre c)
  (if (not (tblsearch "LAYER" nombre))
    (entmake (list '(0 . "LAYER") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbLayerTableRecord")
                   (cons 2 nombre) '(70 . 0) (cons 62 c) '(6 . "Continuous")))))

(defun pit:tabla-p () (and memo:tc-usar-p memo:tc-rgb (memo:tc-usar-p)))

;; Cadena de la cifra con dec decimales, sin "-0.00" (con ceros aunque DIMZIN los quite)
(defun pit:cadena (v dec / s)
  (setq s (rtos v 2 dec))
  (if (and (= (substr s 1 1) "-") (equal (distof s 2) 0.0 1e-12)) (setq s (substr s 2)))
  (if (> dec 0)
    (progn
      (if (not (vl-string-search "." s)) (setq s (strcat s ".")))
      (while (< (- (strlen s) (vl-string-search "." s) 1) dec) (setq s (strcat s "0")))))
  s)

;; Etiqueta del punto ep (en p), como las de IXYZ: centrada, a "Separación
;; en Y" abajo del punto, del color del punto
(defun pit:etiqueta (ep p cfg / dp pos capa d)
  (setq dp (entget ep)
        pos (list (car p) (- (cadr p) (distof (pit:a "e_sep" cfg) 2)) (if (= (pit:a "e_z" cfg) "1") (caddr p) 0.0))
        capa (if (= (pit:a "e_una" cfg) "1") (vl-string-trim " " (pit:a "e_capa" cfg)) (pit:a "capa" cfg)))
  (pit:capa capa 7)
  (setq d (append
            (list '(0 . "TEXT") '(100 . "AcDbEntity") (cons 8 capa) '(100 . "AcDbText")
                  (cons 10 pos) (cons 11 pos) '(72 . 1) '(73 . 0)
                  (cons 40 (distof (pit:a "e_altura" cfg) 2)) (cons 41 (distof (pit:a "e_ancho" cfg) 2))
                  (cons 7 (pit:a "e_estilo" cfg))
                  (cons 1 (pit:cadena (if (= (pit:a "e_abs" cfg) "1") (abs (caddr p)) (caddr p)) (atoi (pit:a "e_dec" cfg)))))
            (vl-remove nil (list (assoc 62 dp) (assoc 420 dp)))
            (if (cdr (assoc 5 dp)) (list (list -3 (list "MEMO_ESON" (cons 1005 (cdr (assoc 5 dp)))))))))
  (entmake d))

(defun pit:punto (p cfg / d rgb)
  (setq d (list '(0 . "POINT") (cons 8 (pit:a "capa" cfg)) (cons 10 p)))
  (cond
    ((= (pit:a "color" cfg) "0") (setq d (append d '((62 . 1)))))
    ((and (= (pit:a "color" cfg) "2") (pit:tabla-p) (setq rgb (memo:tc-rgb (caddr p))))
      (setq d (append d (list '(62 . 256) (cons 420 (+ (* 65536 (car rgb)) (* 256 (cadr rgb)) (caddr rgb))))))))
  (entmake d))

;; Z del punto: la cifra (con el signo elegido) o la elevación del texto
(defun pit:z (cifra zt cfg)
  (cond
    ((and (= (pit:a "zfuente" cfg) "0") zt (not (equal zt 0.0 1e-6))) zt)
    (cifra (if (= (pit:a "signo" cfg) "1") (- cifra) cifra))))

;; Bloque: (insercion cifra z) con la primera cifra de un atributo visible
(defun pit:bloque (e / d s sub sd cifra)
  (setq d (entget e) s (entnext e))
  (if (= 1 (cond ((cdr (assoc 66 d))) (0)))
    (while (and s (setq sd (entget s)) (= (cdr (assoc 0 sd)) "ATTRIB"))
      (if (and (null cifra) (= 0 (logand 1 (cond ((cdr (assoc 70 sd))) (0)))))
        (setq cifra (pit:cifra (cdr (assoc 1 sd)))))
      (setq s (entnext s))))
  (list (cdr (assoc 10 d)) cifra (caddr (cdr (assoc 10 d)))))

;;; ------------------------------------------------------------- exportar
(defun pit:exportar (pts / ext dir ruta f sep n)
  (setq dir (pit:env "CARPETA" (getvar "DWGPREFIX")))
  (setq ruta (getfiled "Exportar sondajes (XYZ para HYPACK, CSV o TXT)" (strcat dir "SONDAS_PIT.xyz") "xyz;csv;txt" 1))
  (if ruta
    (progn
      (setenv "MEMO_PIT_CARPETA" (strcat (vl-filename-directory ruta) "\\"))
      (setq ext (strcase (cond ((vl-filename-extension ruta)) ("")) T)
            sep (cond ((= ext ".csv") ",") ((= ext ".txt") "\t") (" ")) n 0)
      (if (setq f (open ruta "w"))
        (progn
          (if (= ext ".csv") (write-line "X,Y,Z" f))
          (foreach p pts
            (write-line (strcat (rtos (car p) 2 3) sep (rtos (cadr p) 2 3) sep (rtos (caddr p) 2 3)) f)
            (setq n (1+ n)))
          (close f)
          (princ (strcat "\n  Exportados " (itoa n) " sondajes a " ruta)))
        (princ (strcat "\n  No se pudo escribir " ruta))))
    (princ "\n  No se exportó.")))

;;; ------------------------------------------------------------- cuadro
(setq pit:*popups*
  '(("color" "Rojo (como antes)" "Por capa" "Tabla de colores (TCOLOR)")
    ("posicion" "Punto de insercion del texto" "Centro del texto")
    ("signo" "Como dice el texto (Z = cifra)" "Profundidad: Z = - cifra")
    ("zfuente" "Elevacion del texto; si es 0, la cifra" "Siempre la cifra del texto")
    ("textos" "Conservar" "Borrar los textos usados (no los bloques)")))

;; Revisa las etiquetas; devuelve un mensaje o nil
(defun pit:error-etq (r / v)
  (cond
    ((or (null (setq v (distof (pit:a "e_altura" r) 2))) (<= v 0)) "La altura debe ser mayor que cero.")
    ((or (null (setq v (distof (pit:a "e_ancho" r) 2))) (<= v 0)) "El factor de ancho debe ser mayor que cero.")
    ((or (null (setq v (distof (pit:a "e_sep" r) 2))) (< v 0)) "La separacion no puede ser negativa.")
    ((not (member (pit:a "e_dec" r) '("0" "1" "2" "3" "4" "5" "6"))) "Decimales: un entero de 0 a 6.")
    ((and (= (pit:a "e_una" r) "1")
          (or (= (vl-string-trim " " (pit:a "e_capa" r)) "") (not (snvalid (vl-string-trim " " (pit:a "e_capa" r))))))
      "Nombre de capa de etiquetas no valido.")))

(defun pit:dcl (/ ruta f)
  (setq ruta (vl-filename-mktemp "pit.dcl") f (open ruta "w"))
  (foreach l
    '("pit : dialog { label = \"Punto en texto (PIT) 6.1\";"
      " : boxed_column { label = \"Puntos\";"
      "  : edit_box { key = \"capa\"; label = \"Capa de los puntos nuevos:\"; edit_width = 24; }"
      "  : popup_list { key = \"color\"; label = \"Color:\"; width = 44; }"
      "  : popup_list { key = \"posicion\"; label = \"Lugar del punto:\"; width = 44; }"
      "  : toggle { key = \"duplicados\"; label = \"No crear si ya hay un punto en el mismo lugar\"; }"
      " }"
      " : boxed_column { label = \"Cifra\";"
      "  : popup_list { key = \"signo\"; label = \"Signo:\"; width = 44; }"
      "  : popup_list { key = \"zfuente\"; label = \"Z del punto:\"; width = 44; }"
      "  : toggle { key = \"juntar\"; label = \"Juntar el decimal escrito aparte (texto mas chico a la derecha)\"; }"
      "  : text { label = \"Lee -18 36, -18.36, -18,36 y MTEXT con el decimal mas chico.\"; }"
      " }"
      " : boxed_column { label = \"Despues\";"
      "  : popup_list { key = \"textos\"; label = \"Textos usados:\"; width = 44; }"
      "  : toggle { key = \"exportar\"; label = \"Exportar a XYZ (HYPACK), CSV o TXT\"; }"
      "  : row { : toggle { key = \"etiquetas\"; label = \"Anotar la Z de cada punto nuevo (como IXYZ)\"; }"
      "          : button { key = \"etq_boton\"; label = \"Etiquetas...\"; } }"
      " }"
      " ok_cancel;"
      "}"
      "pit_etq : dialog { label = \"PIT - Etiquetas de elevacion\";"
      " : toggle { key = \"etiquetas\"; label = \"Anotar Z de cada punto nuevo\"; }"
      " : row { : edit_box { key = \"e_altura\"; label = \"Altura\"; edit_width = 8; }"
      "         : edit_box { key = \"e_ancho\"; label = \"Factor de ancho\"; edit_width = 8; } }"
      " : row { : edit_box { key = \"e_sep\"; label = \"Separacion en Y\"; edit_width = 8; }"
      "         : edit_box { key = \"e_dec\"; label = \"Decimales\"; edit_width = 8; } }"
      " : edit_box { key = \"e_estilo\"; label = \"Estilo (si falta se usa Standard)\"; edit_width = 20; }"
      " : toggle { key = \"e_abs\"; label = \"Mostrar valor absoluto de Z (solo texto)\"; }"
      " : toggle { key = \"e_z\"; label = \"Texto en elevacion del punto (desactivado = Z 0)\"; }"
      " : toggle { key = \"e_una\"; label = \"Todas las etiquetas en una capa\"; }"
      " : edit_box { key = \"e_capa\"; label = \"Capa de etiquetas\"; edit_width = 25; }"
      " : text { label = \"El texto lleva el color del punto.\"; }"
      " : text { key = \"aviso\"; width = 50; }"
      " : row { : button { key = \"accept\"; label = \"Guardar\"; is_default = true; }"
      "         : button { key = \"cancel\"; label = \"Cancelar\"; is_cancel = true; } }"
      "}")
    (write-line l f))
  (close f)
  ruta)

(defun pit:leer-tiles (claves) (mapcar '(lambda (c) (cons (car c) (get_tile (car c)))) claves))

;; Cuadro de las etiquetas; devuelve cfg con lo guardado
(defun pit:dialogo-etq (cfg id / k r)
  (if (new_dialog "pit_etq" id)
    (progn
      (foreach c (cons '("etiquetas") pit:*claves-etq*) (set_tile (car c) (pit:a (car c) cfg)))
      (mode_tile "e_capa" (if (= (get_tile "e_una") "1") 0 1))
      (action_tile "e_una" "(mode_tile \"e_capa\" (if (= (get_tile \"e_una\") \"1\") 0 1))")
      (action_tile "accept"
        "(setq r (pit:leer-tiles (cons '(\"etiquetas\") pit:*claves-etq*)))
         (if (pit:error-etq r) (set_tile \"aviso\" (pit:error-etq r)) (done_dialog 1))")
      (action_tile "cancel" "(done_dialog 0)")
      (setq k (start_dialog))
      (if (= k 1) (pit:mezclar cfg r) cfg))
    cfg))

;; Cuadro principal; "Etiquetas..." lo cierra, abre el de etiquetas y lo
;; vuelve a abrir con lo que ya se había cambiado
(defun pit:dialogo (cfg / ruta id r k)
  (setq ruta (pit:dcl) id (load_dialog ruta) k 2)
  (if (< id 0) (progn (alert "No se pudo abrir el cuadro de PIT.") (setq k 0)))
  (while (= k 2)
    (if (new_dialog "pit" id)
      (progn
        (foreach p pit:*popups*
          (start_list (car p)) (foreach s (cdr p) (add_list s)) (end_list))
        (foreach c pit:*claves-cfg* (set_tile (car c) (pit:a (car c) cfg)))
        (action_tile "accept" "(setq r (pit:leer-tiles pit:*claves-cfg*)) (done_dialog 1)")
        (action_tile "etq_boton" "(setq r (pit:leer-tiles pit:*claves-cfg*)) (done_dialog 2)")
        (action_tile "cancel" "(done_dialog 0)")
        (setq k (start_dialog))
        (if (member k '(1 2)) (setq cfg (pit:mezclar cfg r)))
        (if (= k 2) (setq cfg (pit:dialogo-etq cfg id))))
      (progn (alert "No se pudo abrir el cuadro de PIT.") (setq k 0))))
  (if (>= id 0) (unload_dialog id))
  (if (findfile ruta) (vl-file-delete ruta))
  (if (= k 1)
    (progn
      (if (= (vl-string-trim " " (pit:a "capa" cfg)) "") (setq cfg (subst (cons "capa" "PIT_PUNTOS") (assoc "capa" cfg) cfg)))
      (if (and (= (pit:a "etiquetas" cfg) "1") (pit:error-etq cfg))
        (progn (princ (strcat "\nEtiquetas: " (pit:error-etq cfg) " No se anotan.")) (setq cfg (subst '("etiquetas" . "0") (assoc "etiquetas" cfg) cfg))))
      cfg)))

;;; ------------------------------------------------------------- comando
(defun pit:fin ()
  (pit:limpiar-claves)
  (if pit:*marca* (progn (vla-EndUndoMark (vla-get-ActiveDocument (vlax-get-acad-object))) (setq pit:*marca* nil))))

(defun c:PIT (/ *error* cfg ss i e tipo items bloques pares it p z cifra dup malos ss-malos
                 usados hechos pts doc nj x pre)
  (defun *error* (m)
    (pit:fin)
    (if (not (wcmatch (strcase (cond (m) (""))) "*CANCEL*,*QUIT*,*EXIT*"))
      (princ (strcat "\nPIT: " m)))
    (princ))
  ;; lo que estaba seleccionado antes de escribir PIT (el cuadro lo quita)
  (setq pre (ssget "_I"))
  (setq cfg (pit:dialogo (pit:ajustes)))
  (if cfg
    (progn
      (pit:guardar cfg)
      (if (= (pit:a "etiquetas" cfg) "1")
        (progn
          (regapp "MEMO_ESON")
          (if (not (tblsearch "STYLE" (vl-string-trim " " (pit:a "e_estilo" cfg))))
            (progn
              (princ (strcat "\nEstilo de etiqueta " (pit:a "e_estilo" cfg) " no encontrado; se utilizara Standard."))
              (setq cfg (subst '("e_estilo" . "Standard") (assoc "e_estilo" cfg) cfg))))))
      (if (and (= (pit:a "color" cfg) "2") (not (pit:tabla-p)))
        (princ "\nNo hay tabla de colores en uso (TCOLOR, Usar): los puntos van por capa."))
      (setq ss (pit:seleccion pre))
      (if ss
        (progn
          (setq i 0)
          (repeat (sslength ss)
            (setq e (ssname ss i) tipo (cdr (assoc 0 (entget e))) i (1+ i))
            (if (= tipo "INSERT")
              (setq bloques (cons e bloques))
              (if (setq it (pit:item e)) (setq items (cons (append it (list (length items))) items)))))
          (setq items (reverse items) bloques (reverse bloques))
          ;; puntos que ya hay en el dibujo
          (if (= (pit:a "duplicados" cfg) "1")
            (progn
              (setq i 0 ss-malos (ssget "_X" '((0 . "POINT"))))
              (if ss-malos
                (repeat (sslength ss-malos)
                  (pit:poner (pit:clave-xy (cdr (assoc 10 (entget (ssname ss-malos i))))) T)
                  (setq i (1+ i))))
              (setq ss-malos nil)))
          (setq pares (if (= (pit:a "juntar" cfg) "1") (pit:pares items)) nj (length pares))
          (setq doc (vla-get-ActiveDocument (vlax-get-acad-object)))
          (vla-StartUndoMark doc)
          (setq pit:*marca* T)
          (pit:capa (pit:a "capa" cfg) 1)
          (setq hechos 0 dup 0)
          ;; cada cifra: (entero-o-texto decimal-o-nil cadena)
          (foreach x (append pares
                       (mapcar '(lambda (it) (list it nil (nth 1 it)))
                         (vl-remove-if '(lambda (it) (eval (pit:clave "U" (itoa (nth 8 it)) "0"))) items)))
            (setq it (car x) cifra (pit:cifra (caddr x)) z (pit:z cifra (nth 7 it) cfg))
            (if (null z)
              (setq malos (cons (car it) malos))
              (progn
                (setq p (if (= (pit:a "posicion" cfg) "1")
                          (if (cadr x)
                            ;; centro del entero y su decimal juntos
                            (pit:mundo (nth 2 it) (nth 3 it)
                              (/ (+ (car (nth 4 it))
                                    (+ (car (pit:local (nth 2 it) (nth 3 it) (pit:centro (cadr x))))
                                       (/ (- (caddr (nth 4 (cadr x))) (car (nth 4 (cadr x)))) 2.0)))
                                 2.0)
                              (/ (+ (cadr (nth 4 it)) (cadddr (nth 4 it))) 2.0))
                            (pit:centro it))
                          (nth 6 it))
                      p (list (car p) (cadr p) z))
                (setq pts (cons p pts) usados (cons (car it) usados))
                (if (cadr x) (setq usados (cons (car (cadr x)) usados)))
                (if (pit:hacer p cfg) (setq hechos (1+ hechos)) (setq dup (1+ dup))))))
          (foreach b bloques
            (setq x (pit:bloque b) z (pit:z (cadr x) (caddr x) cfg))
            (if (null z)
              (setq malos (cons b malos))
              (progn (setq p (list (car (car x)) (cadr (car x)) z) pts (cons p pts))
                     (if (pit:hacer p cfg) (setq hechos (1+ hechos)) (setq dup (1+ dup))))))
          (if (= (pit:a "textos" cfg) "1") (foreach e usados (entdel e)))
          (vla-EndUndoMark doc)
          (setq pit:*marca* nil)
          (pit:reporte (reverse pts) nj malos hechos dup cfg)
          (pit:limpiar-claves))
        nil)))
  (princ))

;; Selección: la previa (si había) o la que se pide. Se queda con TEXT, MTEXT e
;; INSERT; si no hay ninguno, dice qué se seleccionó.
(defun pit:seleccion (pre / ss r i tipo n tipos txt)
  (if pre
    (progn (setq ss pre) (princ (strcat "\nPIT: " (itoa (sslength pre)) " objetos ya seleccionados.")))
    (progn
      (prompt "\nSeleccione los textos (TEXT, MTEXT) o bloques con la cifra: ")
      (setq ss (ssget))))
  (cond
    ((null ss)
      (princ "\nNo se seleccionó nada. (Los objetos en capas bloqueadas no se pueden seleccionar.)")
      nil)
    (T
      (setq r (ssadd) i 0)
      (repeat (sslength ss)
        (setq tipo (cdr (assoc 0 (entget (ssname ss i)))))
        (if (member tipo '("TEXT" "MTEXT" "INSERT"))
          (ssadd (ssname ss i) r)
          (setq tipos (if (assoc tipo tipos)
                        (subst (cons tipo (1+ (cdr (assoc tipo tipos)))) (assoc tipo tipos) tipos)
                        (cons (cons tipo 1) tipos))))
        (setq i (1+ i)))
      (setq n (sslength r) txt "")
      (foreach x (reverse tipos) (setq txt (strcat txt (if (= txt "") "" ", ") (itoa (cdr x)) " " (car x))))
      (cond
        ((= n 0)
          (princ (strcat "\nNinguno de los " (itoa (sslength ss)) " objetos seleccionados es texto, MTEXT ni bloque: son "
                         txt ". Use LIST en una cifra para ver qué es."))
          nil)
        (T
          (if tipos (princ (strcat "\n  Se ignoran " txt ".")))
          r)))))

;; Crea el punto si no hay otro en el mismo lugar (con No duplicar).
;; Devuelve T si lo creó, nil si ya había uno.
(defun pit:hacer (p cfg / k e)
  (setq k (pit:clave-xy p))
  (if (and (= (pit:a "duplicados" cfg) "1") (eval k))
    nil
    (progn
      (pit:poner k T)
      (pit:punto p cfg)
      (if (and (= (pit:a "etiquetas" cfg) "1") (setq e (entlast))) (pit:etiqueta e p cfg))
      T)))

(defun pit:reporte (pts nj malos hechos dup cfg / zmin zmax ss)
  (foreach p pts
    (setq zmin (if zmin (min zmin (caddr p)) (caddr p)) zmax (if zmax (max zmax (caddr p)) (caddr p))))
  (princ (strcat "\nPIT: " (itoa hechos) " puntos en la capa " (pit:a "capa" cfg)
                 (if zmin (strcat " (Z de " (rtos zmin 2 2) " a " (rtos zmax 2 2) ")") "") "."))
  (if (> nj 0) (princ (strcat "\n  " (itoa nj) " cifras con el decimal en texto aparte (juntadas).")))
  (if (> dup 0) (princ (strcat "\n  " (itoa dup) " ya tenían un punto en el mismo lugar (no se duplicaron).")))
  (if (= (pit:a "textos" cfg) "1") (princ "\n  Se borraron los textos usados."))
  (if (and (> hechos 0) (= (pit:a "etiquetas" cfg) "1"))
    (princ (strcat "\n  Cada punto nuevo con su etiqueta"
                   (if (= (pit:a "e_una" cfg) "1") (strcat " en la capa " (pit:a "e_capa" cfg)) "") ".")))
  (if malos
    (progn
      (setq ss (ssadd))
      (foreach e malos (ssadd e ss))
      (sssetfirst nil ss)
      (princ (strcat "\n  " (itoa (length malos)) " sin cifra que se pueda leer: quedan seleccionados para revisarlos."))))
  (if (and pts (= (pit:a "exportar" cfg) "1")) (pit:exportar pts)))

(princ "\nPIT 6.1 (Punto en texto) cargado.")
(princ)

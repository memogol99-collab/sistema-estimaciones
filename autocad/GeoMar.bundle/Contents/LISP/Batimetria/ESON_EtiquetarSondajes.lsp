;;; GeoMar 4.0.0 - archivo generado por construir_bundle.py
;;; Origen: @fuente/ESON_EtiquetarSondajes.lsp

;;; ESON_EtiquetarSondajes.lsp - Etiquetar sondajes (ESON) 1.1 para MemoPRO
;;;
;;; Pone a cada punto (POINT) seleccionado la etiqueta de su sondaje, como en
;;; un plano de sondas: la profundidad (sin el signo menos en lo hondo) o la Z,
;;; con los mismos ajustes que las Etiquetas de IXYZ (altura, factor de ancho,
;;; separación, decimales, estilo, elevación), con 0 a 3 decimales, el decimal más chico (con o sin punto, como en las
;;; cartas), centrada, debajo o con el punto decimal sobre el punto, girada,
;;; en una capa, por intervalo de profundidad o por banda de la tabla TCOLOR,
;;; y del color de la capa, de la tabla o del punto.
;;;
;;; Cada etiqueta lleva el número (handle) de su punto en datos extendidos
;;; MEMO_ESON: al volver a etiquetar, se reemplazan las anteriores. RSON lee
;;; estas etiquetas (también las de decimal más chico) para reducirlas.
;;;
;;; Ajustes en MEMO_ESON_* (getenv). Un solo deshacer (U).

(vl-load-com)

(setq eson:*marca* nil eson:*claves* nil)

;;; ------------------------------------------------------------- ajustes
(defun eson:env (k d / v) (if (and (setq v (getenv (strcat "MEMO_ESON_" k))) (/= v "")) v d))

(setq eson:*claves-cfg*
  '(("signo" "SIGNO" "0") ("dec" "DECIMALES" "2") ("formato" "FORMATO" "0") ("factor" "FACTOR" "0.7")
    ("altura" "ALTURA" "0.6") ("ancho" "ANCHO" "0.7") ("sep" "SEP" "1.2") ("estilo" "ESTILO" "MONOTXT4")
    ("elev" "ELEV" "0") ("rotacion" "ROTACION" "0") ("posicion" "POSICION" "1")
    ("capas" "CAPAS" "0") ("capa" "CAPA" "ESON_SONDAS") ("intervalo" "INTERVALO" "1.0")
    ("color" "COLOR" "0") ("reemplazar" "REEMPLAZAR" "1")))

(defun eson:ajustes (/ r)
  (foreach c eson:*claves-cfg* (setq r (cons (cons (car c) (eson:env (cadr c) (caddr c))) r)))
  (reverse r))
(defun eson:guardar (cfg) (foreach c eson:*claves-cfg* (setenv (strcat "MEMO_ESON_" (cadr c)) (cdr (assoc (car c) cfg)))))
(defun eson:a (k cfg) (cdr (assoc k cfg)))

;; Revisa los números del cuadro; devuelve un mensaje de error o nil
(defun eson:error-cfg (cfg / v)
  (cond
    ((not (member (eson:a "dec" cfg) '("0" "1" "2" "3"))) "Decimales: 0, 1, 2 o 3.")
    ((or (null (setq v (distof (eson:a "altura" cfg) 2))) (<= v 0)) "La altura debe ser mayor que cero.")
    ((or (null (setq v (distof (eson:a "ancho" cfg) 2))) (<= v 0)) "El factor de ancho debe ser mayor que cero.")
    ((or (null (setq v (distof (eson:a "sep" cfg) 2))) (< v 0)) "La separacion no puede ser negativa.")
    ((or (null (setq v (distof (eson:a "factor" cfg) 2))) (<= v 0) (> v 1)) "El tamaño del decimal va de 0.1 a 1 (0.7 = 70%).")
    ((null (distof (eson:a "rotacion" cfg) 2)) "La rotación es un ángulo en grados.")
    ((and (= (eson:a "capas" cfg) "1") (or (null (setq v (distof (eson:a "intervalo" cfg) 2))) (<= v 0)))
      "El intervalo de las capas debe ser mayor que cero.")
    ((or (= (vl-string-trim " " (eson:a "capa" cfg)) "") (not (snvalid (eson:a "capa" cfg))))
      "Nombre de capa (o prefijo) no válido.")))

;;; ------------------------------------------------------------- claves
(defun eson:clave (s) (read (strcat "ESON:H" s)))
(defun eson:poner (k v)
  (if (null (eval k)) (setq eson:*claves* (cons k eson:*claves*)))
  (set k v))
(defun eson:limpiar-claves () (foreach s eson:*claves* (set s nil)) (setq eson:*claves* nil))

;;; ------------------------------------------------------------- la cifra
(defun eson:floor (v / n) (setq n (fix v)) (if (and (< v 0) (/= v n)) (1- n) n))

;; Valor que se escribe: profundidad (-Z) o la Z
(defun eson:valor (z cfg) (if (= (eson:a "signo" cfg) "0") (- z) z))

;; Cadena de la cifra con dec decimales, sin "-0.00"
(defun eson:cadena (v dec / s)
  (setq s (rtos v 2 dec))
  (if (and (= (substr s 1 1) "-") (equal (distof s 2) 0.0 1e-12)) (setq s (substr s 2)))
  ;; rtos puede quitar ceros con DIMZIN: se completan
  (if (> dec 0)
    (progn
      (if (not (vl-string-search "." s)) (setq s (strcat s ".")))
      (while (< (- (strlen s) (vl-string-search "." s) 1) dec) (setq s (strcat s "0")))))
  s)

;; (entero decimales) de la cadena: "18.36" -> ("18" "36"); "7" -> ("7" "")
(defun eson:partes (s / p)
  (if (setq p (vl-string-search "." s)) (list (substr s 1 p) (substr s (+ p 2))) (list s "")))

;; Contenido del texto según el formato:
;;   0 "18.36" (TEXT); 1 "18." con el decimal más chico (MTEXT);
;;   2 "18" y el decimal más chico, abajo, sin punto (MTEXT, como las cartas)
(defun eson:contenido (s cfg / p f w)
  (setq p (eson:partes s) f (vl-string-trim " " (eson:a "factor" cfg))
        w (vl-string-trim " " (eson:a "ancho" cfg)))
  ;; el MTEXT no tiene factor de ancho propio: va como \W al principio
  (setq w (if (equal (distof w 2) 1.0 1e-9) "" (strcat "\\W" w ";")))
  (cond
    ((or (= (eson:a "formato" cfg) "0") (= (cadr p) "")) s)
    ((= (eson:a "formato" cfg) "1") (strcat w (car p) ".{\\H" f "x;" (cadr p) "}"))
    (T (strcat w (car p) "{\\H" f "x;\\A0;" (cadr p) "}"))))

;;; ------------------------------------------------------------- capas y color
(defun eson:tabla-p () (and memo:tc-usar-p memo:tc-banda memo:tc-bandas (memo:tc-usar-p)))

(defun eson:nombre-capa (z cfg / pref v n lo b i)
  (setq pref (vl-string-trim " " (eson:a "capa" cfg)))
  (cond
    ((= (eson:a "capas" cfg) "1")
      (setq v (eson:valor z cfg) n (distof (eson:a "intervalo" cfg) 2) lo (* n (eson:floor (/ v n))))
      (strcat pref "_" (eson:cadena lo (eson:dec-de n)) "_a_" (eson:cadena (+ lo n) (eson:dec-de n))))
    ((and (= (eson:a "capas" cfg) "2") (eson:tabla-p))
      (setq b (memo:tc-bandas) i (memo:tc-banda z))
      (cond
        ((= i 1) (strcat pref "_menos_de_" (eson:cadena (car (nth 0 b)) 2)))
        ((= i (length b)) (strcat pref "_" (eson:cadena (car (nth (- i 2) b)) 2) "_o_mas"))
        (T (strcat pref "_" (eson:cadena (car (nth (- i 2) b)) 2) "_a_" (eson:cadena (car (nth (1- i) b)) 2)))))
    (T pref)))

;; Decimales para nombrar un intervalo (1 -> 0, 0.5 -> 1, 0.25 -> 2)
(defun eson:dec-de (n) (cond ((equal n (fix n) 1e-9) 0) ((equal (* 10 n) (fix (* 10 n)) 1e-9) 1) (2)))

(defun eson:capa (nombre)
  (if (not (tblsearch "LAYER" nombre))
    (entmake (list '(0 . "LAYER") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbLayerTableRecord")
                   (cons 2 nombre) '(70 . 0) '(62 . 7) '(6 . "Continuous")))))

;; Grupos de color de la etiqueta
(defun eson:color (dp z cfg / rgb)
  (cond
    ((and (= (eson:a "color" cfg) "1") (eson:tabla-p) (setq rgb (memo:tc-rgb z)))
      (list '(62 . 256) (cons 420 (+ (* 65536 (car rgb)) (* 256 (cadr rgb)) (caddr rgb)))))
    ((= (eson:a "color" cfg) "2")
      (vl-remove nil (list (assoc 62 dp) (assoc 420 dp))))))

;;; ------------------------------------------------------------- la etiqueta
;; Ancho de una cadena con la altura, el factor de ancho y el estilo (textbox)
(defun eson:ancho (s h cfg / b f)
  (setq f (distof (eson:a "ancho" cfg) 2))
  (if (= s "") 0.0
    (if (setq b (textbox (list (cons 1 s) (cons 40 h) (cons 41 f) (cons 7 (eson:a "estilo" cfg)))))
      (- (car (cadr b)) (car (car b)))
      (* 0.8 h f (strlen s)))))

;; Crea la etiqueta del punto e (datos dp). Devuelve su ename o nil.
(defun eson:etiqueta (e dp cfg / p z s h a txt capa pos d sep w0 mt j71 j72 j73)
  (setq p (cdr (assoc 10 dp)) z (caddr p)
        h (distof (eson:a "altura" cfg) 2) a (* pi (/ (distof (eson:a "rotacion" cfg) 2) 180.0))
        s (eson:cadena (eson:valor z cfg) (atoi (eson:a "dec" cfg)))
        txt (eson:contenido s cfg) mt (/= txt s)
        capa (eson:nombre-capa z cfg) sep (distof (eson:a "sep" cfg) 2))
  (eson:capa capa)
  ;; punto de inserción y justificación (MTEXT 71; TEXT 72 y 73)
  (cond
    ((= (eson:a "posicion" cfg) "1")                       ; debajo, como IXYZ: centrada, la base a "sep" del punto
      (setq pos (polar p (- a (/ pi 2)) sep) j71 8 j72 1 j73 0))
    ((= (eson:a "posicion" cfg) "2")                       ; el punto decimal (o el fin del entero) sobre el punto
      (setq w0 (eson:ancho (if (= (eson:a "formato" cfg) "2") (car (eson:partes s)) (strcat (car (eson:partes s)) ".")) h cfg)
            pos (polar p (+ a pi) w0) j71 4 j72 0 j73 2))
    (T (setq pos p j71 5 j72 1 j73 2)))                    ; centrada sobre el punto
  (setq pos (list (car pos) (cadr pos) (if (= (eson:a "elev" cfg) "1") z 0.0)))
  (setq d
    (if mt
      (list '(0 . "MTEXT") '(100 . "AcDbEntity") (cons 8 capa) '(100 . "AcDbMText")
            (cons 10 pos) (cons 40 h) (cons 41 0.0) (cons 71 j71)
            '(72 . 1) (cons 1 txt) (cons 7 (eson:a "estilo" cfg)) (cons 50 a))
      (list '(0 . "TEXT") '(100 . "AcDbEntity") (cons 8 capa) '(100 . "AcDbText")
            (cons 10 pos) (cons 11 pos) (cons 40 h) (cons 41 (distof (eson:a "ancho" cfg) 2)) (cons 1 txt) (cons 50 a)
            (cons 7 (eson:a "estilo" cfg)) (cons 72 j72) '(100 . "AcDbText") (cons 73 j73))))
  (setq d (append d (eson:color dp z cfg)
                  (list (list -3 (list "MEMO_ESON" (cons 1005 (cdr (assoc 5 dp))))))))
  (if (entmake d) (entlast)))

;;; ------------------------------------------------------------- cuadro
(setq eson:*popups*
  '(("signo" "Profundidad: -Z (lo hondo sin signo menos)" "La Z como esta")
    ("formato" "18.36 (texto normal)" "18.36 con el decimal mas chico" "18 36: decimal mas chico abajo, sin punto (carta)")
    ("posicion" "Centrada sobre el punto" "Debajo del punto (como IXYZ)" "Punto decimal sobre el punto")
    ("capas" "Una capa" "Una capa por intervalo de profundidad" "Una capa por banda de la tabla (TCOLOR)")
    ("color" "Por capa" "Tabla de colores (TCOLOR)" "El del punto")))

(defun eson:dcl (/ ruta f)
  (setq ruta (vl-filename-mktemp "eson.dcl") f (open ruta "w"))
  (foreach l
    '("eson : dialog { label = \"Etiquetar sondajes (ESON) 1.1\";"
      " : boxed_column { label = \"Cifra\";"
      "  : popup_list { key = \"signo\"; label = \"Valor:\"; width = 52; }"
      "  : popup_list { key = \"formato\"; label = \"Formato:\"; width = 52; }"
      "  : row { : edit_box { key = \"dec\"; label = \"Decimales:\"; edit_width = 4; }"
      "          : edit_box { key = \"factor\"; label = \"Tamano del decimal (0.7 = 70%):\"; edit_width = 5; } }"
      " }"
      " : boxed_column { label = \"Texto\";"
      "  : row { : edit_box { key = \"altura\"; label = \"Altura:\"; edit_width = 8; }"
      "          : edit_box { key = \"ancho\"; label = \"Factor de ancho:\"; edit_width = 6; } }"
      "  : popup_list { key = \"posicion\"; label = \"Lugar:\"; width = 52; }"
      "  : row { : edit_box { key = \"sep\"; label = \"Separacion en Y:\"; edit_width = 8; }"
      "          : edit_box { key = \"rotacion\"; label = \"Rotacion (grados):\"; edit_width = 6; } }"
      "  : edit_box { key = \"estilo\"; label = \"Estilo (si falta se usa Standard):\"; edit_width = 20; }"
      "  : toggle { key = \"elev\"; label = \"Texto en elevacion del punto (desactivado = Z 0)\"; }"
      " }"
      " : boxed_column { label = \"Capas y color\";"
      "  : popup_list { key = \"capas\"; label = \"Capas:\"; width = 52; }"
      "  : row { : edit_box { key = \"capa\"; label = \"Capa (o prefijo):\"; edit_width = 18; }"
      "          : edit_box { key = \"intervalo\"; label = \"Intervalo (m):\"; edit_width = 6; } }"
      "  : popup_list { key = \"color\"; label = \"Color:\"; width = 52; }"
      " }"
      " : toggle { key = \"reemplazar\"; label = \"Reemplazar las etiquetas que ESON ya les puso\"; }"
      " : text { key = \"aviso\"; width = 60; }"
      " ok_cancel;"
      "}")
    (write-line l f))
  (close f)
  ruta)

(defun eson:modos ()
  (mode_tile "intervalo" (if (= (get_tile "capas") "1") 0 1))
  (mode_tile "sep" (if (= (get_tile "posicion") "1") 0 1))
  (mode_tile "factor" (if (= (get_tile "formato") "0") 1 0)))

(defun eson:aceptar (/ r m)
  (setq r (mapcar '(lambda (c) (cons (car c) (get_tile (car c)))) eson:*claves-cfg*))
  (if (setq m (eson:error-cfg r))
    (set_tile "aviso" m)
    (progn (setq eson:*cfg* r) (done_dialog 1))))

(defun eson:dialogo (cfg / ruta id k)
  (setq ruta (eson:dcl) id (load_dialog ruta) eson:*cfg* nil)
  (if (and (>= id 0) (new_dialog "eson" id))
    (progn
      (foreach p eson:*popups*
        (start_list (car p)) (foreach s (cdr p) (add_list s)) (end_list))
      (foreach c eson:*claves-cfg* (set_tile (car c) (eson:a (car c) cfg)))
      (eson:modos)
      (action_tile "capas" "(eson:modos)")
      (action_tile "formato" "(eson:modos)")
      (action_tile "posicion" "(eson:modos)")
      (action_tile "accept" "(eson:aceptar)")
      (action_tile "cancel" "(done_dialog 0)")
      (setq k (start_dialog))
      (unload_dialog id))
    (alert "No se pudo abrir el cuadro de ESON."))
  (if (findfile ruta) (vl-file-delete ruta))
  (if (= k 1) eson:*cfg*))

;;; ------------------------------------------------------------- comando
(defun eson:fin ()
  (eson:limpiar-claves)
  (if eson:*marca* (progn (vla-EndUndoMark (vla-get-ActiveDocument (vlax-get-acad-object))) (setq eson:*marca* nil))))

;; Borra las etiquetas de ESON de los puntos marcados (claves ESON:H<handle>)
(defun eson:quitar-anteriores (/ ss i d x n)
  (setq n 0 i 0)
  (if (setq ss (ssget "_X" '((0 . "TEXT,MTEXT") (-3 ("MEMO_ESON")))))
    (repeat (sslength ss)
      (setq d (entget (ssname ss i) '("MEMO_ESON"))
            x (cdr (assoc 1005 (cdr (cadr (assoc -3 d))))))
      (if (and x (eval (eson:clave x))) (progn (entdel (ssname ss i)) (setq n (1+ n))))
      (setq i (1+ i))))
  n)

(defun c:ESON (/ *error* pre cfg ss i e dp n quitadas doc zmin zmax capas c)
  (defun *error* (m)
    (eson:fin)
    (if (not (wcmatch (strcase (cond (m) (""))) "*CANCEL*,*QUIT*,*EXIT*"))
      (princ (strcat "\nESON: " m)))
    (princ))
  (setq pre (ssget "_I"))
  (if (setq cfg (eson:dialogo (eson:ajustes)))
    (progn
      (eson:guardar cfg)
      (if (not (tblsearch "STYLE" (vl-string-trim " " (eson:a "estilo" cfg))))
        (progn
          (princ (strcat "\nEstilo " (eson:a "estilo" cfg) " no encontrado; se utilizara Standard."))
          (setq cfg (subst '("estilo" . "Standard") (assoc "estilo" cfg) cfg))))
      (if (and (or (= (eson:a "color" cfg) "1") (= (eson:a "capas" cfg) "2")) (not (eson:tabla-p)))
        (princ "\nNo hay tabla de colores en uso (TCOLOR, Usar): color por capa y una sola capa."))
      (if pre
        (setq ss (ssget "_I" '((0 . "POINT"))))
        (progn (prompt "\nSeleccione los puntos (POINT) de los sondajes: ") (setq ss (ssget '((0 . "POINT"))))))
      (if (null ss)
        (princ "\nNo se seleccionaron puntos (POINT).")
        (progn
          (regapp "MEMO_ESON")
          (setq doc (vla-get-ActiveDocument (vlax-get-acad-object)))
          (vla-StartUndoMark doc)
          (setq eson:*marca* T i 0 n 0 quitadas 0)
          (repeat (sslength ss)
            (eson:poner (eson:clave (cdr (assoc 5 (entget (ssname ss i))))) T)
            (setq i (1+ i)))
          (if (= (eson:a "reemplazar" cfg) "1") (setq quitadas (eson:quitar-anteriores)))
          (setq i 0)
          (repeat (sslength ss)
            (setq e (ssname ss i) dp (entget e) i (1+ i))
            (if (eson:etiqueta e dp cfg)
              (progn
                (setq n (1+ n) zmin (if zmin (min zmin (caddr (cdr (assoc 10 dp)))) (caddr (cdr (assoc 10 dp))))
                      zmax (if zmax (max zmax (caddr (cdr (assoc 10 dp)))) (caddr (cdr (assoc 10 dp))))
                      c (eson:nombre-capa (caddr (cdr (assoc 10 dp))) cfg))
                (if (not (member c capas)) (setq capas (cons c capas))))))
          (vla-EndUndoMark doc)
          (setq eson:*marca* nil)
          (eson:limpiar-claves)
          (princ (strcat "\nESON: " (itoa n) " etiquetas"
                         (if zmin (strcat " (Z de " (rtos zmin 2 2) " a " (rtos zmax 2 2) ")") "")
                         (if (= (length capas) 1) (strcat " en la capa " (car capas)) (strcat " en " (itoa (length capas)) " capas"))
                         "."))
          (if (> quitadas 0) (princ (strcat "\n  Se reemplazaron " (itoa quitadas) " etiquetas anteriores de ESON.")))
          (princ "\n  Para que no se encimen: RSON.")))))
  (princ))

(princ "\nESON 1.1 (Etiquetar sondajes) cargado.")
(princ)

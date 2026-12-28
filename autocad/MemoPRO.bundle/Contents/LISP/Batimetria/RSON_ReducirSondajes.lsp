;;; MemoPRO 3.2.20 - archivo generado por construir_bundle.py
;;; Origen: @fuente/RSON_ReducirSondajes.lsp

;;; ============================================================================
;;;  RSON_ReducirSondajes.lsp - Reducir sondajes ya dibujados (MemoPRO)  v1.0
;;;
;;;  RSON  Reduce los sondajes dibujados: puntos (POINT) con su etiqueta
;;;        (TEXT o MTEXT con la profundidad), etiquetas solas y bloques de
;;;        sondaje con atributo. Cada punto se junta con su etiqueta y se
;;;        quedan o se quitan juntos.
;;;
;;;  Métodos:
;;;   Plano  Sin encimar etiquetas, para el plano: se recorren del más somero
;;;          al más profundo (o al revés) y se queda cada sondaje cuya
;;;          etiqueta no toque la de uno que ya se quedó (con un margen). Así
;;;          se asegura que lo más somero aparece en el plano, como la
;;;          selección de sondas de HYPACK para cartas.
;;;   Celda  Uno por celda: el más somero, el más profundo, el más cercano al
;;;          centro de la celda o el primero dibujado.
;;;
;;;  Las etiquetas pueden decir la profundidad (5.30) o la cota (-5.30): se
;;;  ve comparándolas con su punto. Los que se quitan se borran o pasan a una
;;;  capa <capa>_ELIMINADOS apagada. U deshace todo.
;;; ============================================================================

(vl-load-com)

;; ---------------------------------------------------------------------------
;; Ajustes (se recuerdan con setenv)
;; ---------------------------------------------------------------------------
(defun rson:ajuste (k def) (cond ((getenv (strcat "MEMO_RSON_" k))) (def)))
(defun rson:recordar (k v) (setenv (strcat "MEMO_RSON_" k) v) v)
(defun rson:ajuste-num (k def / v) (if (setq v (distof (rson:ajuste k "") 2)) v def))
(defun rson:txt (v) (rtos v 2 2))

(defun rson:floor (v / n) (setq n (fix v)) (if (and (< v 0) (/= v n)) (1- n) n))

;; ---------------------------------------------------------------------------
;; Números de las etiquetas
;; ---------------------------------------------------------------------------
;; Texto sin los códigos de formato de MTEXT ({\fArial;...}, \P). Un cambio
;; de altura (\H) o un apilado (\S) justo después de los dígitos de una cifra
;; sin punto es su decimal más chico (como lo escribe ESON): pone el punto.
(defun rson:sin-punto-p (r)
  (and (> (strlen r) 0) (wcmatch (substr r (strlen r) 1) "#") (not (vl-string-search "." r))))
(defun rson:plano (s / i n c r dec)
  (setq i 1 n (strlen s) r "")
  (while (<= i n)
    (setq c (substr s i 1))
    (cond
      ((member c '("{" "}")) nil)
      ((= c "\\")
       (setq i (1+ i) c (substr s i 1))
       (cond ((member c '("P" "~")) (setq r (strcat r " ")))
             ((member c '("L" "l" "O" "o" "K" "k")) nil)
             ((= c "S")
              (if (rson:sin-punto-p r) (setq r (strcat r ".")))
              (setq i (1+ i))
              (while (and (<= i n) (/= (substr s i 1) ";"))
                (if (wcmatch (substr s i 1) "#") (setq r (strcat r (substr s i 1))))
                (setq i (1+ i))))
             (T (if (and (= c "H") (rson:sin-punto-p r)) (setq dec T))
                (while (and (<= i n) (/= (substr s i 1) ";")) (setq i (1+ i))))))
      (T (if (and dec (wcmatch c "#")) (setq r (strcat r ".")))
         (setq dec nil r (strcat r c))))
    (setq i (1+ i)))
  r)

;; El número de una etiqueta: "5.30", "-5.3", "5,30", "5.3 m". Otra cosa: nil
(defun rson:numero (s)
  (setq s (vl-string-trim " \t" (rson:plano s)))
  (setq s (vl-string-right-trim " mM" s))
  (setq s (vl-string-subst "." "," s))
  (if (and (/= s "") (wcmatch s "*#*")) (distof s 2)))

;; ---------------------------------------------------------------------------
;; Cajas: (xmin ymin xmax ymax)
;; ---------------------------------------------------------------------------
(defun rson:caja-pts (pts)
  (list (apply 'min (mapcar 'car pts)) (apply 'min (mapcar 'cadr pts))
        (apply 'max (mapcar 'car pts)) (apply 'max (mapcar 'cadr pts))))

(defun rson:union (a b)
  (cond ((null a) b) ((null b) a)
        (T (list (min (car a) (car b)) (min (cadr a) (cadr b))
                 (max (caddr a) (caddr b)) (max (cadddr a) (cadddr b))))))

(defun rson:cuadro (p lado / m)
  (setq m (/ lado 2.0))
  (list (- (car p) m) (- (cadr p) m) (+ (car p) m) (+ (cadr p) m)))

;; Caja de un TEXT o ATTRIB (con su giro), con textbox
(defun rson:caja-texto (d / tb p a c s x1 y1 x2 y2)
  (setq tb (textbox (list (cons 1 (cdr (assoc 1 d))) (cons 40 (cdr (assoc 40 d)))
                          (cons 41 (cond ((cdr (assoc 41 d))) (T 1.0)))
                          (cons 7 (cond ((cdr (assoc 7 d))) (T "Standard")))))
        p (cdr (assoc 10 d)) a (cond ((cdr (assoc 50 d))) (T 0.0)) c (cos a) s (sin a))
  (if tb
    (progn
      (setq x1 (car (car tb)) y1 (cadr (car tb)) x2 (car (cadr tb)) y2 (cadr (cadr tb)))
      (rson:caja-pts
        (mapcar '(lambda (q) (list (+ (car p) (- (* c (car q)) (* s (cadr q))))
                                   (+ (cadr p) (+ (* s (car q)) (* c (cadr q))))))
                (list (list x1 y1) (list x2 y1) (list x2 y2) (list x1 y2)))))))

;; Caja de un MTEXT: su ancho y alto reales (42 y 43) según el punto de inserción
(defun rson:caja-mtext (d / p w h at col fil x y)
  (setq p (cdr (assoc 10 d)) at (cond ((cdr (assoc 71 d))) (T 1))
        h (cond ((cdr (assoc 43 d))) ((cdr (assoc 40 d))) (T 1.0))
        w (cond ((cdr (assoc 42 d))) (T (* h 0.8 (strlen (rson:plano (cdr (assoc 1 d)))))))
        col (rem (1- at) 3) fil (/ (1- at) 3)
        x (- (car p) (* w (/ col 2.0))) y (+ (- (cadr p) h) (* h (/ fil 2.0))))
  (list x y (+ x w) (+ y h)))

;; ---------------------------------------------------------------------------
;; Leer los sondajes de la selección
;; Sondaje: (x y elev ents caja) ; elev: mayor = más somero
;; ---------------------------------------------------------------------------
(setq *rson:claves* nil *rson:marca* nil)
(defun rson:clave (pref ix iy) (read (strcat "RSON:" pref (itoa ix) "_" (itoa iy))))
;; Guarda v en la clave k (y la anota para limpiarla al final)
(defun rson:poner (k v)
  (if (null (eval k)) (setq *rson:claves* (cons k *rson:claves*)))
  (set k v))
(defun rson:limpiar-claves () (foreach s *rson:claves* (set s nil)) (setq *rson:claves* nil))

;; Distancia de un punto a una caja (0 si está adentro)
(defun rson:dist-caja (p c / dx dy)
  (setq dx (max (- (car c) (car p)) 0.0 (- (car p) (caddr c)))
        dy (max (- (cadr c) (cadr p)) 0.0 (- (cadr p) (cadddr c))))
  (sqrt (+ (* dx dx) (* dy dy))))

;; Lee la selección. cfg: zpuntos "Cota"/"Profundidad". Devuelve
;; (sondajes n-puntos n-con-etiqueta n-etiquetas-solas n-bloques signo omitidos h)
(defun rson:leer (ss cfg / i en d tipo puntos textos bloques s v caja sub ad h alto
                    g k mejor dmin q sondajes npu nce nes nbl voto signo omit cota-p etq)
  (setq i 0 omit 0 cota-p (= (cdr (assoc "zpuntos" cfg)) "Cota"))
  (repeat (sslength ss)
    (setq en (ssname ss i) d (entget en) tipo (cdr (assoc 0 d)) i (1+ i))
    (cond
      ((= tipo "POINT")
       ;; (x y elev ename n): elev mayor = más somero; n, para hallar sus etiquetas
       (setq q (cdr (assoc 10 d))
             puntos (cons (list (car q) (cadr q) (if cota-p (caddr q) (- (caddr q))) en i) puntos)))
      ((and (member tipo '("TEXT" "MTEXT")) (setq v (rson:numero (cdr (assoc 1 d)))))
       (setq caja (if (= tipo "TEXT") (rson:caja-texto d) (rson:caja-mtext d))
             alto (cons (cdr (assoc 40 d)) alto)
             textos (cons (list v en caja) textos)))
      ((= tipo "INSERT")
       (setq sub (entnext en) v nil caja nil)
       (while (and sub (setq ad (entget sub)) (= (cdr (assoc 0 ad)) "ATTRIB"))
         (if (= 0 (logand 1 (cond ((cdr (assoc 70 ad))) (T 0))))
           (progn
             (setq caja (rson:union caja (rson:caja-texto ad)))
             (if (null v) (setq v (rson:numero (cdr (assoc 1 ad)))))))
         (setq sub (entnext sub)))
       (if v
         (setq q (cdr (assoc 10 d)) bloques (cons (list (car q) (cadr q) v en caja) bloques))
         (setq omit (1+ omit))))
      (T (setq omit (1+ omit)))))
  ;; cada etiqueta con el punto más cercano a su caja, a no más de una
  ;; altura de texto (índice por celdas: una pasada)
  (setq h (if alto (rson:mediana alto) 1.0) g (max h 1e-6))
  (foreach p puntos
    (setq k (rson:clave "P" (rson:floor (/ (car p) g)) (rson:floor (/ (cadr p) g))))
    (rson:poner k (cons p (eval k))))
  ;; Con sondajes juntos una etiqueta puede quedar más cerca de otro punto:
  ;; primero el punto cuyo valor es el de la etiqueta (como cota o como
  ;; profundidad), luego el más cercano.
  (foreach t1 textos
    (setq mejor nil dmin nil caja (caddr t1) v (car t1))
    (foreach ix (rson:rango (/ (- (car caja) h) g) (/ (+ (caddr caja) h) g))
      (foreach iy (rson:rango (/ (- (cadr caja) h) g) (/ (+ (cadddr caja) h) g))
        (foreach p (eval (rson:clave "P" ix iy))
          (setq s (rson:dist-caja p caja))
          (if (<= s h)
            (progn
              (if (not (or (equal v (caddr p) 0.006) (equal v (- (caddr p)) 0.006))) (setq s (+ s h h)))
              (if (or (null dmin) (< s dmin)) (setq dmin s mejor p)))))))
    (if mejor
      (progn
        ;; ¿dice la cota (= elev) o la profundidad (= -elev)?
        (setq q (caddr mejor))
        (cond ((equal v q 0.006) (setq voto (cons 1 voto)))
              ((equal v (- q) 0.006) (setq voto (cons -1 voto))))
        (setq k (rson:clave "E" (nth 4 mejor) 0))
        (rson:poner k (cons t1 (eval k))))
      (setq nes (cons t1 nes))))
  (setq signo (cond ((and voto (> (apply '+ voto) 0)) "Cota")
                    ((and voto (< (apply '+ voto) 0)) "Profundidad")
                    (T (rson:ajuste "ETIQUETAS" "Profundidad"))))
  (setq npu (length puntos) nce 0 nbl (length bloques))
  (foreach p (reverse puntos)
    (setq etq (eval (rson:clave "E" (nth 4 p) 0)) caja nil)
    (if etq (setq nce (1+ nce)))
    (foreach t1 etq (setq caja (rson:union caja (caddr t1))))
    (setq sondajes (cons (list (car p) (cadr p) (caddr p) (cons (cadddr p) (mapcar 'cadr etq)) caja) sondajes)))
  (rson:limpiar-claves)
  (foreach t1 nes
    (setq caja (caddr t1)
          sondajes (cons (list (/ (+ (car caja) (caddr caja)) 2.0) (/ (+ (cadr caja) (cadddr caja)) 2.0)
                               (if (= signo "Cota") (car t1) (- (car t1))) (list (cadr t1)) caja)
                         sondajes)))
  (foreach b (reverse bloques)
    (setq sondajes (cons (list (car b) (cadr b) (if (= signo "Cota") (caddr b) (- (caddr b))) (list (cadddr b)) (nth 4 b))
                         sondajes)))
  (list (reverse sondajes) npu nce (length nes) nbl signo omit h))

;; Enteros de floor(a) a floor(b)
(defun rson:rango (a b / i r)
  (setq i (rson:floor b))
  (while (>= i (rson:floor a)) (setq r (cons i r) i (1- i)))
  r)

(defun rson:mediana (l) (nth (/ (length l) 2) (vl-sort l '<)))

;; ---------------------------------------------------------------------------
;; Reducir
;; ---------------------------------------------------------------------------
;; Orden de preferencia: somero primero (elev mayor), profundo primero, o
;; como están dibujados
(defun rson:ordenar (sondajes criterio)
  (cond ((= criterio "Somero") (vl-sort sondajes '(lambda (a b) (> (caddr a) (caddr b)))))
        ((= criterio "Profundo") (vl-sort sondajes '(lambda (a b) (< (caddr a) (caddr b)))))
        (T sondajes)))

;; La caja que ocupa un sondaje en el plano: la de su etiqueta; sin
;; etiqueta, un cuadro del tamaño dado
(defun rson:caja-de (s lado) (cond ((nth 4 s)) (T (rson:cuadro s lado))))

;; Plano: sin encimar. Devuelve (quedan quitados)
(defun rson:plano-sin-encimar (sondajes criterio margen lado / g cajas c k libre quedan quitados tamanos m)
  (setq m (/ margen 2.0))
  (foreach s sondajes
    (setq c (rson:caja-de s lado)
          tamanos (cons (max (- (caddr c) (car c)) (- (cadddr c) (cadr c))) tamanos)))
  (setq g (max (+ (if tamanos (rson:mediana tamanos) lado) margen) 1e-6))
  (foreach s (rson:ordenar sondajes criterio)
    (setq c (rson:caja-de s lado)
          c (list (- (car c) m) (- (cadr c) m) (+ (caddr c) m) (+ (cadddr c) m))
          libre T)
    (foreach ix (rson:rango (/ (car c) g) (/ (caddr c) g))
      (foreach iy (rson:rango (/ (cadr c) g) (/ (cadddr c) g))
        (if libre
          (foreach o (eval (rson:clave "C" ix iy))
            (if (and (< (car c) (caddr o)) (< (car o) (caddr c)) (< (cadr c) (cadddr o)) (< (cadr o) (cadddr c)))
              (setq libre nil))))))
    (if libre
      (progn
        (setq quedan (cons s quedan))
        (foreach ix (rson:rango (/ (car c) g) (/ (caddr c) g))
          (foreach iy (rson:rango (/ (cadr c) g) (/ (cadddr c) g))
            (setq k (rson:clave "C" ix iy))
            (rson:poner k (cons c (eval k))))))
      (setq quitados (cons s quitados))))
  (rson:limpiar-claves)
  (list (reverse quedan) (reverse quitados)))

;; ¿b es mejor que a para quedarse en su celda?
(defun rson:mejor-p (b a criterio tam / ca cb)
  (cond
    ((= criterio "Somero") (> (caddr b) (caddr a)))
    ((= criterio "Profundo") (< (caddr b) (caddr a)))
    ((= criterio "Centro")
     (setq ca (list (* tam (+ 0.5 (rson:floor (/ (car a) tam)))) (* tam (+ 0.5 (rson:floor (/ (cadr a) tam))))))
     (< (distance (list (car b) (cadr b)) ca) (distance (list (car a) (cadr a)) ca)))
    (T nil)))

;; Celda: uno por celda. Devuelve (quedan quitados)
(defun rson:celdas (sondajes criterio tam / k claves actual quedan quitados)
  (foreach s sondajes
    (setq k (rson:clave "K" (rson:floor (/ (car s) tam)) (rson:floor (/ (cadr s) tam)))
          actual (eval k))
    (cond
      ((null actual) (setq claves (cons k claves)) (rson:poner k s))
      ((rson:mejor-p s actual criterio tam) (setq quitados (cons actual quitados)) (rson:poner k s))
      (T (setq quitados (cons s quitados)))))
  (foreach k (reverse claves) (setq quedan (cons (eval k) quedan)))
  (rson:limpiar-claves)
  (list (reverse quedan) quitados))

(defun rson:reducir (sondajes cfg lado)
  (if (= (cdr (assoc "metodo" cfg)) "Celda")
    (rson:celdas sondajes (cdr (assoc "criterio" cfg)) (cdr (assoc "celda" cfg)))
    (rson:plano-sin-encimar sondajes (if (= (cdr (assoc "criterio" cfg)) "Centro") "Somero" (cdr (assoc "criterio" cfg)))
                            (cdr (assoc "margen" cfg)) lado)))

;; ---------------------------------------------------------------------------
;; Quitar: borrar o pasar a <capa>_ELIMINADOS (apagada)
;; ---------------------------------------------------------------------------
(defun rson:capa-elim (capa / nueva)
  (setq nueva (strcat capa "_ELIMINADOS"))
  (if (not (tblsearch "LAYER" nueva))
    (entmake (list '(0 . "LAYER") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbLayerTableRecord")
                   (cons 2 nueva) '(70 . 0) '(62 . -8) '(6 . "Continuous"))))
  nueva)

(defun rson:quitar (s modo / d sub ad n)
  (setq n 0)
  (foreach en (cadddr s)
    (if (= modo "Borrar")
      (if (entdel en) (setq n (1+ n)))
      (progn
        (setq d (entget en))
        (if (entmod (subst (cons 8 (rson:capa-elim (cdr (assoc 8 d)))) (assoc 8 d) d)) (setq n (1+ n)))
        (if (= (cdr (assoc 0 d)) "INSERT")
          (progn
            (setq sub (entnext en))
            (while (and sub (setq ad (entget sub)) (= (cdr (assoc 0 ad)) "ATTRIB"))
              (entmod (subst (cons 8 (rson:capa-elim (cdr (assoc 8 ad)))) (assoc 8 ad) ad))
              (setq sub (entnext sub)))
            (entupd en))))))
  n)

;; ---------------------------------------------------------------------------
;; Comando
;; ---------------------------------------------------------------------------
(defun rson:cfg ()
  (list (cons "metodo" (rson:ajuste "METODO" "Plano"))
        (cons "criterio" (rson:ajuste "CRITERIO" "Somero"))
        (cons "margen" (rson:ajuste-num "MARGEN" 0.2))
        (cons "celda" (rson:ajuste-num "CELDA" 5.0))
        (cons "lado" (rson:ajuste-num "LADO" 0.0))
        (cons "zpuntos" (rson:ajuste "ZPUNTOS" "Cota"))
        (cons "quitar" (rson:ajuste "QUITAR" "Capa"))))

(defun rson:pon (cfg k v) (subst (cons k v) (assoc k cfg) cfg))

(defun rson:guardar (cfg)
  (rson:recordar "METODO" (cdr (assoc "metodo" cfg)))
  (rson:recordar "CRITERIO" (cdr (assoc "criterio" cfg)))
  (rson:recordar "MARGEN" (rtos (cdr (assoc "margen" cfg)) 2 4))
  (rson:recordar "CELDA" (rtos (cdr (assoc "celda" cfg)) 2 4))
  (rson:recordar "LADO" (rtos (cdr (assoc "lado" cfg)) 2 4))
  (rson:recordar "ZPUNTOS" (cdr (assoc "zpuntos" cfg)))
  (rson:recordar "QUITAR" (cdr (assoc "quitar" cfg))))

(defun rson:lado (cfg h) (if (> (cdr (assoc "lado" cfg)) 0.0) (cdr (assoc "lado" cfg)) h))

(defun rson:mostrar (cfg h)
  (princ (strcat "\n  Metodo=" (if (= (cdr (assoc "metodo" cfg)) "Celda")
                                   (strcat "Celda de " (rson:txt (cdr (assoc "celda" cfg))))
                                   (strcat "Plano (sin encimar, margen " (rson:txt (cdr (assoc "margen" cfg)))
                                           ", puntos sin etiqueta " (rson:txt (rson:lado cfg h)) ")"))
                 "  Criterio=" (cdr (assoc "criterio" cfg))
                 "  Z de los puntos=" (cdr (assoc "zpuntos" cfg))
                 "  Quitados=" (if (= (cdr (assoc "quitar" cfg)) "Borrar") "se borran" "a capa _ELIMINADOS apagada"))))

(defun rson:pedir-num (msg def bits / v)
  (initget bits)
  (cond ((setq v (getdist (strcat msg " <" (rson:txt def) ">: ")))) (def)))

(defun rson:pedir-kw (palabras msg def / v)
  (initget palabras)
  (cond ((getkword (strcat msg " <" def ">: "))) (def)))

(defun rson:menu (cfg h / op)
  (rson:mostrar cfg h)
  (initget "Metodo Criterio Margen Tamano Celda Z Quitados")
  (setq op (getkword "\nOpción [Metodo/Criterio/Margen/Tamano/Celda/Z/Quitados] <Reducir>: "))
  (cond
    ((null op) nil)
    ((= op "Metodo")
     (rson:pon cfg "metodo" (rson:pedir-kw "Plano Celda" "\nPlano = sin encimar etiquetas; Celda = uno por celda [Plano/Celda]"
                                           (cdr (assoc "metodo" cfg)))))
    ((= op "Criterio")
     (rson:pon cfg "criterio" (rson:pedir-kw "Somero Profundo Centro Primero"
                                             "\n¿Cuál se queda? (Centro: sólo con Celda) [Somero/Profundo/Centro/Primero]"
                                             (cdr (assoc "criterio" cfg)))))
    ((= op "Margen") (rson:pon cfg "margen" (rson:pedir-num "\nEspacio mínimo entre etiquetas" (cdr (assoc "margen" cfg)) 4)))
    ((= op "Tamano") (rson:pon cfg "lado" (rson:pedir-num "\nEspacio de un punto sin etiqueta" (rson:lado cfg h) 6)))
    ((= op "Celda") (rson:pon cfg "celda" (rson:pedir-num "\nTamaño de la celda" (cdr (assoc "celda" cfg)) 6)))
    ((= op "Z")
     (rson:pon cfg "zpuntos" (rson:pedir-kw "Cota Profundidad"
                                            "\nZ de los puntos: Cota (Z negativa = hondo) o Profundidad (Z positiva = hondo) [Cota/Profundidad]"
                                            (cdr (assoc "zpuntos" cfg)))))
    ((= op "Quitados")
     (rson:pon cfg "quitar" (rson:pedir-kw "Capa Borrar" "\nLos que se quitan: a una capa _ELIMINADOS apagada o borrarlos [Capa/Borrar]"
                                           (cdr (assoc "quitar" cfg)))))))

(defun rson:error (m)
  (rson:limpiar-claves)
  (if *rson:marca* (progn (vla-EndUndoMark (vla-get-ActiveDocument (vlax-get-acad-object))) (setq *rson:marca* nil)))
  (if (and m (not (wcmatch (strcase m) "*CANCEL*,*QUIT*,*EXIT*,*ABORT*,*BREAK*")))
    (princ (strcat "\nRSON: " m)))
  (princ))

(defun c:RSON (/ *error* ss cfg r sondajes h res op listo nq doc)
  (defun *error* (m) (rson:error m))
  (princ "\nReducir sondajes dibujados (puntos, etiquetas y bloques de sondaje).")
  (princ "\nSeleccione los sondajes (Enter = todos los puntos, textos y bloques): ")
  (setq ss (ssget '((0 . "POINT,TEXT,MTEXT,INSERT"))))
  (if (null ss) (setq ss (ssget "_X" '((0 . "POINT,TEXT,MTEXT,INSERT")))))
  (cond
    ((null ss) (princ "\nNo hay sondajes."))
    (T
     (setq cfg (rson:cfg) r (rson:leer ss cfg) sondajes (car r) h (nth 7 r))
     (princ (strcat "\n  " (itoa (length sondajes)) " sondajes: " (itoa (nth 1 r)) " puntos ("
                    (itoa (nth 2 r)) " con etiqueta), " (itoa (nth 3 r)) " etiquetas solas, "
                    (itoa (nth 4 r)) " bloques. Las etiquetas dicen la "
                    (if (= (nth 5 r) "Cota") "cota (como la Z de su punto)." "profundidad.")
                    (if (> (nth 6 r) 0) (strcat " " (itoa (nth 6 r)) " objetos sin número no cuentan.") "")))
     (if (< (length sondajes) 2)
       (princ "\nNo hay nada que reducir.")
       (while (not listo)
         (setq op (rson:menu cfg h))
         (if op
           (progn
             (setq cfg op)
             ;; Z cambiada: volver a leer
             (setq r (rson:leer ss cfg) sondajes (car r)))
           (progn
             (rson:guardar cfg)
             (setq res (rson:reducir sondajes cfg (rson:lado cfg h)))
             (princ (strcat "\n  Quedan " (itoa (length (car res))) " de " (itoa (length sondajes))
                            "; se quitan " (itoa (length (cadr res))) "."))
             (setq op (rson:pedir-kw "Si Cambiar No" "\n¿Quitar esos sondajes? [Si/Cambiar/No]" "Si"))
             (cond
               ((= op "No") (setq listo T) (princ "\nNo se cambió nada."))
               ((= op "Si")
                (setq doc (vla-get-ActiveDocument (vlax-get-acad-object)))
                (vla-StartUndoMark doc) (setq *rson:marca* T nq 0)
                (foreach s (cadr res) (setq nq (+ nq (rson:quitar s (cdr (assoc "quitar" cfg))))))
                (vla-EndUndoMark doc) (setq *rson:marca* nil listo T)
                (princ (strcat "\n  Listo: " (itoa nq) " objetos "
                               (if (= (cdr (assoc "quitar" cfg)) "Borrar") "borrados" "en capas _ELIMINADOS (apagadas)")
                               ". U deshace."))))))))))
  (princ))

(princ "\nMemoPRO: RSON (reducir sondajes dibujados, sin encimar etiquetas o por celda).")
(princ)

;;; MemoPRO 3.2.19 - archivo generado por construir_bundle.py
;;; Origen: @fuente/HYP_LineasBordes.lsp

;;; =====================================================================
;;;  HYP_LineasBordes.lsp - Líneas planeadas y bordes de HYPACK (MemoPRO)  v1.2
;;;
;;;  Preparar en AutoCAD (o ZWCAD) lo que HYPACK necesita antes de salir a
;;;  levantar, y leer lo que ya está hecho en HYPACK:
;;;
;;;  LNWP  Líneas paralelas a un eje (línea o polilínea, con arcos): tantas
;;;        a cada lado, con separación, extensión en los extremos, sentido
;;;        igual o alternado y nombres consecutivos. Al final las exporta a
;;;        un .LNW si se quiere.
;;;  LNWT  Líneas transversales a un eje cada tantos metros, con largo a la
;;;        izquierda y a la derecha; el nombre es el cadenamiento (0+020).
;;;  ILNW  Importar un .LNW de HYPACK: una polilínea por línea, con nombre.
;;;  ELNW  Exportar líneas y polilíneas a un .LNW (los arcos van en tramos).
;;;  RLNW  Recortar líneas planeadas ya dibujadas a un polígono (borde): se
;;;        queda la parte de adentro (o la de afuera, si el borde es Outside).
;;;        Con Dentro también puede alargar hasta el borde las que no llegan
;;;        (ajustar al borde: alarga y recorta).
;;;        LNWP y LNWT también recortan al dibujar (opción Recortar).
;;;  IBRD  Importar un borde .BRD de HYPACK (polilínea cerrada).
;;;  EBRD  Exportar una polilínea cerrada (o círculo) a un borde .BRD.
;;;
;;;  Formatos (texto):
;;;   .LNW  LNS <número de líneas>
;;;         y por cada línea:  LIN <número de puntos>
;;;                            PTS <x> <y>     (uno por punto)
;;;                            LNN <nombre>
;;;                            EOL
;;;   .BRD  un punto por renglón: <x> <y>; el polígono termina repitiendo su
;;;         primer punto, y el último renglón es el punto de referencia: el
;;;         lado del borde donde está es el que HYPACK conserva. Dentro =
;;;         Inside (se eliminan los puntos de afuera); fuera = casilla
;;;         "Outside" del Editor de bordes (se eliminan los de adentro, como
;;;         en una isla).
;;;  Al leer se aceptan espacios, tabuladores, comas o punto y coma entre los
;;;  números, decimales con coma, renglones de más (encabezados) y, en .BRD,
;;;  varios polígonos o un borde sin el punto de referencia.
;;;
;;;  El nombre de cada línea se guarda en la polilínea (datos MEMO_HYP); ELNW
;;;  lo usa y respeta el orden en que se crearon. En cada borde importado se
;;;  guarda si es Outside, y EBRD lo propone al exportarlo (también propone
;;;  Outside si la capa se llama *ISLA*, como BORDE_ISLAS de BNP). Todo se
;;;  deshace con un U.
;;; =====================================================================

(vl-load-com)

(setq hyp:*app* "MEMO_HYP"
      hyp:*paso-arco* (/ pi 36.0)          ; un tramo cada 5 grados de arco
      hyp:*tol* 1e-6
      hyp:*max-lineas* 5000)

;;; Ajustes que se recuerdan de una vez a otra (getenv / setenv)
(setq hyp:*omision* '(("MEMO_HYP_SEP" . "20") ("MEMO_HYP_LADO" . "Ambos") ("MEMO_HYP_CANT" . "5")
                      ("MEMO_HYP_EJE" . "Si") ("MEMO_HYP_EXT" . "0") ("MEMO_HYP_ALT" . "No")
                      ("MEMO_HYP_PREF" . "L") ("MEMO_HYP_INICIO" . "1") ("MEMO_HYP_TEXTO" . "2.5")
                      ("MEMO_HYP_INTERVALO" . "20") ("MEMO_HYP_IZQ" . "50") ("MEMO_HYP_DER" . "50")
                      ("MEMO_HYP_CAD0" . "0") ("MEMO_HYP_EXTREMOS" . "Si") ("MEMO_HYP_TALT" . "No")
                      ("MEMO_HYP_TPREF" . "") ("MEMO_HYP_TTEXTO" . "2.5") ("MEMO_HYP_CARPETA" . "") ("MEMO_HYP_AJUSTAR" . "Si")))

(defun hyp:ajuste (k / v)
  (setq v (vl-catch-all-apply 'getenv (list k)))
  (if (and (= (type v) 'STR) (or (/= v "") (= k "MEMO_HYP_TPREF") (= k "MEMO_HYP_PREF")))
    v
    (cdr (assoc k hyp:*omision*))))

(defun hyp:recordar (k v) (vl-catch-all-apply 'setenv (list k v)))

(defun hyp:ajuste-num (k / v)
  (setq v (hyp:num (hyp:ajuste k)))
  (if v v (hyp:num (cdr (assoc k hyp:*omision*)))))

;;; ---------------------------------------------------------------------
;;; Textos y números
;;; ---------------------------------------------------------------------
;; Número escrito ("12,5", " 30 ", "-1.5e3"): el valor, o nil
(defun hyp:num (s / i c r)
  (setq r "" i 1)
  (if (= (type s) 'STR)
    (while (<= i (strlen s))
      (setq c (substr s i 1) i (1+ i))
      (cond ((= c ",") (setq r (strcat r ".")))
            ((/= c " ") (setq r (strcat r c))))))
  (if (/= r "") (distof r 1)))

;; Número como texto con hasta dec decimales, sin ceros de más
(defun hyp:txt (v dec / s)
  (setq s (rtos v 2 dec))
  (if (vl-string-search "." s)
    (progn
      (while (= (substr s (strlen s)) "0") (setq s (substr s 1 (1- (strlen s)))))
      (if (= (substr s (strlen s)) ".") (setq s (substr s 1 (1- (strlen s)))))))
  (if (= s "-0") "0" s))

;; Coordenada para los archivos: 2 decimales, como los escribe HYPACK
(defun hyp:coord (v) (rtos v 2 2))

;; Entero con ceros a la izquierda (7 3 -> "007")
(defun hyp:ceros (n dig / s)
  (setq s (itoa (abs n)))
  (while (< (strlen s) dig) (setq s (strcat "0" s)))
  (if (< n 0) (strcat "-" s) s))

;; Cadenamiento como texto: 1250 -> "1+250", 20.5 -> "0+020.5"
(defun hyp:cadena (v / neg km m s d)
  (setq neg (< v 0.0) v (abs v)
        v (/ (fix (+ (* v 1000.0) 0.5)) 1000.0)
        km (fix (/ (+ v 1e-9) 1000.0))
        m (- v (* km 1000.0))
        s (hyp:txt m 3)
        d (vl-string-search "." s))
  (while (< (if d d (strlen s)) 3) (setq s (strcat "0" s) d (if d (1+ d))))
  (strcat (if neg "-" "") (itoa km) "+" s))

;; Entero más chico >= x
(defun hyp:techo (x / f)
  (setq f (fix x))
  (if (> x f) (1+ f) f))

;; Partes de un renglón: separadas por espacios, tabuladores o punto y coma;
;; si así sale una sola, también por comas (y entonces la coma no es decimal)
(defun hyp:partes (s / r cur i c sep)
  (setq r nil cur "" i 1)
  (while (<= i (strlen s))
    (setq c (substr s i 1) i (1+ i))
    (if (member c '(" " "\t" ";"))
      (progn (if (/= cur "") (setq r (cons cur r))) (setq cur ""))
      (setq cur (strcat cur c))))
  (if (/= cur "") (setq r (cons cur r)))
  (setq r (reverse r))
  (if (and (= (length r) 1) (vl-string-search "," (car r)))
    (progn
      (setq s (car r) r nil cur "" i 1)
      (while (<= i (strlen s))
        (setq c (substr s i 1) i (1+ i))
        (if (= c ",")
          (progn (if (/= cur "") (setq r (cons cur r))) (setq cur ""))
          (setq cur (strcat cur c))))
      (if (/= cur "") (setq r (cons cur r)))
      (setq r (reverse r))))
  r)

;; Los primeros dos números de un renglón como (x y), o nil
(defun hyp:xy (partes / x y)
  (if (and (>= (length partes) 2)
           (setq x (hyp:num (car partes)))
           (setq y (hyp:num (cadr partes))))
    (list x y)))

;;; ---------------------------------------------------------------------
;;; Geometría
;;; ---------------------------------------------------------------------
(defun hyp:mismo-p (a b) (< (distance (list (car a) (cadr a)) (list (car b) (cadr b))) 1e-6))

;; Puntos del arco de p1 a p2 con abombado b, SIN p1 y CON p2
(defun hyp:arco (p1 p2 b / th n c d mx my ux uy h cx cy r a0 k res)
  (setq th (* 4.0 (atan b))
        n (max 1 (hyp:techo (- (/ (abs th) hyp:*paso-arco*) 1e-9)))
        c (distance (list (car p1) (cadr p1)) (list (car p2) (cadr p2))))
  (if (or (< (abs b) 1e-9) (< c 1e-9))
    (list p2)
    (progn
      (setq d (/ c 2.0)
            mx (/ (+ (car p1) (car p2)) 2.0) my (/ (+ (cadr p1) (cadr p2)) 2.0)
            ux (/ (- (car p2) (car p1)) c) uy (/ (- (cadr p2) (cadr p1)) c)
            h (/ (* d (cos (/ th 2.0))) (sin (/ th 2.0)))
            cx (- mx (* uy h)) cy (+ my (* ux h))
            r (abs (/ d (sin (/ th 2.0))))
            a0 (atan (- (cadr p1) cy) (- (car p1) cx))
            k 1)
      (while (< k n)
        (setq res (cons (list (+ cx (* r (cos (+ a0 (/ (* th k) n)))))
                              (+ cy (* r (sin (+ a0 (/ (* th k) n))))))
                        res)
              k (1+ k)))
      (reverse (cons (list (car p2) (cadr p2)) res)))))

;; Puntos (x y) de una LINE, LWPOLYLINE, POLYLINE 2D/3D o CIRCLE, con los
;; arcos en tramos. Devuelve (puntos cerrada-p), o nil si no se puede.
(defun hyp:vertices (e / d tipo pts vs b cerr z x210 p c r k v)
  (setq d (entget e) tipo (cdr (assoc 0 d)) x210 (cdr (assoc 210 d)))
  (cond
    ((= tipo "LINE")
     (list (list (list (car (cdr (assoc 10 d))) (cadr (cdr (assoc 10 d))))
                 (list (car (cdr (assoc 11 d))) (cadr (cdr (assoc 11 d)))))
           nil))
    ((= tipo "CIRCLE")
     (setq c (cdr (assoc 10 d)) r (cdr (assoc 40 d)) k 0)
     (if (and x210 (not (equal x210 '(0.0 0.0 1.0) 1e-9))) (setq c (trans c e 0)))
     (while (< k 72)
       (setq pts (cons (list (+ (car c) (* r (cos (* k (/ pi 36.0))))) (+ (cadr c) (* r (sin (* k (/ pi 36.0))))))
                       pts)
             k (1+ k)))
     (list (reverse pts) T))
    ((= tipo "LWPOLYLINE")
     (setq cerr (= 1 (logand 1 (cdr (assoc 70 d)))) z (cdr (assoc 38 d)))
     (foreach g d
       (cond ((= (car g) 10) (setq vs (cons (list (list (cadr g) (caddr g)) 0.0) vs)))
             ((and (= (car g) 42) vs) (setq vs (cons (list (car (car vs)) (cdr g)) (cdr vs))))))
     (setq vs (reverse vs))
     (if (and x210 (not (equal x210 '(0.0 0.0 1.0) 1e-9)))
       (setq vs (mapcar '(lambda (v) (list (trans (list (car (car v)) (cadr (car v)) (if z z 0.0)) e 0) (cadr v)))
                        vs)))
     (hyp:con-arcos vs cerr))
    ((and (= tipo "POLYLINE") (= 0 (logand 80 (cdr (assoc 70 d)))))
     (setq cerr (= 1 (logand 1 (cdr (assoc 70 d)))) p (entnext e))
     (while (and p (= (cdr (assoc 0 (setq v (entget p)))) "VERTEX"))
       (if (= 0 (logand 16 (cdr (assoc 70 v))))
         (setq vs (cons (list (cdr (assoc 10 v)) (if (assoc 42 v) (cdr (assoc 42 v)) 0.0)) vs)))
       (setq p (entnext p)))
     (hyp:con-arcos (reverse vs) cerr))))

;; vs: ((punto abombado) ...) -> (puntos cerrada-p), sin repetidos seguidos
(defun hyp:con-arcos (vs cerr / pts l)
  (if vs
    (progn
      (setq pts (list (list (car (car (car vs))) (cadr (car (car vs)))))
            l (if cerr (append vs (list (car vs))) vs))
      (while (cdr l)
        (foreach p (hyp:arco (car (car l)) (car (cadr l)) (cadr (car l)))
          (if (not (hyp:mismo-p p (car pts))) (setq pts (cons p pts))))
        (setq l (cdr l)))
      (if (and cerr (cdr pts) (hyp:mismo-p (car pts) (last pts)))
        (setq pts (cdr pts)))
      (list (reverse pts) cerr))))
;; Largo total de una lista de puntos
(defun hyp:largo (pts / s)
  (setq s 0.0)
  (while (cdr pts)
    (setq s (+ s (distance (car pts) (cadr pts))) pts (cdr pts)))
  s)

;; Dirección unitaria de a a b
(defun hyp:dir (a b / l)
  (setq l (distance a b))
  (list (/ (- (car b) (car a)) l) (/ (- (cadr b) (cadr a)) l)))

;; Sin puntos repetidos seguidos ni vértices en línea recta
(defun hyp:limpiar (pts / r u v)
  (foreach p pts
    (if (or (null r) (not (hyp:mismo-p p (car r)))) (setq r (cons p r))))
  (setq r (reverse r) pts (list (car r)))
  (while (cddr r)
    (setq u (hyp:dir (car pts) (cadr r)) v (hyp:dir (cadr r) (caddr r)))
    (if (or (> (abs (- (* (car u) (cadr v)) (* (cadr u) (car v)))) 1e-9)
            (< (+ (* (car u) (car v)) (* (cadr u) (cadr v))) 0.0))
      (setq pts (cons (cadr r) pts)))
    (setq r (cdr r)))
  (reverse (cons (cadr r) pts)))

;; Cruce de dos rectas (punto p con dirección u, punto q con dirección v)
(defun hyp:cruce (p u q v / den t1)
  (setq den (- (* (car u) (cadr v)) (* (cadr u) (car v))))
  (if (> (abs den) 1e-12)
    (progn
      (setq t1 (/ (- (* (- (car q) (car p)) (cadr v)) (* (- (cadr q) (cadr p)) (car v))) den))
      (list (+ (car p) (* t1 (car u))) (+ (cadr p) (* t1 (cadr u)))))))

;; Paralela a pts a la distancia d (positiva a la izquierda), con las
;; esquinas en punta. Como hace OFFSET, se quitan los tramos que al
;; recorrerse quedarían al revés (vueltas cerradas por dentro; todos los de
;; una pasada, y se repite) y los de los extremos que quedarían más cerca
;; del eje que la distancia.
(defun hyp:paralela (pts d / tramos n l res vuelta a b p u r tt cambia)
  (setq l pts)
  (while (cdr l)
    (setq a (car l) b (cadr l) u (hyp:dir a b) l (cdr l)
          tramos (cons (list (list (- (car a) (* d (cadr u))) (+ (cadr a) (* d (car u)))) u
                             (list (- (car b) (* d (cadr u))) (+ (cadr b) (* d (car u)))))
                       tramos)))
  (setq tramos (reverse tramos) cambia T)
  (while cambia
    (setq cambia nil n (length tramos)
          res (list (car (car tramos))) l tramos)
    (while (cdr l)
      (setq a (car l) b (cadr l) l (cdr l)
            p (hyp:cruce (car a) (cadr a) (car b) (cadr b)))
      (setq res (cons (if p p (car b)) res)))
    (setq res (reverse (cons (caddr (last tramos)) res)) vuelta nil)
    (if (> n 1)
      (progn
        ;; se quedan los tramos que no quedan al revés (todos de una pasada)
        (setq r res tt tramos l nil)
        (while tt
          (setq a (car r) b (cadr r) u (cadr (car tt)) r (cdr r))
          (if (<= (+ (* (- (car b) (car a)) (car u)) (* (- (cadr b) (cadr a)) (cadr u))) 1e-9)
            (setq vuelta T)
            (setq l (cons (car tt) l)))
          (setq tt (cdr tt)))
        (cond
          (vuelta (setq tramos (reverse l)))
          ((< (hyp:dist-eje (car res) pts) (- (abs d) 1e-6)) (setq vuelta T tramos (cdr tramos)))
          ((< (hyp:dist-eje (last res) pts) (- (abs d) 1e-6))
           (setq vuelta T tramos (reverse (cdr (reverse tramos))))))))
    (if vuelta (setq cambia (> (length tramos) 0))))
  (hyp:limpiar res))
;; Distancia de p a la polilínea pts
(defun hyp:dist-eje (p pts / m a b ax ay l2 tt q)
  (while (cdr pts)
    (setq a (car pts) b (cadr pts) pts (cdr pts)
          ax (- (car b) (car a)) ay (- (cadr b) (cadr a)) l2 (+ (* ax ax) (* ay ay))
          tt (if (> l2 0.0) (max 0.0 (min 1.0 (/ (+ (* (- (car p) (car a)) ax) (* (- (cadr p) (cadr a)) ay)) l2))) 0.0)
          q (distance (list (car p) (cadr p)) (list (+ (car a) (* tt ax)) (+ (cadr a) (* tt ay))))
          m (if m (min m q) q)))
  m)

;; Alarga los extremos de pts la distancia ext
(defun hyp:extender (pts ext / u v)
  (if (> ext 0.0)
    (progn
      (setq u (hyp:dir (cadr pts) (car pts))
            v (hyp:dir (cadr (reverse pts)) (last pts)))
      (append (list (list (+ (car (car pts)) (* ext (car u))) (+ (cadr (car pts)) (* ext (cadr u)))))
              (cdr (reverse (cdr (reverse pts))))
              (if (> (length pts) 1)
                (list (list (+ (car (last pts)) (* ext (car v))) (+ (cadr (last pts)) (* ext (cadr v))))))))
    pts))

;; Punto y dirección en el cadenamiento s (0 a largo) de pts
(defun hyp:en (pts s / acum primero l a b len u u0 r)
  (setq acum 0.0 primero T l pts)
  (while (and (null r) (cdr l))
    (setq a (car l) b (cadr l) l (cdr l) len (distance a b) u (hyp:dir a b))
    (cond
      ((and (not primero) (< (abs (- s acum)) 1e-6))
       ;; en un vértice: la bisectriz de los dos tramos
       (setq r (list a (hyp:unit (list (+ (car u0) (car u)) (+ (cadr u0) (cadr u))) u))))
      ((or (< s (- (+ acum len) 1e-6)) (null (cdr l)))
       (setq r (list (list (+ (car a) (* (- s acum) (car u))) (+ (cadr a) (* (- s acum) (cadr u)))) u))))
    (setq acum (+ acum len) u0 u primero nil))
  r)
(defun hyp:unit (v otro / l)
  (setq l (sqrt (+ (* (car v) (car v)) (* (cadr v) (cadr v)))))
  (if (> l 1e-9) (list (/ (car v) l) (/ (cadr v) l)) otro))

;; Un punto dentro del polígono (para el renglón final del .BRD)
(defun hyp:adentro (pts / ymin ymax y xs l a b k mejor ancho c)
  (setq ymin (apply 'min (mapcar 'cadr pts)) ymax (apply 'max (mapcar 'cadr pts)) k 1)
  (while (and (null mejor) (< k 40))
    ;; renglones a media altura y luego a otras alturas, sin tocar vértices
    (setq y (+ ymin (* (- ymax ymin) (+ 0.5 (* (if (= (rem k 2) 0) 1 -1) 0.0123 (/ k 2)))))
          y (if (or (<= y ymin) (>= y ymax)) (+ ymin (* (- ymax ymin) (/ k 41.0))) y)
          xs nil l (append pts (list (car pts))))
    (while (cdr l)
      (setq a (car l) b (cadr l) l (cdr l))
      (if (or (and (< (cadr a) y) (>= (cadr b) y)) (and (< (cadr b) y) (>= (cadr a) y)))
        (setq xs (cons (+ (car a) (/ (* (- y (cadr a)) (- (car b) (car a))) (- (cadr b) (cadr a)))) xs))))
    (setq xs (vl-sort xs '<) ancho 0.0)
    (while (cdr xs)
      (if (> (setq c (- (cadr xs) (car xs))) ancho)
        (setq ancho c mejor (list (/ (+ (car xs) (cadr xs)) 2.0) y)))
      (setq xs (cddr xs)))
    (setq k (1+ k)))
  mejor)

;; Un punto fuera del polígono (para un borde Outside): a la izquierda de
;; todo, a media altura
(defun hyp:afuera (pts / xmin xmax ymin ymax m)
  (setq xmin (apply 'min (mapcar 'car pts)) xmax (apply 'max (mapcar 'car pts))
        ymin (apply 'min (mapcar 'cadr pts)) ymax (apply 'max (mapcar 'cadr pts))
        m (max 1.0 (* 0.05 (max (- xmax xmin) (- ymax ymin)))))
  (list (- xmin m) (/ (+ ymin ymax) 2.0)))

;; ¿El punto p está dentro del polígono?
(defun hyp:dentro-p (p pts) (hyp:dentro-cerrado-p p (append pts (list (car pts)))))

;; Lo mismo con el polígono ya cerrado (el primer punto repetido al final)
(defun hyp:dentro-cerrado-p (p l / a b c)
  (while (cdr l)
    (setq a (car l) b (cadr l) l (cdr l))
    (if (and (/= (> (cadr a) (cadr p)) (> (cadr b) (cadr p)))
             (< (car p) (+ (car a) (/ (* (- (cadr p) (cadr a)) (- (car b) (car a))) (- (cadr b) (cadr a))))))
      (setq c (not c))))
  c)

;; Área (positiva) de un polígono
(defun hyp:area (pts / s l a b)
  (setq s 0.0 l (append pts (list (car pts))))
  (while (cdr l)
    (setq a (car l) b (cadr l) l (cdr l)
          s (+ s (- (* (car a) (cadr b)) (* (car b) (cadr a))))))
  (abs (/ s 2.0)))

;; Cómo queda el tramo a-b respecto al polígono cerrado l (el primer punto
;; repetido al final), en una sola pasada por sus lados: se anota dónde
;; cruza cada lado la recta del tramo y qué lados van sobre ella. Un punto
;; del tramo está adentro si a partir de él, hacia adelante en la recta, hay
;; un número impar de cruces (como el rayo de hyp:dentro-p, pero sobre la
;; recta del tramo); si queda sobre un lado, se queda de los dos lados.
;; Devuelve ((s1 s2 se-queda) ...) a lo largo del tramo, de 0 a su largo.
(defun hyp:partes-tramo (a b l fuera / len ux uy c d hc hd sc sd cruces col cortes r n m k dentro sobre)
  (setq len (distance a b) ux (/ (- (car b) (car a)) len) uy (/ (- (cadr b) (cadr a)) len)
        c (car l) hc (- (* (- (car c) (car a)) uy) (* (- (cadr c) (cadr a)) ux)))
  (while (cdr l)
    (setq d (cadr l) l (cdr l)
          hd (- (* (- (car d) (car a)) uy) (* (- (cadr d) (cadr a)) ux)))
    (cond
      ((and (< (abs hc) 1e-9) (< (abs hd) 1e-9))
       (setq sc (+ (* (- (car c) (car a)) ux) (* (- (cadr c) (cadr a)) uy))
             sd (+ (* (- (car d) (car a)) ux) (* (- (cadr d) (cadr a)) uy))
             col (cons (list (min sc sd) (max sc sd)) col)
             cortes (cons sc (cons sd cortes))))
      ((/= (> hc 0.0) (> hd 0.0))
       (setq sc (+ (* (- (car c) (car a)) ux) (* (- (cadr c) (cadr a)) uy))
             sd (+ (* (- (car d) (car a)) ux) (* (- (cadr d) (cadr a)) uy))
             sc (+ sc (* (- sd sc) (/ hc (- hc hd))))
             cruces (cons sc cruces) cortes (cons sc cortes))))
    (setq c d hc hd))
  ;; los cortes dentro del tramo, ordenados, con sus extremos
  (setq r (list 0.0))
  (foreach x (vl-sort cortes '<)
    (if (and (> x (+ (car r) 1e-9)) (< x (- len 1e-9))) (setq r (cons x r))))
  (setq cortes (reverse (cons len r)) r nil
        cruces (vl-sort cruces '<) n (length cruces) k 0)
  ;; k: cruces hasta el punto medio (van en orden, como los puntos medios)
  (while (cdr cortes)
    (setq m (/ (+ (car cortes) (cadr cortes)) 2.0))
    (while (and cruces (<= (car cruces) m)) (setq k (1+ k) cruces (cdr cruces)))
    (setq dentro (= 1 (rem (- n k) 2))
          sobre (vl-some '(lambda (i) (and (<= (- (car i) 1e-6) m) (<= m (+ (cadr i) 1e-6)))) col)
          r (cons (list (car cortes) (cadr cortes) (or sobre (if fuera (not dentro) dentro))) r)
          cortes (cdr cortes)))
  (reverse r))

;; Recorta la línea pts al polígono poli: las partes de adentro (o las de
;; afuera si fuera es T); lo que va justo sobre el borde se queda. Devuelve
;; ((puntos s0 s1) ...): cada parte y dónde empieza y termina, medido a lo
;; largo de la línea.
(defun hyp:recortar-s (pts poli fuera / cerr l a b u cur s0 acum piezas p1 p2 len r)
  (setq cerr (append poli (list (car poli))) l pts acum 0.0)
  (while (cdr l)
    (setq a (car l) b (cadr l) l (cdr l) len (distance a b))
    (if (> len 1e-9)
      (progn
        (setq u (list (/ (- (car b) (car a)) len) (/ (- (cadr b) (cadr a)) len)))
        (foreach i (hyp:partes-tramo a b cerr fuera)
          (setq p1 (list (+ (car a) (* (car i) (car u))) (+ (cadr a) (* (car i) (cadr u))))
                p2 (list (+ (car a) (* (cadr i) (car u))) (+ (cadr a) (* (cadr i) (cadr u)))))
          (if (caddr i)
            (if cur (setq cur (cons p2 cur)) (setq cur (list p2 p1) s0 (+ acum (car i))))
            (if cur (setq piezas (cons (list (reverse cur) s0 (+ acum (car i))) piezas) cur nil))))))
    (setq acum (+ acum len)))
  (if cur (setq piezas (cons (list (reverse cur) s0 acum) piezas)))
  (foreach q (reverse piezas)
    (if (> (hyp:largo (car q)) 1e-6) (setq r (cons (cons (hyp:limpiar (car q)) (cdr q)) r))))
  (reverse r))

(defun hyp:recortar (pts poli fuera) (mapcar 'car (hyp:recortar-s pts poli fuera)))

;; Ajustar al borde: alarga la línea por sus dos extremos hasta más allá del
;; polígono, la recorta, y se queda con las partes que tocan la línea
;; original. Así las que no llegan se alargan hasta el borde y las que se
;; pasan se cortan en él. (Sólo para Dentro.)
(defun hyp:ajustar (pts poli / xs ys d total r)
  (setq xs (append (mapcar 'car poli) (mapcar 'car pts)) ys (append (mapcar 'cadr poli) (mapcar 'cadr pts))
        d (+ 1.0 (distance (list (apply 'min xs) (apply 'min ys)) (list (apply 'max xs) (apply 'max ys))))
        total (+ (hyp:largo pts) d d))
  (foreach q (hyp:recortar-s (hyp:extender pts d) poli nil)
    (if (and (> (caddr q) (+ d 1e-6)) (< (cadr q) (- total d 1e-6))) (setq r (cons (car q) r))))
  (reverse r))

;; Recorte de una línea según rec = (polígono fuera-p ajustar-p)
(defun hyp:recortar-con (pts rec)
  (if (and (caddr rec) (not (cadr rec)))
    (hyp:ajustar pts (car rec))
    (hyp:recortar pts (car rec) (cadr rec))))

;; Aplica el recorte (poli fuera) a ((nombre pts) ...). Devuelve
;; (líneas quitadas partidas); las partes de más se llaman nombre-2, -3...
(defun hyp:aplicar-recorte (lineas recorte / r quitadas partidas piezas k)
  (setq quitadas 0 partidas 0)
  (princ (strcat "\n  Recortando " (itoa (length lineas)) " líneas a un polígono de "
                 (itoa (length (car recorte))) " vértices..."))
  (foreach l lineas
    (setq piezas (hyp:recortar-con (cadr l) recorte) k 0)
    (cond ((null piezas) (setq quitadas (1+ quitadas)))
          ((cdr piezas) (setq partidas (1+ partidas))))
    (foreach q piezas
      (setq k (1+ k) r (cons (list (if (= k 1) (car l) (strcat (car l) "-" (itoa k))) q) r))))
  (list (reverse r) quitadas partidas))

(defun hyp:aviso-recorte (quitadas partidas)
  (if (> quitadas 0)
    (princ (strcat "\n  " (itoa quitadas) (if (= quitadas 1) " línea queda" " líneas quedan")
                   " fuera del polígono: no se dibuja" (if (= quitadas 1) "." "n."))))
  (if (> partidas 0)
    (princ (strcat "\n  " (itoa partidas) (if (= partidas 1) " línea cruza" " líneas cruzan")
                   " el polígono más de una vez: cada parte de más se llama como la línea con -2, -3..."))))

;;; ---------------------------------------------------------------------
;;; Dibujo
;;; ---------------------------------------------------------------------
(defun hyp:capa (nombre color)
  (if (not (tblsearch "LAYER" nombre))
    (entmake (list '(0 . "LAYER") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbLayerTableRecord")
                   (cons 2 nombre) '(70 . 0) (cons 62 color) '(6 . "Continuous")))))

;; Polilínea 2D por pts, con datos MEMO_HYP: en las líneas planeadas
;; ((1000 . nombre) (1071 . orden)); en los bordes ((1070 . 1)) si es Outside
;; o ((1070 . 0)) si no. Devuelve su nombre de entidad, o nil.
(defun hyp:polilinea (pts capa cerrada datos / d)
  (regapp hyp:*app*)
  (setq d (append (list '(0 . "LWPOLYLINE") '(100 . "AcDbEntity") (cons 8 capa) '(100 . "AcDbPolyline")
                        (cons 90 (length pts)) (cons 70 (if cerrada 1 0)) '(38 . 0.0))
                  (mapcar '(lambda (p) (list 10 (car p) (cadr p))) pts)))
  (if datos (setq d (append d (list (list -3 (cons hyp:*app* datos))))))
  (if (entmake d) (entlast)))

;; Datos MEMO_HYP de una entidad: ((1000 . nombre) ...) o nil
(defun hyp:datos (e / x)
  (if (setq x (cdr (assoc -3 (entget e (list hyp:*app*))))) (cdr (car x))))

;; Dónde queda el punto del rótulo de una línea (medio texto antes del inicio);
;; sirve para encontrarlo: se compara con dos alturas de distancia
(defun hyp:inicio-rotulo (pts) (list (car (car pts)) (cadr (car pts))))

;; Rótulo del nombre antes del inicio de la línea, a lo largo de ella
(defun hyp:rotulo (pts nombre capa alto / a u ang izq)
  (setq u (hyp:dir (car pts) (cadr pts))
        ang (atan (cadr u) (car u))
        izq (and (> (car u) -1e-9) (or (> (car u) 1e-9) (> (cadr u) 0.0))) ; texto derecho
        a (list (- (car (car pts)) (* 0.5 alto (car u))) (- (cadr (car pts)) (* 0.5 alto (cadr u)))))
  (if (entmake (list '(0 . "TEXT") '(100 . "AcDbEntity") (cons 8 capa) '(100 . "AcDbText")
                     (list 10 (car a) (cadr a) 0.0) (cons 40 alto) (cons 1 nombre)
                     (cons 50 (if izq ang (+ ang pi)))
                     (cons 72 (if izq 2 0)) (list 11 (car a) (cadr a) 0.0)
                     '(100 . "AcDbText") '(73 . 2)))
    (entlast)))

(defun hyp:borrar (l) (foreach e l (if (entget e) (entdel e))))

;; Dibuja las líneas ((nombre pts) ...) con capa y rótulos. Devuelve las
;; entidades creadas, o nil si alguna no se pudo dibujar (y borra las demás).
(defun hyp:dibujar-lineas (lineas capa capa-txt alto / hechas e orden mal)
  (hyp:capa capa 4)
  (if (> alto 0.0) (hyp:capa capa-txt 2))
  (setq orden 0)
  (foreach l lineas
    (if (not mal)
      (if (setq e (hyp:polilinea (cadr l) capa nil (list (cons 1000 (car l)) (cons 1071 (setq orden (1+ orden))))))
        (progn
          (setq hechas (cons e hechas))
          (if (and (> alto 0.0) (setq e (hyp:rotulo (cadr l) (car l) capa-txt alto)))
            (setq hechas (cons e hechas))))
        (setq mal T))))
  (if mal
    (progn (hyp:borrar hechas) (princ "\nNo se pudo dibujar una de las líneas.") nil)
    (reverse hechas)))

;;; ---------------------------------------------------------------------
;;; Archivos
;;; ---------------------------------------------------------------------
(defun hyp:carpeta ()
  (hyp:ajuste "MEMO_HYP_CARPETA"))

(defun hyp:pedir-archivo (titulo ext guardar / f)
  (setq f (getfiled titulo (hyp:carpeta) ext (if guardar 1 0)))
  (if f (hyp:recordar "MEMO_HYP_CARPETA" (strcat (vl-filename-directory f) "\\")))
  f)

;; Renglones de un archivo de texto, o nil si no se puede abrir
(defun hyp:renglones (ruta / f s r)
  (if (setq f (open ruta "r"))
    (progn
      (while (setq s (read-line f)) (setq r (cons s r)))
      (close f)
      (cons T (reverse r)))))

;; Escribe los renglones; T si se pudo
(defun hyp:escribir (ruta renglones / f)
  (if (setq f (open ruta "w"))
    (progn
      (foreach s renglones (write-line s f))
      (close f)
      T)))

;; Lee un .LNW: ((nombre pts) ...) y avisos
(defun hyp:leer-lnw (renglones / lineas pts nombre clave partes declaradas avisos n sueltos p)
  (setq n 0 sueltos 0)
  (foreach s renglones
    (setq partes (hyp:partes s) clave (if partes (strcase (car partes))))
    (cond
      ((null partes))
      ((= clave "LNS") (setq declaradas (hyp:num (cadr partes))))
      ((= clave "LIN") (setq pts nil nombre nil))
      ((= clave "PTS")
       (if (setq p (hyp:xy (cdr partes)))
         (setq pts (cons p pts))
         (setq sueltos (1+ sueltos))))
      ((= clave "LNN")
       (setq nombre (vl-string-trim " \t" (substr (vl-string-left-trim " \t" s) 4))))
      ((= clave "EOL")
       (setq n (1+ n))
       (if (>= (length pts) 2)
         (setq lineas (cons (list (if (and nombre (/= nombre "")) nombre (itoa n)) (reverse pts)) lineas))
         (setq avisos (cons (strcat "La línea " (if nombre nombre (itoa n)) " tiene menos de 2 puntos: no se dibuja.")
                            avisos)))
       (setq pts nil nombre nil))))
  (if pts
    (setq n (1+ n)
          lineas (if (>= (length pts) 2)
                   (cons (list (if nombre nombre (itoa n)) (reverse pts)) lineas)
                   lineas)
          avisos (cons "La última línea no termina con EOL; se usó como está." avisos)))
  (if (> sueltos 0)
    (setq avisos (cons (strcat (itoa sueltos) " renglones PTS sin dos números: no se usan.") avisos)))
  (if (and declaradas (/= (fix declaradas) n) (> n 0))
    (setq avisos (cons (strcat "El archivo dice LNS " (itoa (fix declaradas)) " pero trae " (itoa n) " líneas.")
                       avisos)))
  (list (reverse lineas) (reverse avisos)))

;; Renglones del .LNW para ((nombre pts) ...)
(defun hyp:texto-lnw (lineas / r)
  (setq r (list (strcat "LNS " (itoa (length lineas)))))
  (foreach l lineas
    (setq r (cons (strcat "LIN " (itoa (length (cadr l)))) r))
    (foreach p (cadr l)
      (setq r (cons (strcat "PTS " (hyp:coord (car p)) " " (hyp:coord (cadr p))) r)))
    (setq r (cons (strcat "LNN " (car l)) r) r (cons "EOL" r)))
  (reverse r))

;; Lee un .BRD: (polígonos punto-de-referencia avisos). Cada polígono, sin
;; repetir el primer punto al final.
(defun hyp:leer-brd (renglones / pts p otros polis cur n ini adentro avisos resto)
  (setq otros 0)
  (foreach s renglones
    (if (setq p (hyp:xy (hyp:partes s)))
      (setq pts (cons p pts))
      (if (/= (vl-string-trim " \t" s) "") (setq otros (1+ otros)))))
  (setq pts (reverse pts) n 0)
  (if (> otros 0)
    (setq avisos (list (strcat (itoa otros) (if (= otros 1) " renglón" " renglones")
                               " sin coordenadas: no se usan."))))
  ;; cada polígono termina cuando se repite su primer punto (cur va al revés)
  (foreach p pts
    (cond
      ((and (>= n 3) (hyp:mismo-p p ini)) (setq polis (cons (reverse cur) polis) cur nil n 0))
      (T (if (= n 0) (setq ini p)) (setq cur (cons p cur) n (1+ n)))))
  (setq resto (reverse cur))
  (cond
    ((null resto))
    ((= (length resto) 1) (setq adentro (car resto)))
    ((and polis (= (length resto) 2))
     (setq adentro (car resto)
           avisos (cons "Al final sobra un punto que no es de ningún polígono: no se usa." avisos)))
    ((>= (length resto) 3)
     (setq polis (cons resto polis)
           avisos (cons "El último polígono no repite su primer punto: se cerró igual." avisos)))
    (T (setq avisos (cons "Al final sobran puntos que no forman un polígono: no se usan." avisos))))
  (setq polis (reverse polis))
  (if (and polis (null adentro))
    (setq avisos (cons "No trae el punto de referencia (último renglón): se toma como Inside." avisos)))
  (list polis adentro (reverse avisos)))

;;; ---------------------------------------------------------------------
;;; Opciones en la línea de comandos
;;; ---------------------------------------------------------------------
(defun hyp:si-no (pregunta def / r)
  (initget "Si No")
  (setq r (getkword (strcat pregunta " [Si/No] <" def ">: ")))
  (if r r def))

(defun hyp:pedir-dist (pregunta def minimo / r fin)
  (while (not fin)
    (setq r (getdist (strcat pregunta " <" (hyp:txt def 3) ">: ")))
    (cond ((null r) (setq r def fin T))
          ((< r minimo) (princ (strcat "\n  Debe ser al menos " (hyp:txt minimo 3) ".")))
          (T (setq fin T))))
  r)

(defun hyp:pedir-entero (pregunta def minimo maximo / r fin)
  (while (not fin)
    (setq r (getint (strcat pregunta " <" (itoa def) ">: ")))
    (cond ((null r) (setq r def fin T))
          ((or (< r minimo) (> r maximo))
           (princ (strcat "\n  Debe estar entre " (itoa minimo) " y " (itoa maximo) ".")))
          (T (setq fin T))))
  r)

;; Pide el eje: LINE, LWPOLYLINE o POLYLINE. Devuelve sus puntos limpios.
(defun hyp:pedir-eje (pregunta / s r pts)
  (while (null pts)
    (setq s (entsel pregunta))
    (cond
      ((null s) (setq pts 'NADA))
      ((not (member (cdr (assoc 0 (entget (car s)))) '("LINE" "LWPOLYLINE" "POLYLINE")))
       (princ "\n  Debe ser una línea o una polilínea."))
      ((null (setq r (hyp:vertices (car s))))
       (princ "\n  Esa polilínea no se puede usar (malla o superficie)."))
      ((or (< (length (car r)) 2) (< (hyp:largo (car r)) 1e-6))
       (princ "\n  Esa línea no tiene largo."))
      (T (setq pts (hyp:limpiar (if (cadr r) (append (car r) (list (car (car r)))) (car r)))))))
  (if (/= pts 'NADA) pts))

;; Pregunta si exporta y exporta; devuelve T si se escribió
(defun hyp:ofrecer-lnw (lineas / f)
  (if (= (hyp:si-no "\n¿Exportarlas a un archivo .LNW de HYPACK?" "Si") "Si")
    (if (setq f (hyp:pedir-archivo "Guardar líneas planeadas de HYPACK" "lnw" T))
      (if (hyp:escribir f (hyp:texto-lnw lineas))
        (progn (princ (strcat "\n  " (itoa (length lineas)) " líneas en " f)) T)
        (progn (princ (strcat "\n  No se pudo escribir " f " (¿abierto en otro programa?).")) nil)))))

;;; ---------------------------------------------------------------------
;;; Arranque y cierre de cada comando
;;; ---------------------------------------------------------------------
(setq hyp:*doc* nil hyp:*dimzin* nil hyp:*nuevas* nil)

(defun hyp:inicio ()
  (setq hyp:*doc* (vla-get-ActiveDocument (vlax-get-acad-object))
        hyp:*dimzin* (getvar "DIMZIN") hyp:*nuevas* nil)
  (setvar "DIMZIN" 0)
  (vla-StartUndoMark hyp:*doc*))

(defun hyp:fin ()
  (if hyp:*dimzin* (setvar "DIMZIN" hyp:*dimzin*))
  (if hyp:*doc* (vl-catch-all-apply 'vla-EndUndoMark (list hyp:*doc*)))
  (setq hyp:*doc* nil hyp:*dimzin* nil hyp:*nuevas* nil)
  (princ))

(defun hyp:error (cmd m)
  (if hyp:*nuevas* (hyp:borrar hyp:*nuevas*))
  (if (and m (not (wcmatch (strcase m) "*CANCEL*,*QUIT*,*EXIT*,*ABORT*")))
    (princ (strcat "\n" cmd ": " m)))
  (hyp:fin))

;;; ---------------------------------------------------------------------
;;; LNWP: líneas paralelas a un eje
;;; ---------------------------------------------------------------------
(defun hyp:cfg-p ()
  (list (cons "sep" (hyp:ajuste-num "MEMO_HYP_SEP"))
        (cons "lado" (hyp:ajuste "MEMO_HYP_LADO"))
        (cons "cant" (fix (hyp:ajuste-num "MEMO_HYP_CANT")))
        (cons "eje" (hyp:ajuste "MEMO_HYP_EJE"))
        (cons "ext" (hyp:ajuste-num "MEMO_HYP_EXT"))
        (cons "alt" (hyp:ajuste "MEMO_HYP_ALT"))
        (cons "pref" (hyp:ajuste "MEMO_HYP_PREF"))
        (cons "inicio" (fix (hyp:ajuste-num "MEMO_HYP_INICIO")))
        (cons "texto" (hyp:ajuste-num "MEMO_HYP_TEXTO"))
        (cons "recorte" nil)))

(defun hyp:guardar-p (cfg)
  (foreach k '(("sep" . "MEMO_HYP_SEP") ("lado" . "MEMO_HYP_LADO") ("cant" . "MEMO_HYP_CANT")
               ("eje" . "MEMO_HYP_EJE") ("ext" . "MEMO_HYP_EXT") ("alt" . "MEMO_HYP_ALT")
               ("pref" . "MEMO_HYP_PREF") ("inicio" . "MEMO_HYP_INICIO") ("texto" . "MEMO_HYP_TEXTO"))
    (hyp:recordar (cdr k) (hyp:valor-txt (cdr (assoc (car k) cfg))))))

(defun hyp:valor-txt (v)
  (cond ((= (type v) 'STR) v) ((= (type v) 'INT) (itoa v)) (T (hyp:txt v 6))))

(defun hyp:pon (cfg k v) (subst (cons k v) (assoc k cfg) cfg))

;; Nombres y distancias de las paralelas, de izquierda a derecha:
;; ((nombre distancia) ...), distancia positiva a la izquierda del eje
(defun hyp:lista-p (cfg / sep lado cant k r n dig)
  (setq sep (cdr (assoc "sep" cfg)) lado (cdr (assoc "lado" cfg)) cant (cdr (assoc "cant" cfg)))
  ;; r se arma al revés (de derecha a izquierda) y al final se voltea
  (if (member lado '("Ambos" "Izquierdo"))
    (progn (setq k cant) (while (> k 0) (setq r (cons (* k sep) r) k (1- k)))))
  (if (= (cdr (assoc "eje" cfg)) "Si") (setq r (cons 0.0 r)))
  (if (member lado '("Ambos" "Derecho"))
    (progn (setq k 1) (while (<= k cant) (setq r (cons (- (* k sep)) r) k (1+ k)))))
  (setq r (reverse r)
        n (1- (cdr (assoc "inicio" cfg)))
        dig (max 3 (strlen (itoa (+ n (length r))))))
  (mapcar '(lambda (d) (list (strcat (cdr (assoc "pref" cfg)) (hyp:ceros (setq n (1+ n)) dig)) d)) r))

;; Las líneas ((nombre pts) ...) para el eje
(defun hyp:calcular-p (eje cfg / k r pts)
  (setq k 0)
  (foreach l (hyp:lista-p cfg)
    (setq pts (hyp:extender (if (equal (cadr l) 0.0 1e-12) eje (hyp:paralela eje (cadr l)))
                            (cdr (assoc "ext" cfg))))
    (if (and (= (cdr (assoc "alt" cfg)) "Si") (= (rem k 2) 1)) (setq pts (reverse pts)))
    (setq r (cons (list (car l) pts) r) k (1+ k)))
  (reverse r))

;; Si hay recorte en cfg, recorta las líneas y avisa
(defun hyp:recortar-si (lineas cfg / r)
  (if (cdr (assoc "recorte" cfg))
    (progn
      (setq r (hyp:aplicar-recorte lineas (cdr (assoc "recorte" cfg))))
      (hyp:aviso-recorte (cadr r) (caddr r))
      (car r))
    lineas))

(defun hyp:menu-p (cfg / op v l)
  (setq l (hyp:lista-p cfg))
  (princ (strcat "\n  Separación=" (hyp:txt (cdr (assoc "sep" cfg)) 3)
                 "  Lado=" (cdr (assoc "lado" cfg))
                 "  Cantidad por lado=" (itoa (cdr (assoc "cant" cfg)))
                 "  Eje=" (cdr (assoc "eje" cfg))
                 "  Extender=" (hyp:txt (cdr (assoc "ext" cfg)) 3)
                 "  Alternar sentido=" (cdr (assoc "alt" cfg))
                 "\n  Nombres=" (if l (strcat (car (car l)) " a " (car (last l))) "(ninguna)")
                 " (" (itoa (length l)) " líneas)"
                 "  Texto=" (if (> (cdr (assoc "texto" cfg)) 0.0) (hyp:txt (cdr (assoc "texto" cfg)) 3) "sin nombres")
                 "  Recortar=" (hyp:txt-recorte (cdr (assoc "recorte" cfg)))))
  (initget "Separacion Lado Cantidad Eje eXtender Alternar Nombres Texto Recortar")
  (setq op (getkword "\nOpción [Separacion/Lado/Cantidad/Eje/eXtender/Alternar/Nombres/Texto/Recortar] <Dibujar>: "))
  (cond
    ((null op) nil)
    ((= op "Separacion")
     (list (hyp:pon cfg "sep" (hyp:pedir-dist "\nSeparación entre líneas" (cdr (assoc "sep" cfg)) 0.001))))
    ((= op "Lado")
     (initget "Ambos Izquierdo Derecho")
     (setq v (getkword (strcat "\nLado del eje [Ambos/Izquierdo/Derecho] <" (cdr (assoc "lado" cfg)) ">: ")))
     (list (if v (hyp:pon cfg "lado" v) cfg)))
    ((= op "Cantidad")
     (list (hyp:pon cfg "cant" (hyp:pedir-entero "\nLíneas a cada lado del eje" (cdr (assoc "cant" cfg)) 0 2000))))
    ((= op "Eje")
     (list (hyp:pon cfg "eje" (hyp:si-no "\n¿Incluir una línea sobre el eje?" (cdr (assoc "eje" cfg))))))
    ((= op "eXtender")
     (list (hyp:pon cfg "ext" (hyp:pedir-dist "\nAlargar cada línea en sus extremos" (cdr (assoc "ext" cfg)) 0.0))))
    ((= op "Alternar")
     (list (hyp:pon cfg "alt" (hyp:si-no "\n¿Alternar el sentido (una de ida, otra de vuelta)?" (cdr (assoc "alt" cfg))))))
    ((= op "Nombres")
     (setq v (getstring (strcat "\nPrefijo de los nombres (. = sin prefijo) <" (cdr (assoc "pref" cfg)) ">: ")))
     (cond ((= v ".") (setq cfg (hyp:pon cfg "pref" "")))
           ((/= v "") (setq cfg (hyp:pon cfg "pref" v))))
     (list (hyp:pon cfg "inicio" (hyp:pedir-entero "\nNúmero de la primera línea (la de más a la izquierda)"
                                                   (cdr (assoc "inicio" cfg)) 0 999999))))
    ((= op "Recortar") (list (hyp:pon cfg "recorte" (hyp:pedir-recorte))))
    ((= op "Texto")
     (list (hyp:pon cfg "texto" (hyp:pedir-dist "\nAltura del texto de los nombres (0 = sin nombres)"
                                                (cdr (assoc "texto" cfg)) 0.0))))))

(defun c:LNWP (/ *error* eje cfg r lineas fin resp)
  (defun *error* (m) (hyp:error "LNWP" m))
  (hyp:inicio)
  (princ "\nLíneas planeadas paralelas a un eje (HYPACK).")
  (if (setq eje (hyp:pedir-eje "\nSeleccione el eje (línea o polilínea): "))
    (progn
      (setq cfg (hyp:cfg-p))
      (while (not fin)
        (if (setq r (hyp:menu-p cfg))
          (setq cfg (car r))
          (cond
            ((null (hyp:lista-p cfg)) (princ "\n  No hay ninguna línea: cambie Lado, Cantidad o Eje."))
            ((> (length (hyp:lista-p cfg)) hyp:*max-lineas*)
             (princ (strcat "\n  Son más de " (itoa hyp:*max-lineas*) " líneas: aumente la separación.")))
            ((null (setq lineas (hyp:recortar-si (hyp:calcular-p eje cfg) cfg)))
             (princ "\n  Ninguna línea toca el polígono de recorte: revise Recortar."))
            (T
             (if (setq hyp:*nuevas* (hyp:dibujar-lineas lineas "HYP_LINEAS" "HYP_NOMBRES" (cdr (assoc "texto" cfg))))
               (progn
                 (princ (strcat "\n  " (itoa (length lineas)) " líneas en la capa HYP_LINEAS."))
                 (initget "Si Cambiar Quitar")
                 (setq resp (getkword "\n¿Están bien las líneas? [Si/Cambiar/Quitar] <Si>: "))
                 (cond
                   ((= resp "Cambiar") (hyp:borrar hyp:*nuevas*) (setq hyp:*nuevas* nil))
                   ((= resp "Quitar")
                    (hyp:borrar hyp:*nuevas*)
                    (setq hyp:*nuevas* nil fin T)
                    (princ "\nLíneas quitadas."))
                   (T
                    (setq hyp:*nuevas* nil fin T)
                    (hyp:guardar-p cfg)
                    (hyp:ofrecer-lnw lineas)
                    (princ "\nListo. U deshace las líneas."))))
               (setq fin T))))))))
  (hyp:fin))

;;; ---------------------------------------------------------------------
;;; LNWT: líneas transversales a un eje
;;; ---------------------------------------------------------------------
(defun hyp:cfg-t ()
  (list (cons "int" (hyp:ajuste-num "MEMO_HYP_INTERVALO"))
        (cons "izq" (hyp:ajuste-num "MEMO_HYP_IZQ"))
        (cons "der" (hyp:ajuste-num "MEMO_HYP_DER"))
        (cons "cad0" (hyp:ajuste-num "MEMO_HYP_CAD0"))
        (cons "extremos" (hyp:ajuste "MEMO_HYP_EXTREMOS"))
        (cons "alt" (hyp:ajuste "MEMO_HYP_TALT"))
        (cons "pref" (hyp:ajuste "MEMO_HYP_TPREF"))
        (cons "texto" (hyp:ajuste-num "MEMO_HYP_TTEXTO"))
        (cons "recorte" nil)))

(defun hyp:guardar-t (cfg)
  (foreach k '(("int" . "MEMO_HYP_INTERVALO") ("izq" . "MEMO_HYP_IZQ") ("der" . "MEMO_HYP_DER")
               ("cad0" . "MEMO_HYP_CAD0") ("extremos" . "MEMO_HYP_EXTREMOS") ("alt" . "MEMO_HYP_TALT")
               ("pref" . "MEMO_HYP_TPREF") ("texto" . "MEMO_HYP_TTEXTO"))
    (hyp:recordar (cdr k) (hyp:valor-txt (cdr (assoc (car k) cfg))))))

;; Cadenamientos de las transversales (los del dibujo, desde cad0)
(defun hyp:estaciones (largo cfg / int c0 k c r)
  (setq int (cdr (assoc "int" cfg)) c0 (cdr (assoc "cad0" cfg))
        k (hyp:techo (- (/ c0 int) 1e-9)))
  (while (<= (setq c (* k int)) (+ c0 largo 1e-6))
    (setq r (cons c r) k (1+ k)))
  (setq r (reverse r))
  (if (= (cdr (assoc "extremos" cfg)) "Si")
    (progn
      (if (or (null r) (> (abs (- (car r) c0)) 1e-6)) (setq r (cons c0 r)))
      (if (> (abs (- (last r) (+ c0 largo))) 1e-6) (setq r (append r (list (+ c0 largo)))))))
  r)

(defun hyp:calcular-t (eje cfg / largo k r pu p u izq der a b pts nombres)
  (setq largo (hyp:largo eje) k 0
        izq (cdr (assoc "izq" cfg)) der (cdr (assoc "der" cfg)))
  (foreach c (hyp:estaciones largo cfg)
    (setq pu (hyp:en eje (min largo (max 0.0 (- c (cdr (assoc "cad0" cfg)))))) p (car pu) u (cadr pu)
          a (list (- (car p) (* izq (cadr u))) (+ (cadr p) (* izq (car u))))
          b (list (+ (car p) (* der (cadr u))) (- (cadr p) (* der (car u))))
          pts (if (and (= (cdr (assoc "alt" cfg)) "Si") (= (rem k 2) 1)) (list b a) (list a b))
          r (cons (list (strcat (cdr (assoc "pref" cfg)) (hyp:cadena c)) pts) r)
          k (1+ k)))
  (reverse r))

(defun hyp:menu-t (cfg largo / op v n)
  (setq n (length (hyp:estaciones largo cfg)))
  (princ (strcat "\n  Largo del eje=" (hyp:txt largo 3)
                 "  Intervalo=" (hyp:txt (cdr (assoc "int" cfg)) 3)
                 "  Izquierda=" (hyp:txt (cdr (assoc "izq" cfg)) 3)
                 "  Derecha=" (hyp:txt (cdr (assoc "der" cfg)) 3)
                 "\n  Cadenamiento inicial=" (hyp:cadena (cdr (assoc "cad0" cfg)))
                 "  Extremos=" (cdr (assoc "extremos" cfg))
                 "  Alternar sentido=" (cdr (assoc "alt" cfg))
                 "  Prefijo=" (if (= (cdr (assoc "pref" cfg)) "") "(ninguno)" (cdr (assoc "pref" cfg)))
                 "  Texto=" (if (> (cdr (assoc "texto" cfg)) 0.0) (hyp:txt (cdr (assoc "texto" cfg)) 3) "sin nombres")
                 " (" (itoa n) " líneas)"
                 "\n  Recortar=" (hyp:txt-recorte (cdr (assoc "recorte" cfg)))))
  (initget "Intervalo Largo Cadenamiento Extremos Alternar Nombres Texto Recortar")
  (setq op (getkword "\nOpción [Intervalo/Largo/Cadenamiento/Extremos/Alternar/Nombres/Texto/Recortar] <Dibujar>: "))
  (cond
    ((null op) nil)
    ((= op "Intervalo")
     (list (hyp:pon cfg "int" (hyp:pedir-dist "\nDistancia entre transversales" (cdr (assoc "int" cfg)) 0.001))))
    ((= op "Largo")
     (setq cfg (hyp:pon cfg "izq" (hyp:pedir-dist "\nLargo a la izquierda del eje" (cdr (assoc "izq" cfg)) 0.0)))
     (list (hyp:pon cfg "der" (hyp:pedir-dist "\nLargo a la derecha del eje" (cdr (assoc "der" cfg)) 0.0))))
    ((= op "Cadenamiento")
     (setq v (getreal (strcat "\nCadenamiento del inicio del eje, en metros (1+250 = 1250) <"
                              (hyp:txt (cdr (assoc "cad0" cfg)) 3) ">: ")))
     (list (if v (hyp:pon cfg "cad0" (float v)) cfg)))
    ((= op "Extremos")
     (list (hyp:pon cfg "extremos" (hyp:si-no "\n¿Poner también una transversal en cada extremo del eje?"
                                              (cdr (assoc "extremos" cfg))))))
    ((= op "Alternar")
     (list (hyp:pon cfg "alt" (hyp:si-no "\n¿Alternar el sentido (una de ida, otra de vuelta)?" (cdr (assoc "alt" cfg))))))
    ((= op "Nombres")
     (setq v (getstring (strcat "\nPrefijo antes del cadenamiento (. = sin prefijo) <"
                                (cdr (assoc "pref" cfg)) ">: ")))
     (list (cond ((= v ".") (hyp:pon cfg "pref" "")) ((/= v "") (hyp:pon cfg "pref" v)) (T cfg))))
    ((= op "Recortar") (list (hyp:pon cfg "recorte" (hyp:pedir-recorte))))
    ((= op "Texto")
     (list (hyp:pon cfg "texto" (hyp:pedir-dist "\nAltura del texto de los nombres (0 = sin nombres)"
                                                (cdr (assoc "texto" cfg)) 0.0))))))

(defun c:LNWT (/ *error* eje cfg r lineas fin resp largo n)
  (defun *error* (m) (hyp:error "LNWT" m))
  (hyp:inicio)
  (princ "\nLíneas planeadas transversales a un eje (HYPACK).")
  (if (setq eje (hyp:pedir-eje "\nSeleccione el eje (línea o polilínea, en el sentido del cadenamiento): "))
    (progn
      (setq cfg (hyp:cfg-t) largo (hyp:largo eje))
      (while (not fin)
        (if (setq r (hyp:menu-t cfg largo))
          (setq cfg (car r))
          (progn
            (setq n (length (hyp:estaciones largo cfg)))
            (cond
              ((= n 0) (princ "\n  Ninguna transversal cae en el eje: revise el intervalo y el cadenamiento."))
              ((> n hyp:*max-lineas*)
               (princ (strcat "\n  Son más de " (itoa hyp:*max-lineas*) " líneas: aumente el intervalo.")))
              ((< (+ (cdr (assoc "izq" cfg)) (cdr (assoc "der" cfg))) 1e-6)
               (princ "\n  Las transversales no tendrían largo: revise Largo."))
              ((null (setq lineas (hyp:recortar-si (hyp:calcular-t eje cfg) cfg)))
               (princ "\n  Ninguna transversal toca el polígono de recorte: revise Recortar."))
              (T
               (if (setq hyp:*nuevas* (hyp:dibujar-lineas lineas "HYP_TRANSVERSALES" "HYP_NOMBRES"
                                                          (cdr (assoc "texto" cfg))))
                 (progn
                   (princ (strcat "\n  " (itoa (length lineas)) " transversales en la capa HYP_TRANSVERSALES, de "
                                  (car (car lineas)) " a " (car (last lineas)) "."))
                   (initget "Si Cambiar Quitar")
                   (setq resp (getkword "\n¿Están bien las líneas? [Si/Cambiar/Quitar] <Si>: "))
                   (cond
                     ((= resp "Cambiar") (hyp:borrar hyp:*nuevas*) (setq hyp:*nuevas* nil))
                     ((= resp "Quitar")
                      (hyp:borrar hyp:*nuevas*)
                      (setq hyp:*nuevas* nil fin T)
                      (princ "\nLíneas quitadas."))
                     (T
                      (setq hyp:*nuevas* nil fin T)
                      (hyp:guardar-t cfg)
                      (hyp:ofrecer-lnw lineas)
                      (princ "\nListo. U deshace las líneas."))))
                 (setq fin T)))))))))
  (hyp:fin))

;;; ---------------------------------------------------------------------
;;; RLNW: recortar líneas ya dibujadas
;;; ---------------------------------------------------------------------
;; El rótulo de una línea: TEXT de HYP_NOMBRES con su nombre junto al inicio
(defun hyp:buscar-rotulo (nombre inicio / ss i d e r)
  (if (setq ss (ssget "_X" '((0 . "TEXT") (8 . "HYP_NOMBRES"))))
    (progn
      (setq i 0)
      (while (and (null r) (< i (sslength ss)))
        (setq e (ssname ss i) d (entget e) i (1+ i))
        (if (and (= (cdr (assoc 1 d)) nombre)
                 (< (distance (list (car (cdr (assoc 11 d))) (cadr (cdr (assoc 11 d)))) inicio)
                    (* 2.0 (cdr (assoc 40 d)))))
          (setq r e)))))
  r)

(defun c:RLNW (/ *error* ss rec i e d r x pts piezas nombre orden capa rot alto k cambios
                 n-rec n-quit n-part hechas)
  (defun *error* (m) (hyp:error "RLNW" m))
  (hyp:inicio)
  (princ "\nSeleccione las líneas planeadas que va a recortar: ")
  (cond
    ((null (setq ss (ssget '((0 . "LINE,LWPOLYLINE,POLYLINE"))))) (princ "\nNada seleccionado."))
    ((null (setq rec (hyp:pedir-recorte))))
    (T
     (setq i 0 n-rec 0 n-quit 0 n-part 0)
     (princ (strcat "\nRecortando " (itoa (sslength ss)) " líneas a un polígono de " (itoa (length (car rec))) " vértices..."))
     ;; primero se calcula todo; luego se cambia el dibujo
     (while (< i (sslength ss))
       (setq e (ssname ss i) i (1+ i) d (entget e) r (hyp:vertices e))
       (if (and r (>= (length (car r)) 2) (not (equal (hyp:limpiar (car r)) (car rec) 1e-9)))
         (progn
           (setq pts (if (cadr r) (append (car r) (list (car (car r)))) (car r))
                 piezas (hyp:recortar-con pts rec))
           (if (not (and piezas (null (cdr piezas)) (equal (car piezas) (hyp:limpiar pts) 1e-6)))
             (setq cambios (cons (list e d pts piezas) cambios))))))
     (foreach c (reverse cambios)
       (setq e (car c) d (cadr c) pts (caddr c) piezas (cadddr c)
             x (hyp:datos e) nombre (cdr (assoc 1000 x)) orden (cdr (assoc 1071 x))
             capa (cdr (assoc 8 d))
             rot (if nombre (hyp:buscar-rotulo nombre (hyp:inicio-rotulo pts)))
             alto (if rot (cdr (assoc 40 (entget rot)))) k 0)
       (cond ((null piezas) (setq n-quit (1+ n-quit)))
             ((cdr piezas) (setq n-part (1+ n-part) n-rec (1+ n-rec)))
             (T (setq n-rec (1+ n-rec))))
       (foreach q piezas
         (setq k (1+ k)
               hechas (hyp:polilinea q capa nil
                                     (if nombre
                                       (list (cons 1000 (if (= k 1) nombre (strcat nombre "-" (itoa k))))
                                             (cons 1071 (if orden orden 1000000000))))))
         (if (and hechas rot)
           (hyp:rotulo q (if (= k 1) nombre (strcat nombre "-" (itoa k))) "HYP_NOMBRES" alto)))
       (if rot (entdel rot))
       (entdel e))
     (if (null cambios)
       (princ "\nNinguna línea cruza el polígono: no cambió nada.")
       (progn
         (if (> n-rec 0) (princ (strcat "\n" (itoa n-rec) (if (= n-rec 1) " línea recortada." " líneas recortadas."))))
         (if (> n-quit 0)
           (princ (strcat "\n" (itoa n-quit) (if (= n-quit 1) " línea quedó" " líneas quedaron")
                          " fuera del polígono: se borr" (if (= n-quit 1) "ó." "aron."))))
         (if (> n-part 0)
           (princ (strcat "\n" (itoa n-part) (if (= n-part 1) " se partió" " se partieron")
                          " en varias partes (nombre-2, -3...).")))
         (princ "\nU deshace el recorte.")))))
  (hyp:fin))

;;; ---------------------------------------------------------------------
;;; ILNW / ELNW
;;; ---------------------------------------------------------------------
(defun c:ILNW (/ *error* f r res lineas alto)
  (defun *error* (m) (hyp:error "ILNW" m))
  (hyp:inicio)
  (cond
    ((null (setq f (hyp:pedir-archivo "Abrir líneas planeadas de HYPACK" "lnw" nil))))
    ((null (setq r (hyp:renglones f))) (princ (strcat "\nNo se pudo abrir " f)))
    (T
     (setq res (hyp:leer-lnw (cdr r)) lineas (car res))
     (foreach a (cadr res) (princ (strcat "\n  " a)))
     (if (null lineas)
       (princ "\nEl archivo no trae líneas (LIN / PTS / LNN / EOL): ¿es un .LNW de HYPACK?")
       (progn
         (setq alto (if (= (hyp:si-no "\n¿Rotular el nombre de cada línea?" "Si") "Si")
                      (hyp:pedir-dist "\nAltura del texto" (hyp:ajuste-num "MEMO_HYP_TEXTO") 0.001)
                      0.0))
         (if (> alto 0.0) (hyp:recordar "MEMO_HYP_TEXTO" (hyp:txt alto 6)))
         (if (setq hyp:*nuevas* (hyp:dibujar-lineas lineas "HYP_LINEAS" "HYP_NOMBRES" alto))
           (progn
             (setq hyp:*nuevas* nil)
             (princ (strcat "\n" (itoa (length lineas)) " líneas en la capa HYP_LINEAS. U las deshace."))))))))
  (hyp:fin))

(defun c:ELNW (/ *error* ss i e d x lineas sin-nombre n f r nom)
  (defun *error* (m) (hyp:error "ELNW" m))
  (hyp:inicio)
  (princ "\nSeleccione las líneas planeadas (líneas y polilíneas): ")
  (if (setq ss (ssget '((0 . "LINE,LWPOLYLINE,POLYLINE"))))
    (progn
      (setq i 0 n 0 sin-nombre 0)
      (while (< i (sslength ss))
        (setq e (ssname ss i) i (1+ i)
              r (hyp:vertices e)
              x (hyp:datos e))
        (if (and r (>= (length (car r)) 2))
          (progn
            (setq nom (cdr (assoc 1000 x)))
            (if (null nom) (setq sin-nombre (1+ sin-nombre)))
            (setq lineas (cons (list (if (assoc 1071 x) (cdr (assoc 1071 x)) 1000000000) (setq n (1+ n)) nom
                                     (if (cadr r) (append (car r) (list (car (car r)))) (car r)))
                               lineas)))))
      ;; primero las que tienen orden (las de LNWP, LNWT, ILNW), luego las demás
      (setq lineas (vl-sort lineas '(lambda (a b) (if (= (car a) (car b)) (< (cadr a) (cadr b)) (< (car a) (car b)))))
            n 0
            lineas (mapcar '(lambda (l) (list (if (caddr l) (caddr l) (strcat "L" (hyp:ceros (setq n (1+ n)) 3)))
                                              (cadddr l)))
                           lineas))
      (if (> sin-nombre 0)
        (princ (strcat "\n  " (itoa sin-nombre) (if (= sin-nombre 1) " línea sin nombre: se llama" " líneas sin nombre: se llaman")
                       " L001, L002...")))
      (cond
        ((null lineas) (princ "\nNinguna de las seleccionadas se puede exportar."))
        ((setq f (hyp:pedir-archivo "Guardar líneas planeadas de HYPACK" "lnw" T))
         (if (hyp:escribir f (hyp:texto-lnw lineas))
           (princ (strcat "\n" (itoa (length lineas)) " líneas en " f))
           (princ (strcat "\nNo se pudo escribir " f " (¿abierto en otro programa?)."))))))
    (princ "\nNada seleccionado."))
  (hyp:fin))

;;; ---------------------------------------------------------------------
;;; IBRD / EBRD
;;; ---------------------------------------------------------------------
(defun c:IBRD (/ *error* f r res k e fuera n-fuera capa)
  (defun *error* (m) (hyp:error "IBRD" m))
  (hyp:inicio)
  (cond
    ((null (setq f (hyp:pedir-archivo "Abrir borde de HYPACK" "brd" nil))))
    ((null (setq r (hyp:renglones f))) (princ (strcat "\nNo se pudo abrir " f)))
    (T
     (setq res (hyp:leer-brd (cdr r)))
     (foreach a (caddr res) (princ (strcat "\n  " a)))
     (if (null (car res))
       (princ "\nEl archivo no trae un polígono (al menos 3 puntos X Y): ¿es un .BRD de HYPACK?")
       (progn
         (setq k 0 n-fuera 0)
         (foreach p (car res)
           ;; Outside: el punto de referencia queda fuera de este polígono
           (setq fuera (and (cadr res) (not (hyp:dentro-p (cadr res) p)))
                 capa (if fuera "HYP_BORDE_OUTSIDE" "HYP_BORDE"))
           (hyp:capa capa (if fuera 6 1))
           (if (setq e (hyp:polilinea p capa T (list (cons 1070 (if fuera 1 0)))))
             (setq hyp:*nuevas* (cons e hyp:*nuevas*) k (1+ k) n-fuera (+ n-fuera (if fuera 1 0)))))
         (setq hyp:*nuevas* nil)
         (princ (strcat "\n" (if (= k 1) "Borde" (strcat (itoa k) " bordes"))
                        (cond ((= n-fuera 0) " Inside (se conservan los puntos de adentro), en la capa HYP_BORDE")
                              ((= n-fuera k) " Outside (se conservan los puntos de afuera), en la capa HYP_BORDE_OUTSIDE")
                              (T (strcat ": " (itoa n-fuera) " Outside (capa HYP_BORDE_OUTSIDE) y "
                                         (itoa (- k n-fuera)) " Inside (capa HYP_BORDE)")))
                        (if (= k 1)
                          (strcat " (" (itoa (length (car (car res)))) " vértices, área "
                                  (hyp:txt (hyp:area (car (car res))) 2) ")")
                          "")
                        ". U lo deshace."))))))
  (hyp:fin))

;; Lado que se propone para un borde: el guardado por IBRD, Outside si la
;; capa es de islas, o Inside
(defun hyp:lado-borde (e / x d)
  (setq x (hyp:datos e) d (entget e))
  (cond ((assoc 1070 x) (if (= (cdr (assoc 1070 x)) 1) "Fuera" "Dentro"))
        ((wcmatch (strcase (cdr (assoc 8 d))) "*ISLA*") "Fuera")
        (T "Dentro")))


;; Pide un borde (polilínea cerrada o círculo). Devuelve (entidad puntos), o
;; nil con Enter.
(defun hyp:elegir-borde (pregunta / s r pts)
  (while (and (null pts) (setq s (entsel pregunta)))
    (cond
      ((not (member (cdr (assoc 0 (entget (car s)))) '("LWPOLYLINE" "POLYLINE" "CIRCLE")))
       (princ "\n  Debe ser una polilínea o un círculo."))
      ((or (null (setq r (hyp:vertices (car s)))) (< (length (car r)) 3))
       (princ "\n  Esa polilínea no tiene al menos 3 vértices."))
      ((< (hyp:area (car r)) 1e-6) (princ "\n  Esa polilínea no encierra ningún área."))
      (T
       (setq pts (car r))
       (if (not (cadr r)) (princ "\n  La polilínea no está cerrada: se cierra con su primer punto.")))))
  (if pts (list (car s) pts)))

;; Pide el polígono para recortar y qué parte se queda: (puntos fuera-p), o nil
(defun hyp:pedir-recorte (/ b lado)
  (if (setq b (hyp:elegir-borde "\nSeleccione el polígono para recortar las líneas (Enter = no recortar): "))
    (progn
      (setq lado (hyp:lado-borde (car b)))
      (initget "Dentro Fuera")
      (setq lado (cond ((getkword (strcat "\n¿Qué parte de las líneas se queda? Fuera = borde Outside (islas) [Dentro/Fuera] <"
                                         lado ">: ")))
                       (lado)))
      (list (cadr b) (= lado "Fuera")
            (if (= lado "Dentro")
              (= "Si" (hyp:recordar-si "MEMO_HYP_AJUSTAR"
                                       (hyp:si-no "\n¿Alargar hasta el borde las líneas que no llegan? (las que se pasan se cortan)"
                                                  (hyp:ajuste "MEMO_HYP_AJUSTAR")))))))))

(defun hyp:recordar-si (k v) (hyp:recordar k v) v)

(defun hyp:txt-recorte (r)
  (if r
    (strcat (cond ((cadr r) "fuera") ((caddr r) "ajustar al borde") (T "dentro"))
            " de un polígono de " (itoa (length (car r))) " vértices")
    "no"))

(defun c:EBRD (/ *error* b pts p f lado)
  (defun *error* (m) (hyp:error "EBRD" m))
  (hyp:inicio)
  (if (setq b (hyp:elegir-borde "\nSeleccione el borde (polilínea cerrada o círculo): "))
    (setq pts (cadr b)))
  (if pts
    (progn
      (setq lado (hyp:lado-borde (car b)))
      (initget "Dentro Fuera")
      (setq lado (cond ((getkword (strcat "\n¿Qué puntos conserva HYPACK? Fuera = casilla Outside (islas) [Dentro/Fuera] <"
                                         lado ">: ")))
                       (lado)))))
  (if pts
    (cond
      ((null (setq p (if (= lado "Fuera") (hyp:afuera pts) (hyp:adentro pts))))
       (princ "\nNo se encontró un punto dentro del borde."))
      ((setq f (hyp:pedir-archivo "Guardar borde de HYPACK" "brd" T))
       (if (hyp:escribir f (append (mapcar '(lambda (q) (strcat (hyp:coord (car q)) " " (hyp:coord (cadr q))))
                                            (append pts (list (car pts))))
                                    (list (strcat (hyp:coord (car p)) " " (hyp:coord (cadr p))))))
         (princ (strcat "\nBorde " (if (= lado "Fuera") "Outside" "Inside") " de " (itoa (length pts))
                        " vértices (área " (hyp:txt (hyp:area pts) 2) ") en " f))
         (princ (strcat "\nNo se pudo escribir " f " (¿abierto en otro programa?)."))))))
  (hyp:fin))

(princ "\nMemoPRO HYPACK v1.2: LNWP (paralelas), LNWT (transversales), RLNW (recortar), ILNW/ELNW (líneas .LNW), IBRD/EBRD (bordes .BRD).")
(princ)

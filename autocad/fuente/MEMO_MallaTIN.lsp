;;; =====================================================================
;;;  MEMO_MallaTIN.lsp - Malla desde PUNTOS con elevación (red de triángulos)
;;;  (se agrega al inicio de MP_MallaPuntos.lsp al construir el bundle)
;;;
;;;  Con los puntos (POINT con Z) se arma la red de triángulos de Delaunay
;;;  (TIN), como CivilCAD o Civil 3D. La Z de cada punto de la malla es la
;;;  del plano del triángulo que lo contiene: pasa exactamente por los
;;;  puntos medidos y entre ellos cambia en línea recta. Fuera del contorno
;;;  de los puntos (su envolvente) no se pone punto: no se inventa terreno.
;;;  Con la opción "Rellenar hasta el borde", ahí la malla sí sigue: toma la
;;;  Z del borde de la interpolación más cercano y sube con un talud
;;;  ("Porcentaje en talud" del cuadro, 50%) según se aleja de él, hasta el
;;;  borde del polígono (orilla del canal).
;;;
;;;  La triangulación es la de Delaunator (barrido desde el centro,
;;;  O(n log n)), pasada a AutoLISP con arreglos (safearray):
;;;    Delaunator - ISC License - Copyright (c) Mapbox
;;;    Permission to use, copy, modify, and/or distribute this software for
;;;    any purpose with or without fee is hereby granted, provided that the
;;;    above copyright notice and this permission notice appear in all
;;;    copies.
;;;    THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL
;;;    WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED
;;;    WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE
;;;    AUTHOR BE LIABLE FOR ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL
;;;    DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR
;;;    PROFITS, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER
;;;    TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR
;;;    PERFORMANCE OF THIS SOFTWARE.
;;;  Las coordenadas se pasan a enteros (décimas de milímetro, relativas a la
;;;  esquina de los datos): así la orientación de tres puntos sale exacta y
;;;  la red no se rompe con puntos alineados (transectos) o en cuadrícula.
;;;
;;;  MEMO_CONFIG:
;;;   MALLA_LADO_MAX    lado máximo de los triángulos; 0 = sin límite. Quita
;;;                     los triángulos largos que cruzan zonas sin datos.
;;;   MALLA_CURVA_CERO  SI = también usa puntos con Z = 0 (batimetría)
;;;   MALLA_RELLENO_TALUD  pendiente (%) del relleno hasta el borde (50;
;;;                     negativa = baja en lugar de subir). Es el
;;;                     "Porcentaje en talud" del cuadro de MLL: lo que se
;;;                     escribe ahí queda en MEMO_CONFIG.
;;; =====================================================================
(vl-load-com)

;;; Estado de la red mientras dura el comando (mpt:liberar lo borra)
(setq mpt:*x* nil mpt:*y* nil mpt:*z* nil          ; puntos: X Y enteros, Z
      mpt:*x0* 0.0 mpt:*y0* 0.0 mpt:*u* 1.0         ; esquina y unidad de los enteros
      mpt:*xm* 0.0 mpt:*ym* 0.0                     ; X Y enteros máximos
      mpt:*t* nil mpt:*h* nil mpt:*nt* 0            ; triángulos, aristas vecinas, cuántas
      mpt:*hprev* nil mpt:*hnext* nil mpt:*htri* nil mpt:*hhash* nil  ; casco al triangular
      mpt:*nh* 1 mpt:*cx* 0.0 mpt:*cy* 0.0 mpt:*inicio* 0
      mpt:*saltados* 0 mpt:*ultimo* 0 mpt:*lado2* 0.0 mpt:*capas* nil
      mpt:*proyectados* 0)                          ; puntos proyectados en un arroyo

;;; --- arreglos (safearray): acceso directo por índice ------------------
;; tipo: 3 = entero largo (vbLong), 5 = real (vbDouble)
(defun mpt:arreglo (tipo n) (vlax-make-safearray tipo (cons 0 (max 0 (1- n)))))
(defun mpt:lista (n v / r) (repeat n (setq r (cons v r))) r)
(defun mpt:px (i) (vlax-safearray-get-element mpt:*x* i))
(defun mpt:py (i) (vlax-safearray-get-element mpt:*y* i))
(defun mpt:pz (i) (vlax-safearray-get-element mpt:*z* i))
(defun mpt:gt (i) (vlax-safearray-get-element mpt:*t* i))
(defun mpt:gh (a i) (vlax-safearray-get-element a i))
(defun mpt:sh (a i v) (vlax-safearray-put-element a i v))

(setq mpt:*cuadro* nil)

;; Valor de MEMO_CONFIG (texto; "" sin valor). Los porcentajes que se dieron
;; en el cuadro de MLL (mpt:*cuadro*: lista de (clave . texto)) van primero.
(defun mpt:cfg (k) (cond ((cdr (assoc k mpt:*cuadro*))) (memo:cfg (memo:cfg k)) ("")))
(defun mpt:cfg-num (k) (if memo:cfg-num (memo:cfg-num k) 0.0))

;; Porcentaje escrito por el usuario (" 50 % ", "12,5"): el número, o nil si
;; no es un número entre -1000 y 1000
(defun mpt:pct (s / i c r v)
  (setq r "" i 1)
  (if (= (type s) 'STR)
    (while (<= i (strlen s))
      (setq c (substr s i 1) i (1+ i))
      (cond ((= c ",") (setq r (strcat r ".")))
            ((not (member c '(" " "%"))) (setq r (strcat r c))))))
  (if (and (/= r "") (setq v (distof r 2)) (<= (abs v) 1000.0)) v))

;; Porcentaje como texto, con hasta 2 decimales y sin ceros de más (50, 12.5)
(defun mpt:pct-txt (v / n e f)
  (setq n (fix (+ (* (abs v) 100.0) 0.5)) e (/ n 100) f (rem n 100))
  (strcat (if (and (< v 0.0) (> n 0)) "-" "") (itoa e)
          (cond ((= f 0) "")
                ((= (rem f 10) 0) (strcat "." (itoa (/ f 10))))
                ((< f 10) (strcat ".0" (itoa f)))
                (T (strcat "." (itoa f))))))

;;; --- geometría --------------------------------------------------------
;; (ay-cy)(bx-cx) - (ax-cx)(by-cy): negativo si a b c van contra reloj.
;; Con coordenadas enteras menores de 4e7 el resultado es exacto.
(defun mpt:orient (ax ay bx by cx cy)
  (- (* (- ay cy) (- bx cx)) (* (- ax cx) (- by cy))))

;; Orientación de (qx qy) con los puntos a y b (lo de arriba, con a y b por
;; su número; es lo que más se repite, por eso lee los arreglos directo)
(defun mpt:orient-i (qx qy a b / bx by)
  (setq bx (vlax-safearray-get-element mpt:*x* b) by (vlax-safearray-get-element mpt:*y* b))
  (- (* (- qy by) (- (vlax-safearray-get-element mpt:*x* a) bx))
     (* (- qx bx) (- (vlax-safearray-get-element mpt:*y* a) by))))

;; T si el punto m está claramente dentro del círculo del triángulo i j k
;; (horario). Casi sobre el círculo (cuatro puntos concíclicos, como en una
;; cuadrícula) cuenta como fuera: esa arista no se voltea.
(defun mpt:ilegal (i j k m / x y px py dx dy ex ey fx fy ap bp cp)
  (setq x mpt:*x* y mpt:*y*
        px (vlax-safearray-get-element x m) py (vlax-safearray-get-element y m)
        dx (- (vlax-safearray-get-element x i) px) dy (- (vlax-safearray-get-element y i) py)
        ex (- (vlax-safearray-get-element x j) px) ey (- (vlax-safearray-get-element y j) py)
        fx (- (vlax-safearray-get-element x k) px) fy (- (vlax-safearray-get-element y k) py)
        ap (+ (* dx dx) (* dy dy)) bp (+ (* ex ex) (* ey ey)) cp (+ (* fx fx) (* fy fy)))
  (< (+ (- (* dx (- (* ey cp) (* bp fy))) (* dy (- (* ex cp) (* bp fx)))) (* ap (- (* ex fy) (* ey fx))))
     (* -1e-12 (+ (* (abs dx) (+ (abs (* ey cp)) (abs (* bp fy))))
                  (* (abs dy) (+ (abs (* ex cp)) (abs (* bp fx))))
                  (* ap (+ (abs (* ex fy)) (abs (* ey fx))))))))

;; (r2 cx cy) del círculo por a b c, o nil si están alineados
(defun mpt:circulo (ax ay bx by cx cy / dx dy ex ey bl cl d u w)
  (setq dx (- bx ax) dy (- by ay) ex (- cx ax) ey (- cy ay)
        d (- (* dx ey) (* dy ex)))
  (if (/= d 0.0)
    (progn
      (setq bl (+ (* dx dx) (* dy dy)) cl (+ (* ex ex) (* ey ey))
            d (/ 0.5 d)
            u (* (- (* ey bl) (* dy cl)) d)
            w (* (- (* dx cl) (* ex bl)) d))
      (list (+ (* u u) (* w w)) (+ ax u) (+ ay w)))))

(defun mpt:d2 (a b / dx dy)
  (setq dx (- (mpt:px a) (mpt:px b)) dy (- (mpt:py a) (mpt:py b)))
  (+ (* dx dx) (* dy dy)))

;; Índice del punto más cerca de (x0 y0) sin contar "salvo"
(defun mpt:mas-cerca (n x0 y0 salvo / i d dmin r dx dy)
  (setq i 0 dmin nil r nil)
  (while (< i n)
    (if (/= i salvo)
      (progn
        (setq dx (- (mpt:px i) x0) dy (- (mpt:py i) y0) d (+ (* dx dx) (* dy dy)))
        (if (and (or (null dmin) (< d dmin)) (or (< salvo 0) (> d 0.0)))
          (setq dmin d r i))))
    (setq i (1+ i)))
  r)

;;; --- triangulación (Delaunator) ----------------------------------------
;; Ángulo aproximado desde el centro, para buscar en el casco
(defun mpt:clave (px py / dx dy s p)
  (setq dx (- px mpt:*cx*) dy (- py mpt:*cy*) s (+ (abs dx) (abs dy))
        p (if (> s 0.0) (/ dx s) 0.0))
  (rem (fix (* (/ (if (> dy 0.0) (- 3.0 p) (+ 1.0 p)) 4.0) mpt:*nh*)) mpt:*nh*))

(defun mpt:unir (a b)
  (mpt:sh mpt:*h* a b)
  (if (/= b -1) (mpt:sh mpt:*h* b a)))

(defun mpt:agregar (i0 i1 i2 a b c / tt)
  (setq tt mpt:*nt*)
  (mpt:sh mpt:*t* tt i0)
  (mpt:sh mpt:*t* (+ tt 1) i1)
  (mpt:sh mpt:*t* (+ tt 2) i2)
  (mpt:unir tt a)
  (mpt:unir (+ tt 1) b)
  (mpt:unir (+ tt 2) c)
  (setq mpt:*nt* (+ tt 3))
  tt)

;; Arista volteada del otro lado del casco (raro): corrige la referencia
(defun mpt:arreglar-casco (bl a / e fin)
  (setq e mpt:*inicio* fin nil)
  (while (not fin)
    (if (= (mpt:gh mpt:*htri* e) bl)
      (progn (mpt:sh mpt:*htri* e a) (setq fin T))
      (progn
        (setq e (mpt:gh mpt:*hprev* e))
        (if (= e mpt:*inicio*) (setq fin T))))))

;; Voltea aristas hasta que cumplan Delaunay (pila en lugar de recursión)
(defun mpt:legalizar (a / tr he pila b a0 ar al b0 bl p0 p1 hbl fin)
  (setq fin nil ar 0 tr mpt:*t* he mpt:*h*)
  (while (not fin)
    (setq b (vlax-safearray-get-element he a)
          a0 (- a (rem a 3))
          ar (+ a0 (rem (+ a 2) 3)))
    (if (= b -1)
      (if pila (setq a (car pila) pila (cdr pila)) (setq fin T))
      (progn
        (setq b0 (- b (rem b 3))
              al (+ a0 (rem (+ a 1) 3))
              bl (+ b0 (rem (+ b 2) 3))
              p0 (vlax-safearray-get-element tr ar)
              p1 (vlax-safearray-get-element tr bl))
        (if (mpt:ilegal p0 (vlax-safearray-get-element tr a) (vlax-safearray-get-element tr al) p1)
          (progn
            (vlax-safearray-put-element tr a p1)
            (vlax-safearray-put-element tr b p0)
            (setq hbl (vlax-safearray-get-element he bl))
            (if (= hbl -1) (mpt:arreglar-casco bl a))
            (mpt:unir a hbl)
            (mpt:unir b (vlax-safearray-get-element he ar))
            (mpt:unir ar bl)
            (setq pila (cons (+ b0 (rem (+ b 1) 3)) pila)))
          (if pila (setq a (car pila) pila (cdr pila)) (setq fin T))))))
  ar)

;; Agrega el punto i (afuera del casco actual) con sus triángulos
(defun mpt:insertar (i px py / start e q tt nn j key fin)
  (setq key (mpt:clave px py) j 0 fin nil)
  (while (and (not fin) (< j mpt:*nh*))
    (setq start (mpt:gh mpt:*hhash* (rem (+ key j) mpt:*nh*)))
    (if (and (/= start -1) (/= start (mpt:gh mpt:*hnext* start)))
      (setq fin T)
      (setq j (1+ j))))
  (if (not fin) (setq start mpt:*inicio*))
  (setq start (mpt:gh mpt:*hprev* start) e start fin nil)
  ;; primera arista del casco que el punto ve
  (while (not fin)
    (setq q (mpt:gh mpt:*hnext* e))
    (if (>= (mpt:orient-i px py e q) 0.0)
      (progn
        (setq e q)
        (if (= e start) (setq e -1 fin T)))
      (setq fin T)))
  (if (/= e -1)
    (progn
      (setq tt (mpt:agregar e i (mpt:gh mpt:*hnext* e) -1 -1 (mpt:gh mpt:*htri* e)))
      (mpt:sh mpt:*htri* i (mpt:legalizar (+ tt 2)))
      (mpt:sh mpt:*htri* e tt)
      ;; hacia adelante por el casco
      (setq nn (mpt:gh mpt:*hnext* e) fin nil)
      (while (not fin)
        (setq q (mpt:gh mpt:*hnext* nn))
        (if (< (mpt:orient-i px py nn q) 0.0)
          (progn
            (setq tt (mpt:agregar nn i q (mpt:gh mpt:*htri* i) -1 (mpt:gh mpt:*htri* nn)))
            (mpt:sh mpt:*htri* i (mpt:legalizar (+ tt 2)))
            (mpt:sh mpt:*hnext* nn nn)
            (setq nn q))
          (setq fin T)))
      ;; hacia atrás
      (if (= e start)
        (progn
          (setq fin nil)
          (while (not fin)
            (setq q (mpt:gh mpt:*hprev* e))
            (if (< (mpt:orient-i px py q e) 0.0)
              (progn
                (setq tt (mpt:agregar q i e -1 (mpt:gh mpt:*htri* e) (mpt:gh mpt:*htri* q)))
                (mpt:legalizar (+ tt 2))
                (mpt:sh mpt:*htri* q tt)
                (mpt:sh mpt:*hnext* e e)
                (setq e q))
              (setq fin T)))))
      ;; casco nuevo
      (setq mpt:*inicio* e)
      (mpt:sh mpt:*hprev* i e)
      (mpt:sh mpt:*hnext* e i)
      (mpt:sh mpt:*hprev* nn i)
      (mpt:sh mpt:*hnext* i nn)
      (mpt:sh mpt:*hhash* (mpt:clave px py) i)
      (mpt:sh mpt:*hhash* (mpt:clave (mpt:px e) (mpt:py e)) e))
    (setq mpt:*saltados* (1+ mpt:*saltados*))))

;; Triangula los n puntos de mpt:*x* mpt:*y*. Devuelve cuántos triángulos
;; hizo (0 si los puntos están alineados).
(defun mpt:triangular (n / i i0 i1 i2 ax ay bx by cxx cyy xmn ymn xmx ymx dmin c k
                         px py xp yp dists ids)
  (setq mpt:*nt* 0 mpt:*saltados* 0
        mpt:*t* (mpt:arreglo 3 (* 3 (max 1 (- (* 2 n) 5))))
        mpt:*h* (mpt:arreglo 3 (* 3 (max 1 (- (* 2 n) 5)))))
  (if (>= n 3)
    (progn
      (setq i 0 xmn 1e99 ymn 1e99 xmx -1e99 ymx -1e99)
      (while (< i n)
        (setq px (mpt:px i) py (mpt:py i)
              xmn (min xmn px) xmx (max xmx px) ymn (min ymn py) ymx (max ymx py) i (1+ i)))
      (setq cxx (/ (+ xmn xmx) 2.0) cyy (/ (+ ymn ymx) 2.0)
            ;; semilla: el punto más cerca del centro, el más cerca de él...
            i0 (mpt:mas-cerca n cxx cyy -1) ax (mpt:px i0) ay (mpt:py i0)
            i1 (mpt:mas-cerca n ax ay i0) bx (mpt:px i1) by (mpt:py i1)
            ;; ... y el que forma con ellos el círculo más chico
            i 0 dmin nil i2 nil)
      (while (< i n)
        (if (and (/= i i0) (/= i i1)
                 (setq c (mpt:circulo ax ay bx by (mpt:px i) (mpt:py i)))
                 (or (null dmin) (< (car c) dmin)))
          (setq dmin (car c) i2 i))
        (setq i (1+ i)))
      (if i2
        (progn
          (if (< (mpt:orient ax ay bx by (mpt:px i2) (mpt:py i2)) 0.0)
            (setq k i1 i1 i2 i2 k bx (mpt:px i1) by (mpt:py i1)))
          (setq c (mpt:circulo ax ay bx by (mpt:px i2) (mpt:py i2))
                mpt:*cx* (cadr c) mpt:*cy* (caddr c)
                i 0 dists nil)
          ;; los demás, por distancia al centro de ese círculo
          (while (< i n)
            (setq px (- (mpt:px i) mpt:*cx*) py (- (mpt:py i) mpt:*cy*)
                  dists (cons (+ (* px px) (* py py)) dists) i (1+ i)))
          (setq ids (vl-sort-i (reverse dists) '<) dists nil
                mpt:*nh* (max 1 (fix (+ 0.999999 (sqrt n))))
                mpt:*hprev* (mpt:arreglo 3 n)
                mpt:*hnext* (mpt:arreglo 3 n)
                mpt:*htri* (mpt:arreglo 3 n)
                mpt:*hhash* (mpt:arreglo 3 mpt:*nh*)
                mpt:*inicio* i0)
          (vlax-safearray-fill mpt:*hhash* (mpt:lista mpt:*nh* -1))
          (mpt:sh mpt:*hnext* i0 i1) (mpt:sh mpt:*hprev* i2 i1)
          (mpt:sh mpt:*hnext* i1 i2) (mpt:sh mpt:*hprev* i0 i2)
          (mpt:sh mpt:*hnext* i2 i0) (mpt:sh mpt:*hprev* i1 i0)
          (mpt:sh mpt:*htri* i0 0) (mpt:sh mpt:*htri* i1 1) (mpt:sh mpt:*htri* i2 2)
          (mpt:sh mpt:*hhash* (mpt:clave ax ay) i0)
          (mpt:sh mpt:*hhash* (mpt:clave bx by) i1)
          (mpt:sh mpt:*hhash* (mpt:clave (mpt:px i2) (mpt:py i2)) i2)
          (mpt:agregar i0 i1 i2 -1 -1 -1)
          (setq k 0 xp nil yp nil)
          (foreach i ids
            (setq px (mpt:px i) py (mpt:py i))
            (if (and (not (and xp (= px xp) (= py yp)))
                     (progn (setq xp px yp py) T)
                     (/= i i0) (/= i i1) (/= i i2))
              (mpt:insertar i px py))
            (if (= (rem (setq k (1+ k)) 5000) 0)
              (princ (strcat "\r  Triangulando: " (itoa k) " de " (itoa n) " puntos..."))))
          (setq mpt:*hprev* nil mpt:*hnext* nil mpt:*htri* nil mpt:*hhash* nil)))))
  (/ mpt:*nt* 3))

;;; --- ubicar un punto e interpolar ---------------------------------------
;; ¿(qx qy) dentro del triángulo tt (o sobre su borde)?
(defun mpt:dentro-p (qx qy tt / a b c)
  (setq a (mpt:gt tt) b (mpt:gt (+ tt 1)) c (mpt:gt (+ tt 2)))
  (and (>= (mpt:orient-i qx qy a b) 0.0) (>= (mpt:orient-i qx qy b c) 0.0)
       (>= (mpt:orient-i qx qy c a) 0.0)))

(defun mpt:buscar-todos (qx qy / tt r)
  (setq tt 0 r nil)
  (while (and (not r) (< tt mpt:*nt*))
    (if (mpt:dentro-p qx qy tt) (setq r tt))
    (setq tt (+ tt 3)))
  r)

;; Triángulo (índice de su primera arista) que contiene (qx qy), o nil si
;; queda fuera de la red. Camina desde el último triángulo visitado: los
;; puntos de la malla van en orden, así que casi siempre está al lado.
;; Las coordenadas van redondeadas a la unidad de la red: así la
;; orientación es exacta y el recorrido no se queda dando vueltas.
(defun mpt:localizar (qx qy / tt k a b h fin pasos r)
  (setq tt mpt:*ultimo* pasos 0 fin nil r nil)
  (while (not fin)
    (setq k 0 h nil)
    (while (and (< k 3) (not h))
      (setq a (vlax-safearray-get-element mpt:*t* (+ tt k))
            b (vlax-safearray-get-element mpt:*t* (+ tt (rem (+ k 1) 3))))
      (if (< (mpt:orient-i qx qy a b) 0.0) (setq h (+ tt k)) (setq k (1+ k))))
    (cond
      ((null h) (setq r tt fin T))                               ; adentro
      ((= (setq h (mpt:gh mpt:*h* h)) -1) (setq fin T))          ; fuera de la red
      ((> (setq pasos (1+ pasos)) (+ 50 mpt:*nt*))               ; no debería pasar
       (setq r (mpt:buscar-todos qx qy) fin T))
      (T (setq tt (- h (rem h 3))))))
  (setq mpt:*ultimo* (if r r tt))
  r)

;; ¿Algún lado del triángulo a b c es mayor que MALLA_LADO_MAX?
(defun mpt:largo-p (a b c)
  (and (> mpt:*lado2* 0.0)
       (or (> (mpt:d2 a b) mpt:*lado2*) (> (mpt:d2 b c) mpt:*lado2*) (> (mpt:d2 c a) mpt:*lado2*))))

;; Z de la red en el punto pt (x y) del dibujo, o nil fuera de ella
(defun mpt:z (pt / qx qy tt a b c wa wb wc w)
  (setq qx (/ (- (car pt) mpt:*x0*) mpt:*u*) qy (/ (- (cadr pt) mpt:*y0*) mpt:*u*))
  (if (and mpt:*nt* (> mpt:*nt* 0)
           (> qx -0.5) (> qy -0.5) (< qx (+ mpt:*xm* 0.5)) (< qy (+ mpt:*ym* 0.5))
           (setq tt (mpt:localizar (float (fix (+ qx 0.5))) (float (fix (+ qy 0.5))))))
    (progn
      (setq a (mpt:gt tt) b (mpt:gt (+ tt 1)) c (mpt:gt (+ tt 2)))
      (if (not (mpt:largo-p a b c))
        (progn
          (setq wa (mpt:orient-i qx qy b c)
                wb (mpt:orient (mpt:px a) (mpt:py a) qx qy (mpt:px c) (mpt:py c))
                wc (mpt:orient (mpt:px a) (mpt:py a) (mpt:px b) (mpt:py b) qx qy)
                w (+ wa wb wc))
          (if (/= w 0.0)
            (/ (+ (* wa (mpt:pz a)) (* wb (mpt:pz b)) (* wc (mpt:pz c))) w)
            (/ (+ (mpt:pz a) (mpt:pz b) (mpt:pz c)) 3.0)))))))

;;; --- preparar la red ------------------------------------------------------
;; Lado típico (mediana de una muestra) y más largo de la red, en unidades
;; del dibujo
(defun mpt:lados (/ tt paso a b c l1 l2 l3 mayor muestra)
  (setq tt 0 mayor 0.0 muestra nil paso (* 3 (max 1 (/ mpt:*nt* 1200))))
  (while (< tt mpt:*nt*)
    (setq a (mpt:gt tt) b (mpt:gt (+ tt 1)) c (mpt:gt (+ tt 2))
          l1 (mpt:d2 a b) l2 (mpt:d2 b c) l3 (mpt:d2 c a)
          mayor (max mayor l1 l2 l3))
    (if (= (rem tt paso) 0) (setq muestra (cons l1 (cons l2 (cons l3 muestra)))))
    (setq tt (+ tt 3)))
  (list (* mpt:*u* (sqrt (nth (nth (/ (length muestra) 2) (vl-sort-i muestra '<)) muestra)))
        (* mpt:*u* (sqrt mayor))))

;; datos: lista de (capa x y z). Deja fuera los puntos de la capa de la
;; malla (son de una malla anterior) y los de Z = 0 (salvo cero = T); junta
;; los repetidos (misma X,Y) promediando su Z, y arma la red.
;; Devuelve (puntos zmin zmax triángulos lado-típico lado-mayor (x0 y0 x1 y1))
;; o nil; (x0 y0 x1 y1) es el rectángulo de los puntos usados.
(defun mpt:preparar (datos capa-malla cero lado-max / pts de-malla ceros x0 y0 x1 y1 m u
                       lx ly lz rx ry rz claves xx yy z gx gy gs cuenta rep n zmin zmax ntri lados)
  (setq de-malla 0 ceros 0 x0 1e99 y0 1e99 x1 -1e99 y1 -1e99 zmin 1e99 zmax -1e99)
  (foreach d datos
    (cond
      ((and capa-malla (= (strcase (car d)) (strcase capa-malla))) (setq de-malla (1+ de-malla)))
      ((and (not cero) (equal (cadddr d) 0.0 1e-9)) (setq ceros (1+ ceros)))
      (T
       (setq pts (cons (cdr d) pts)
             x0 (min x0 (cadr d)) x1 (max x1 (cadr d))
             y0 (min y0 (caddr d)) y1 (max y1 (caddr d))
             zmin (min zmin (cadddr d)) zmax (max zmax (cadddr d))))))
  (if (> de-malla 0)
    (princ (strcat "\n  " (itoa de-malla) " puntos de la capa " capa-malla " (malla anterior): no se usan.")))
  (if (> ceros 0)
    (princ (strcat "\n  " (itoa ceros) " puntos con Z = 0: no se usan (para usarlos: MEMO_CONFIG > MALLA_CURVA_CERO = SI).")))
  (setq m (length pts) mpt:*nt* 0)
  (cond
    ((< m 3)
     (princ (strcat "\nERROR: se necesitan al menos 3 puntos con elevación (hay " (itoa m) ")."))
     nil)
    (T
     ;; enteros relativos a la esquina: décimas de milímetro (más grueso si
     ;; el área pasa de 4 km, para que la orientación siga exacta)
     (setq u (max 0.0001 (/ (max (- x1 x0) (- y1 y0)) 4e7))
           mpt:*x0* x0 mpt:*y0* y0 mpt:*u* u)
     (foreach p pts
       (setq lx (cons (float (fix (+ 0.5 (/ (- (car p) x0) u)))) lx)
             ly (cons (float (fix (+ 0.5 (/ (- (cadr p) y0) u)))) ly)
             lz (cons (float (caddr p)) lz)))
     (setq rx (mpt:arreglo 5 m) ry (mpt:arreglo 5 m) rz (mpt:arreglo 5 m))
     (vlax-safearray-fill rx lx)
     (vlax-safearray-fill ry ly)
     (vlax-safearray-fill rz lz)
     ;; repetidos: misma clave tras ordenar
     (setq claves (mapcar '(lambda (a b) (+ (* a 4.1e7) b)) lx ly)
           lx nil ly nil lz nil gx nil rep 0)
     (foreach i (vl-sort-i claves '<)
       (setq xx (vlax-safearray-get-element rx i) yy (vlax-safearray-get-element ry i)
             z (vlax-safearray-get-element rz i))
       (if (and gx (= xx gx) (= yy gy))
         (setq gs (+ gs z) cuenta (1+ cuenta) rep (1+ rep))
         (progn
           (if gx (setq lx (cons gx lx) ly (cons gy ly) lz (cons (/ gs cuenta) lz)))
           (setq gx xx gy yy gs z cuenta 1))))
     (setq lx (cons gx lx) ly (cons gy ly) lz (cons (/ gs cuenta) lz)
           rx nil ry nil rz nil claves nil
           n (length lx)
           mpt:*xm* (float (fix (+ 0.5 (/ (- x1 x0) u))))       ; X Y enteros más grandes
           mpt:*ym* (float (fix (+ 0.5 (/ (- y1 y0) u))))
           mpt:*x* (mpt:arreglo 5 n) mpt:*y* (mpt:arreglo 5 n)
           mpt:*z* (mpt:arreglo 5 n))
     (vlax-safearray-fill mpt:*x* lx)
     (vlax-safearray-fill mpt:*y* ly)
     (vlax-safearray-fill mpt:*z* lz)
     (setq lx nil ly nil lz nil)
     (if (> rep 0)
       (princ (strcat "\n  " (itoa rep) " puntos repetidos (misma X,Y): se promedió su Z.")))
     (princ (strcat "\nTriangulando " (itoa n) " puntos..."))
     (setq ntri (if (>= n 3) (mpt:triangular n) 0)
           mpt:*ultimo* 0
           mpt:*lado2* (if (and lado-max (> lado-max 0.0)) (expt (/ lado-max u) 2) 0.0))
     (cond
       ((< n 3)
        (princ "\nERROR: se necesitan al menos 3 puntos en lugares distintos.")
        nil)
       ((= ntri 0)
        (princ "\nERROR: los puntos están todos en una línea; no forman triángulos.")
        nil)
       (T
        (setq lados (mpt:lados))
        (if (> mpt:*saltados* 0)
          (princ (strcat "\n  " (itoa mpt:*saltados*) " puntos casi encimados de otro: no se usan.")))
        (princ (strcat "\r  Red: " (itoa ntri) " triángulos con " (itoa n) " puntos; lado típico "
                       (rtos (car lados) 2 2) ", el más largo " (rtos (cadr lados) 2 2) "."))
        (if (> mpt:*lado2* 0.0)
          (princ (strcat "\n  Sin malla en triángulos con un lado mayor de " (rtos lado-max 2 2)
                         " (MEMO_CONFIG > MALLA_LADO_MAX)."))
          (princ "\n  La malla cubre el contorno de los puntos; para quitar triángulos largos sobre zonas sin datos: MEMO_CONFIG > MALLA_LADO_MAX."))
        (list n zmin zmax ntri (car lados) (cadr lados) (list x0 y0 x1 y1)))))))

;;; --- relleno hasta el borde con talud ------------------------------------
;;; Donde la red no da Z (fuera del contorno de los puntos, o en un triángulo
;;; quitado por MALLA_LADO_MAX), la malla toma la Z del borde de la red más
;;; cercano y sube con el talud según se aleja de él. Los bordes de la red
;;; (aristas de un triángulo con malla sin vecino con malla) se guardan en
;;; una cuadrícula de celdas para hallar rápido el más cercano.
(setq mpr:*m* 0 mpr:*ax* nil mpr:*ay* nil mpr:*dx* nil mpr:*dy* nil mpr:*l2* nil
      mpr:*za* nil mpr:*dz* nil mpr:*ini* nil mpr:*lst* nil
      mpr:*c* 1.0 mpr:*gx* 0.0 mpr:*gy* 0.0 mpr:*nx* 1 mpr:*ny* 1
      mpr:*talud* 0.5 mpr:*n* 0 mpr:*dmax* 0.0)

;; ¿El triángulo tt (índice de su primera arista) tiene malla?
(defun mpr:con-malla-p (tt)
  (not (mpt:largo-p (mpt:gt tt) (mpt:gt (+ tt 1)) (mpt:gt (+ tt 2)))))

;; Entero de abajo (floor; AutoLISP no lo trae)
(defun mpr:piso (v / f)
  (setq v (max -1e8 (min 1e8 v)) f (fix v))
  (if (and (< v 0.0) (/= v f)) (1- f) f))

;; Arma los bordes de la red y su cuadrícula; la pendiente es la de
;; "Porcentaje en talud" del cuadro de MLL (MEMO_CONFIG > MALLA_RELLENO_TALUD,
;; 50%). Devuelve cuántos bordes hay.
(defun mpr:preparar (/ tt k e o a b la lb m x0 y0 x1 y1 l2s c nx ny ncel cnt pares
                       i n ult cel ax ay dx dy px py ini lst)
  (setq mpr:*talud* (/ (cond ((mpt:pct (mpt:cfg "MALLA_RELLENO_TALUD"))) (50.0)) 100.0)
        mpr:*n* 0 mpr:*dmax* 0.0
        tt 0 la nil lb nil m 0 l2s nil x0 1e99 y0 1e99 x1 -1e99 y1 -1e99)
  (while (< tt mpt:*nt*)
    (if (mpr:con-malla-p tt)
      (progn
        (setq k 0)
        (while (< k 3)
          (setq e (+ tt k) o (mpt:gh mpt:*h* e))
          (if (or (= o -1) (not (mpr:con-malla-p (- o (rem o 3)))))
            (setq a (mpt:gt e) b (mpt:gt (+ tt (rem (1+ k) 3)))
                  la (cons a la) lb (cons b lb) m (1+ m) l2s (cons (mpt:d2 a b) l2s)
                  x0 (min x0 (mpt:px a) (mpt:px b)) x1 (max x1 (mpt:px a) (mpt:px b))
                  y0 (min y0 (mpt:py a) (mpt:py b)) y1 (max y1 (mpt:py a) (mpt:py b))))
          (setq k (1+ k)))))
    (setq tt (+ tt 3)))
  (setq mpr:*m* m)
  (if (> m 0)
    (progn
      ;; celdas del largo típico de los bordes (a lo más unas 100 000);
      ;; vl-sort puede quitar los repetidos: la mitad de lo que deja
      (setq l2s (vl-sort l2s '<)
            c (max 1.0 (sqrt (nth (/ (length l2s) 2) l2s)) (/ (max (- x1 x0) (- y1 y0)) 400.0)))
      (while (> (* (setq nx (1+ (fix (/ (- x1 x0) c)))) (setq ny (1+ (fix (/ (- y1 y0) c))))) 100000)
        (setq c (* c 1.5)))
      (setq ncel (* nx ny) cnt (mpt:arreglo 3 ncel)
            mpr:*ax* (mpt:arreglo 5 m) mpr:*ay* (mpt:arreglo 5 m) mpr:*dx* (mpt:arreglo 5 m)
            mpr:*dy* (mpt:arreglo 5 m) mpr:*l2* (mpt:arreglo 5 m) mpr:*za* (mpt:arreglo 5 m)
            mpr:*dz* (mpt:arreglo 5 m) pares nil e 0)
      (vlax-safearray-fill cnt (mpt:lista ncel 0))
      ;; cada borde va en las celdas por las que pasa (puntos cada c/2)
      (foreach a la
        (setq b (car lb) lb (cdr lb)
              ax (mpt:px a) ay (mpt:py a) dx (- (mpt:px b) ax) dy (- (mpt:py b) ay))
        (mpt:sh mpr:*ax* e ax)
        (mpt:sh mpr:*ay* e ay)
        (mpt:sh mpr:*dx* e dx)
        (mpt:sh mpr:*dy* e dy)
        (mpt:sh mpr:*l2* e (+ (* dx dx) (* dy dy)))
        (mpt:sh mpr:*za* e (mpt:pz a))
        (mpt:sh mpr:*dz* e (- (mpt:pz b) (mpt:pz a)))
        (setq n (1+ (fix (/ (sqrt (+ (* dx dx) (* dy dy))) (* 0.5 c)))) i 0 ult -1)
        (while (<= i n)
          (setq px (+ ax (* dx (/ (float i) n))) py (+ ay (* dy (/ (float i) n)))
                cel (+ (max 0 (min (1- nx) (fix (/ (- px x0) c))))
                       (* nx (max 0 (min (1- ny) (fix (/ (- py y0) c)))))))
          (if (/= cel ult)
            (progn
              (setq pares (cons (cons cel e) pares) ult cel)
              (mpt:sh cnt cel (1+ (mpt:gh cnt cel)))))
          (setq i (1+ i)))
        (setq e (1+ e)))
      ;; por celda, dónde empiezan sus bordes en la lista
      (setq ini (mpt:arreglo 3 (1+ ncel)) i 0 n 0)
      (while (< i ncel)
        (mpt:sh ini i n)
        (setq n (+ n (mpt:gh cnt i)))
        (mpt:sh cnt i (mpt:gh ini i))
        (setq i (1+ i)))
      (mpt:sh ini ncel n)
      (setq lst (mpt:arreglo 3 (max 1 n)))
      (foreach p pares
        (mpt:sh lst (mpt:gh cnt (car p)) (cdr p))
        (mpt:sh cnt (car p) (1+ (mpt:gh cnt (car p)))))
      (setq mpr:*ini* ini mpr:*lst* lst mpr:*c* c mpr:*gx* x0 mpr:*gy* y0 mpr:*nx* nx mpr:*ny* ny)
      (princ (strcat "\n  Rellenar hasta el borde: donde no llega la interpolación, la Z del borde de los puntos más un talud de "
                     (mpt:pct-txt (* 100.0 mpr:*talud*)) "%."))))
  m)

;; Z del relleno en pt (x y): la del borde de la red más cercano más el
;; talud por la distancia a él; nil si la red no tiene bordes. Revisa las
;; celdas en anillos alrededor de la del punto hasta que ningún borde de
;; más afuera pueda quedar más cerca.
(defun mpr:z (pt / qx qy c nx ny ci cj r rmax fin celdas j j1 i i1 k k1 e ax ay dx dy tp ex ey d mejor zb)
  (if (> mpr:*m* 0)
    (progn
      (setq qx (/ (- (car pt) mpt:*x0*) mpt:*u*) qy (/ (- (cadr pt) mpt:*y0*) mpt:*u*)
            c mpr:*c* nx mpr:*nx* ny mpr:*ny*
            ci (mpr:piso (/ (- qx mpr:*gx*) c)) cj (mpr:piso (/ (- qy mpr:*gy*) c))
            r (max 0 (- ci (1- nx)) (- ci) (- cj (1- ny)) (- cj))
            rmax (max ci (- (1- nx) ci) cj (- (1- ny) cj))
            mejor 1e300 zb nil fin nil)
      (while (not fin)
        ;; celdas del anillo r que caen en la cuadrícula
        (setq celdas nil j (max 0 (- cj r)) j1 (min (1- ny) (+ cj r)))
        (while (<= j j1)
          (if (= (abs (- j cj)) r)
            (progn
              (setq i (max 0 (- ci r)) i1 (min (1- nx) (+ ci r)))
              (while (<= i i1) (setq celdas (cons (+ i (* j nx)) celdas) i (1+ i))))
            (progn
              (if (and (>= (- ci r) 0) (< (- ci r) nx)) (setq celdas (cons (+ (- ci r) (* j nx)) celdas)))
              (if (and (>= (+ ci r) 0) (< (+ ci r) nx)) (setq celdas (cons (+ ci r (* j nx)) celdas)))))
          (setq j (1+ j)))
        (foreach cel celdas
          (setq k (vlax-safearray-get-element mpr:*ini* cel) k1 (vlax-safearray-get-element mpr:*ini* (1+ cel)))
          (while (< k k1)
            (setq e (vlax-safearray-get-element mpr:*lst* k)
                  ax (vlax-safearray-get-element mpr:*ax* e) ay (vlax-safearray-get-element mpr:*ay* e)
                  dx (vlax-safearray-get-element mpr:*dx* e) dy (vlax-safearray-get-element mpr:*dy* e)
                  tp (max 0.0 (min 1.0 (/ (+ (* (- qx ax) dx) (* (- qy ay) dy)) (vlax-safearray-get-element mpr:*l2* e))))
                  ex (- qx (+ ax (* tp dx))) ey (- qy (+ ay (* tp dy)))
                  d (+ (* ex ex) (* ey ey)))
            (if (< d mejor)
              (setq mejor d zb (+ (vlax-safearray-get-element mpr:*za* e) (* tp (vlax-safearray-get-element mpr:*dz* e)))))
            (setq k (1+ k))))
        ;; un borde no visto tiene sus puntos (cada c/2) en anillos de más
        ;; afuera: queda a más de (r - 1/4) celdas
        (if (or (>= r rmax) (and zb (<= (sqrt mejor) (* c (- r 0.25)))))
          (setq fin T)
          (setq r (1+ r))))
      (if zb
        (progn
          (setq mejor (* (sqrt mejor) mpt:*u*) mpr:*n* (1+ mpr:*n*) mpr:*dmax* (max mpr:*dmax* mejor))
          (+ zb (* mpr:*talud* mejor)))))))

;; Libera la memoria de la red
(defun mpt:liberar ()
  (setq mpt:*x* nil mpt:*y* nil mpt:*z* nil mpt:*t* nil mpt:*h* nil mpt:*nt* 0
        mpr:*m* 0 mpr:*ax* nil mpr:*ay* nil mpr:*dx* nil mpr:*dy* nil mpr:*l2* nil
        mpr:*za* nil mpr:*dz* nil mpr:*ini* nil mpr:*lst* nil))

;; ¿Capa encendida y sin congelar? (con memoria por capa)
(defun mpt:capa-visible-p (lay / r v)
  (if (setq r (assoc (strcase lay) mpt:*capas*))
    (cdr r)
    (progn
      (setq r (tblsearch "LAYER" lay)
            v (and r (>= (cdr (assoc 62 r)) 0) (= 0 (logand 1 (cdr (assoc 70 r))))))
      (setq mpt:*capas* (cons (cons (strcase lay) v) mpt:*capas*))
      v)))

;; Pide los puntos (POINT con Z) y arma la red; devuelve lo de mpt:preparar.
;; arroyo: nil, o (dx dy) de la malla para seguir uno o más arroyos
;; (MEMO_MallaArroyo.lsp): sus puntos proyectados se suman a los levantados.
(defun mpt:desde-dibujo (capa-malla arroyo / ss todos i d datos ocultos cero extra)
  (princ "\nSeleccione los puntos con elevación (objetos PUNTO), o Enter para usar todos los visibles:")
  (setq ss (ssget '((0 . "POINT"))) mpt:*capas* nil i 0 ocultos 0)
  (if (null ss) (setq ss (ssget "X" '((0 . "POINT") (410 . "Model"))) todos T))
  (if ss
    (while (< i (sslength ss))
      (setq d (entget (ssname ss i)))
      (if (and todos (not (mpt:capa-visible-p (cdr (assoc 8 d)))))
        (setq ocultos (1+ ocultos))
        (setq datos (cons (cons (cdr (assoc 8 d)) (cdr (assoc 10 d))) datos)))
      (setq i (1+ i))))
  (if (> ocultos 0) (princ (strcat "\n  " (itoa ocultos) " puntos en capas apagadas o congeladas: no se usan.")))
  (setq cero (= (strcase (mpt:cfg "MALLA_CURVA_CERO")) "SI") mpt:*proyectados* 0)
  (cond
    ((null datos)
     (princ "\nERROR: no hay puntos (POINT) para interpolar. Impórtelos con ICE o IXYZ.")
     nil)
    ((and arroyo (null (setq extra (mpa:arroyos datos capa-malla cero (car arroyo) (cadr arroyo)))))
     nil)
    (T
     (setq mpt:*proyectados* (length (cdr extra)))
     (mpt:preparar (append datos (cdr extra)) capa-malla cero (mpt:cfg-num "MALLA_LADO_MAX")))))

;;; MemoPRO 3.2.20 - archivo generado por construir_bundle.py
;;; Origen: LISP_Topografia/Malla_PUNTOS  ( MALLA ).lsp
;;; Parches aplicados: quitar-mp, malla-entrecurvas, malla-puntos-tin, tabla-color, malla-exportar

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

;;; =====================================================================
;;;  MEMO_MallaArroyo.lsp - Malla desde puntos SIGUIENDO UN ARROYO
;;;  (se agrega al inicio de MP_MallaPuntos.lsp al construir el bundle;
;;;   usa los arreglos y la configuración de MEMO_MallaTIN.lsp)
;;;
;;;  Para un arroyo con un tramo que no se pudo levantar se dibuja un
;;;  polígono cerrado a lo largo del cauce. Sus dos lados largos son las
;;;  orillas y los dos cortos los extremos: los extremos se buscan solos
;;;  (donde el contorno da la vuelta) y se marcan en pantalla para
;;;  confirmarlos, o se indican con dos clics.
;;;
;;;  Las dos orillas se unen con cortes de orilla a orilla; el eje del
;;;  arroyo pasa por el centro de los cortes y sobre él se mide el
;;;  cadenamiento. Los puntos levantados dentro del cauce (a todo lo ancho,
;;;  en los dos extremos del tramo que falta) se usan como están. En un
;;;  tramo largo sin puntos dentro del polígono se proyectan cortes que
;;;  siguen el camino del arroyo: la Z de cada orilla va en línea recta, a
;;;  lo largo del cauce, de la del último punto levantado junto a esa orilla
;;;  antes del tramo a la del primero después (aunque estén lejos), y de una
;;;  orilla a la otra el fondo baja hacia el centro:
;;;
;;;     orilla                                        orilla
;;;        '-._          fondo 10%            _.-'
;;;             '-._                      _.-'
;;;                  '-.__  centro  __.-'
;;;
;;;  Más allá del primer o del último punto levantado, el cauce sigue con la
;;;  Z de ellos; donde sólo una orilla tiene puntos, la otra pasa poco a poco
;;;  a su Z.
;;;
;;;  MEMO_CONFIG:
;;;   MALLA_ARROYO_TRAMO  largo de un tramo sin puntos dentro del polígono
;;;                       para proyectarlo; 0 = automático (30 m o 3 anchos
;;;                       del cauce)
;;;   MALLA_ARROYO_DIST   hasta qué distancia por fuera del polígono un punto
;;;                       cuenta como de la orilla; 0 = automática (un cuarto
;;;                       del ancho, al menos 1 m)
;;;   MALLA_ARROYO_FONDO  pendiente (%) de cada orilla hacia el centro del
;;;                       cauce (10; 0 = recto de orilla a orilla). Es "De
;;;                       orilla a orilla baja hacia el centro" del cuadro
;;;                       de MLL: lo que se escribe ahí queda en MEMO_CONFIG.
;;; =====================================================================

;;; Polígono del arroyo mientras se buscan sus orillas: vértices X Y y largo
;;; acumulado (el índice n repite el vértice 0), vértices y perímetro
(setq mpa:*n* 0 mpa:*px* nil mpa:*py* nil mpa:*pc* nil mpa:*per* 0.0)

;;; --- geometría ----------------------------------------------------------
(defun mpa:unit (dx dy / l)
  (setq l (sqrt (+ (* dx dx) (* dy dy))))
  (if (> l 1e-12) (list (/ dx l) (/ dy l)) (list 0.0 0.0)))
(defun mpa:dot (a b) (+ (* (car a) (car b)) (* (cadr a) (cadr b))))

;; Vértices (x y) de una LWPOLYLINE o POLYLINE (2D o 3D; de ésta, sin los
;; vértices de control de una curva), sin repetidos seguidos ni el de cierre
(defun mpa:vertices (ent / d r e)
  (setq d (entget ent))
  (if (= (cdr (assoc 0 d)) "POLYLINE")
    (progn
      (setq e (entnext ent))
      (while (and e (= (cdr (assoc 0 (setq d (entget e)))) "VERTEX"))
        (if (= (logand 16 (cond ((cdr (assoc 70 d))) (0))) 0)
          (setq r (mpa:otro-vertice (cdr (assoc 10 d)) r)))
        (setq e (entnext e))))
    (foreach it d
      (if (= (car it) 10) (setq r (mpa:otro-vertice (cdr it) r)))))
  (if (and r (cdr r) (< (distance (car r) (last r)) 1e-6)) (setq r (cdr r)))
  (reverse r))

(defun mpa:otro-vertice (xy r / p)
  (setq p (list (float (car xy)) (float (cadr xy))))
  (if (or (null r) (> (distance p (car r)) 1e-6)) (cons p r) r))

;; Área del polígono (sin signo)
(defun mpa:area (pts / a p)
  (setq a 0.0 p (last pts))
  (foreach q pts
    (setq a (+ a (- (* (car p) (cadr q)) (* (car q) (cadr p)))) p q))
  (abs (/ a 2.0)))

;; Carga el polígono en los arreglos (cerrado: el índice n es el vértice 0)
(defun mpa:cargar (pts / i c p)
  (setq mpa:*n* (length pts) i 0 c 0.0 p (car pts)
        mpa:*px* (mpt:arreglo 5 (1+ mpa:*n*)) mpa:*py* (mpt:arreglo 5 (1+ mpa:*n*))
        mpa:*pc* (mpt:arreglo 5 (1+ mpa:*n*)))
  (foreach q (append pts (list (car pts)))
    (setq c (+ c (distance p q)) p q)
    (mpt:sh mpa:*px* i (car q))
    (mpt:sh mpa:*py* i (cadr q))
    (mpt:sh mpa:*pc* i c)
    (setq i (1+ i)))
  (setq mpa:*per* c))

(defun mpa:vert (i) (list (mpt:gh mpa:*px* i) (mpt:gh mpa:*py* i)))
(defun mpa:largo-arista (i) (- (mpt:gh mpa:*pc* (1+ i)) (mpt:gh mpa:*pc* i)))
(defun mpa:dir (i)
  (mpa:unit (- (mpt:gh mpa:*px* (1+ i)) (mpt:gh mpa:*px* i))
            (- (mpt:gh mpa:*py* (1+ i)) (mpt:gh mpa:*py* i))))

;; Punto del contorno a la distancia tt desde el vértice 0 (da la vuelta)
(defun mpa:pos (tt / lo hi m c0 c1 f)
  (setq tt (- tt (* mpa:*per* (fix (/ tt mpa:*per*)))))
  (if (< tt 0.0) (setq tt (+ tt mpa:*per*)))
  (setq lo 0 hi mpa:*n*)
  (while (> (- hi lo) 1)
    (setq m (/ (+ lo hi) 2))
    (if (<= (mpt:gh mpa:*pc* m) tt) (setq lo m) (setq hi m)))
  (setq c0 (mpt:gh mpa:*pc* lo) c1 (mpt:gh mpa:*pc* hi)
        f (if (> c1 c0) (/ (- tt c0) (- c1 c0)) 0.0))
  (list (+ (mpt:gh mpa:*px* lo) (* f (- (mpt:gh mpa:*px* hi) (mpt:gh mpa:*px* lo))))
        (+ (mpt:gh mpa:*py* lo) (* f (- (mpt:gh mpa:*py* hi) (mpt:gh mpa:*py* lo))))))

;;; --- extremos y orillas -------------------------------------------------
;; Las dos aristas que son los extremos del polígono: ahí el contorno da la
;; vuelta (lo que está a la distancia w hacia adelante y hacia atrás queda
;; del mismo lado) y lo parten en dos mitades de largo parecido.
;; Devuelve (i j) o nil si no se distinguen.
(defun mpa:extremos (w / n i c l m f b g ag agl mid cand k mejor sc dl)
  (setq n mpa:*n* i 0 w (min w (/ mpa:*per* 5.0)) agl nil
        ag (mpt:arreglo 5 n) mid (mpt:arreglo 5 n))
  (while (< i n)
    (setq l (mpa:largo-arista i)
          c (+ (mpt:gh mpa:*pc* i) (/ l 2.0))
          m (mpa:pos c) f (mpa:pos (+ c w)) b (mpa:pos (- c w))
          f (mpa:unit (- (car f) (car m)) (- (cadr f) (cadr m)))
          b (mpa:unit (- (car b) (car m)) (- (cadr b) (cadr m)))
          g (mpa:dot f b) agl (cons g agl))
    (mpt:sh ag i g)
    (mpt:sh mid i c)
    (setq i (1+ i)))
  ;; las 30 aristas más "de vuelta"; de ellas, el mejor par
  (setq cand nil k 0)
  (foreach o (vl-sort-i (reverse agl) '>)
    (if (< k 30) (setq cand (cons o cand) k (1+ k))))
  (setq mejor nil sc -1e99)
  (foreach i cand
    (foreach j cand
      (if (< i j)
        (progn
          (setq dl (- (mpt:gh mid j) (mpt:gh mid i))
                dl (- (+ (mpt:gh ag i) (mpt:gh ag j))
                      (/ (abs (- dl (/ mpa:*per* 2.0))) (/ mpa:*per* 2.0))))
          (if (> dl sc) (setq sc dl mejor (list i j)))))))
  (if (and mejor (> (mpt:gh ag (car mejor)) 0.3) (> (mpt:gh ag (cadr mejor)) 0.3))
    mejor))

;; Un extremo dibujado con varias aristas: junta con la arista e las
;; vecinas cortas (menores de w) que van casi en su misma dirección.
;; Devuelve (primera . última).
(defun mpa:region (e w / u a b d)
  (setq u (mpa:dir e) a e b e)
  (while (and (/= (setq d (rem (+ a mpa:*n* -1) mpa:*n*)) b)
              (< (mpa:largo-arista d) w) (> (mpa:dot (mpa:dir d) u) 0.7))
    (setq a d))
  (while (and (/= (setq d (rem (1+ b) mpa:*n*)) a)
              (< (mpa:largo-arista d) w) (> (mpa:dot (mpa:dir d) u) 0.7))
    (setq b d))
  (cons a b))

;; ¿La arista i está en la región (a . b)? (puede dar la vuelta por el 0)
(defun mpa:en-region (i r)
  (if (<= (car r) (cdr r))
    (and (>= i (car r)) (<= i (cdr r)))
    (or (>= i (car r)) (<= i (cdr r)))))

;; Vértices de desde a hasta, hacia adelante
(defun mpa:tramo (desde hasta / i r)
  (setq i desde r (list (mpa:vert desde)))
  (while (/= i hasta)
    (setq i (rem (1+ i) mpa:*n*) r (cons (mpa:vert i) r)))
  (reverse r))

;; Orillas entre los extremos r1 y r2 (regiones de aristas). Las dos van
;; del extremo 1 al extremo 2. Devuelve (orilla1 orilla2) o nil.
(defun mpa:orillas (r1 r2 / o1 o2)
  (if (not (or (mpa:en-region (car r2) r1) (mpa:en-region (cdr r2) r1)
               (mpa:en-region (car r1) r2)))
    (progn
      (setq o1 (mpa:tramo (rem (1+ (cdr r1)) mpa:*n*) (car r2))
            o2 (reverse (mpa:tramo (rem (1+ (cdr r2)) mpa:*n*) (car r1))))
      (if (and (cdr o1) (cdr o2)) (list o1 o2)))))

;; Arista del polígono más cercana al punto p
(defun mpa:arista-cercana (p / i r mejor d a b tt dx dy l2)
  (setq i 0 r 0 mejor 1e99)
  (while (< i mpa:*n*)
    (setq a (mpa:vert i) b (mpa:vert (1+ i))
          dx (- (car b) (car a)) dy (- (cadr b) (cadr a)) l2 (+ (* dx dx) (* dy dy))
          tt (if (> l2 0.0)
               (min 1.0 (max 0.0 (/ (+ (* (- (car p) (car a)) dx) (* (- (cadr p) (cadr a)) dy)) l2)))
               0.0)
          d (distance (list (car p) (cadr p)) (list (+ (car a) (* tt dx)) (+ (cadr a) (* tt dy)))))
    (if (< d mejor) (setq mejor d r i))
    (setq i (1+ i)))
  r)

;;; --- polilíneas en arreglos ---------------------------------------------
;; (n xs ys cs nb bx0 by0 bx1 by1): n vértices, cs = largo acumulado y, en
;; bloques de 16 tramos, el rectángulo de cada bloque (para no revisar los
;; tramos lejanos)
(defun mpa:linea (pts / n xs ys cs i c p nb bx0 by0 bx1 by1 b k kf x y x0 y0 x1 y1)
  (setq n (length pts) xs (mpt:arreglo 5 n) ys (mpt:arreglo 5 n) cs (mpt:arreglo 5 n)
        i 0 c 0.0 p (car pts))
  (foreach q pts
    (setq c (+ c (distance p q)) p q)
    (mpt:sh xs i (car q))
    (mpt:sh ys i (cadr q))
    (mpt:sh cs i c)
    (setq i (1+ i)))
  (setq nb (max 1 (/ (+ n 14) 16))
        bx0 (mpt:arreglo 5 nb) by0 (mpt:arreglo 5 nb) bx1 (mpt:arreglo 5 nb) by1 (mpt:arreglo 5 nb)
        b 0)
  (while (< b nb)
    (setq k (* 16 b) kf (min (+ k 16) (1- n)) x0 1e99 y0 1e99 x1 -1e99 y1 -1e99)
    (while (<= k kf)
      (setq x (mpt:gh xs k) y (mpt:gh ys k)
            x0 (min x0 x) y0 (min y0 y) x1 (max x1 x) y1 (max y1 y) k (1+ k)))
    (mpt:sh bx0 b x0)
    (mpt:sh by0 b y0)
    (mpt:sh bx1 b x1)
    (mpt:sh by1 b y1)
    (setq b (1+ b)))
  (list n xs ys cs nb bx0 by0 bx1 by1))

(defun mpa:largo-linea (lin) (mpt:gh (nth 3 lin) (1- (car lin))))

;; Punto de la polilínea a la distancia tt desde su inicio
(defun mpa:punto-en (lin tt / n xs ys cs lo hi m c0 c1 f)
  (setq n (car lin) xs (nth 1 lin) ys (nth 2 lin) cs (nth 3 lin)
        tt (max 0.0 (min tt (mpt:gh cs (1- n)))) lo 0 hi (1- n))
  (while (> (- hi lo) 1)
    (setq m (/ (+ lo hi) 2))
    (if (<= (mpt:gh cs m) tt) (setq lo m) (setq hi m)))
  (setq c0 (mpt:gh cs lo) c1 (mpt:gh cs hi) f (if (> c1 c0) (/ (- tt c0) (- c1 c0)) 0.0))
  (list (+ (mpt:gh xs lo) (* f (- (mpt:gh xs hi) (mpt:gh xs lo))))
        (+ (mpt:gh ys lo) (* f (- (mpt:gh ys hi) (mpt:gh ys lo))))))

;; Punto de la polilínea más cercano a (x y), si está a menos de lim:
;; (distancia largo-hasta-ahí fuera); fuera = T si (x y) queda más allá de
;; uno de sus extremos. nil si está más lejos que lim.
(defun mpa:cercano (x y lin lim / n xs ys cs nb bx0 by0 bx1 by1 mejor res b k kf ex ey
                    ax ay dx dy l2 raw tt qx qy d)
  (setq n (car lin) xs (nth 1 lin) ys (nth 2 lin) cs (nth 3 lin) nb (nth 4 lin)
        bx0 (nth 5 lin) by0 (nth 6 lin) bx1 (nth 7 lin) by1 (nth 8 lin)
        mejor (* lim lim) res nil b 0)
  (while (< b nb)
    (setq ex (max 0.0 (- (mpt:gh bx0 b) x) (- x (mpt:gh bx1 b)))
          ey (max 0.0 (- (mpt:gh by0 b) y) (- y (mpt:gh by1 b))))
    (if (<= (+ (* ex ex) (* ey ey)) mejor)
      (progn
        (setq k (* 16 b) kf (min (+ k 16) (1- n)))
        (while (< k kf)
          (setq ax (mpt:gh xs k) ay (mpt:gh ys k)
                dx (- (mpt:gh xs (1+ k)) ax) dy (- (mpt:gh ys (1+ k)) ay)
                l2 (+ (* dx dx) (* dy dy))
                raw (if (> l2 0.0) (/ (+ (* (- x ax) dx) (* (- y ay) dy)) l2) 0.0)
                tt (min 1.0 (max 0.0 raw))
                qx (- x (+ ax (* tt dx))) qy (- y (+ ay (* tt dy)))
                d (+ (* qx qx) (* qy qy)))
          (if (<= d mejor) (setq mejor d res (list k tt raw)))
          (setq k (1+ k)))))
    (setq b (1+ b)))
  (if res
    (list (sqrt mejor)
          (+ (mpt:gh cs (car res)) (* (cadr res) (- (mpt:gh cs (1+ (car res))) (mpt:gh cs (car res)))))
          (or (and (= (car res) 0) (< (caddr res) 0.0))
              (and (= (car res) (- n 2)) (> (caddr res) 1.0))))))

;; ¿(x y) dentro del polígono pol (polilínea cerrada en arreglos)? Cruces
;; de un rayo hacia la derecha; salta los bloques que no puede cruzar.
(defun mpa:dentro-p (x y pol / n xs ys nb by0 bx1 by1 c b k kf xi yi xj yj)
  (setq n (car pol) xs (nth 1 pol) ys (nth 2 pol) nb (nth 4 pol)
        by0 (nth 6 pol) bx1 (nth 7 pol) by1 (nth 8 pol) c nil b 0)
  (while (< b nb)
    (if (and (>= y (mpt:gh by0 b)) (<= y (mpt:gh by1 b)) (<= x (mpt:gh bx1 b)))
      (progn
        (setq k (* 16 b) kf (min (+ k 16) (1- n)))
        (while (< k kf)
          (setq xi (mpt:gh xs k) yi (mpt:gh ys k) xj (mpt:gh xs (1+ k)) yj (mpt:gh ys (1+ k)))
          (if (and (if (> yi y) (<= yj y) (> yj y))
                   (< x (+ xi (/ (* (- xj xi) (- y yi)) (- yj yi)))))
            (setq c (not c)))
          (setq k (1+ k)))))
    (setq b (1+ b)))
  c)

;;; --- cortes de orilla a orilla -----------------------------------------
;; m + 1 puntos repartidos a lo largo de la polilínea: (m+1 xs ys paso)
(defun mpa:muestras (lin m / xs ys i p paso)
  (setq paso (/ (mpa:largo-linea lin) m) xs (mpt:arreglo 5 (1+ m)) ys (mpt:arreglo 5 (1+ m)) i 0)
  (while (<= i m)
    (setq p (mpa:punto-en lin (* i paso)))
    (mpt:sh xs i (car p))
    (mpt:sh ys i (cadr p))
    (setq i (1+ i)))
  (list (1+ m) xs ys paso))

(defun mpa:d2 (ax ay i bx by j / dx dy)
  (setq dx (- (mpt:gh ax i) (mpt:gh bx j)) dy (- (mpt:gh ay i) (mpt:gh by j)))
  (+ (* dx dx) (* dy dy)))

;; Une las muestras de las dos orillas con cortes de orilla a orilla,
;; avanzando cada vez por la orilla que deja el corte más corto (en las
;; curvas, la orilla de adentro avanza menos que la de afuera). El eje pasa
;; por el centro de los cortes. Devuelve (sa sb largo-del-eje): el
;; cadenamiento sobre el eje de cada muestra de cada orilla.
(defun mpa:costuras (ma mb / na nb ax ay bx by sa sb ca cb i j s px py cx cy)
  (setq na (car ma) nb (car mb) ax (cadr ma) ay (caddr ma) bx (cadr mb) by (caddr mb)
        sa (mpt:arreglo 5 na) sb (mpt:arreglo 5 nb) ca (mpt:arreglo 5 na) cb (mpt:arreglo 5 nb)
        i 0 j 0 s 0.0
        px (/ (+ (mpt:gh ax 0) (mpt:gh bx 0)) 2.0) py (/ (+ (mpt:gh ay 0) (mpt:gh by 0)) 2.0))
  (vlax-safearray-fill sa (mpt:lista na 0.0))
  (vlax-safearray-fill ca (mpt:lista na 0.0))
  (vlax-safearray-fill sb (mpt:lista nb 0.0))
  (vlax-safearray-fill cb (mpt:lista nb 0.0))
  (mpt:sh ca 0 1.0)
  (mpt:sh cb 0 1.0)
  (while (or (< i (1- na)) (< j (1- nb)))
    (cond ((= i (1- na)) (setq j (1+ j)))
          ((= j (1- nb)) (setq i (1+ i)))
          ((< (mpa:d2 ax ay (1+ i) bx by j) (mpa:d2 ax ay i bx by (1+ j))) (setq i (1+ i)))
          (T (setq j (1+ j))))
    (setq cx (/ (+ (mpt:gh ax i) (mpt:gh bx j)) 2.0) cy (/ (+ (mpt:gh ay i) (mpt:gh by j)) 2.0)
          s (+ s (sqrt (+ (* (- cx px) (- cx px)) (* (- cy py) (- cy py))))) px cx py cy)
    (mpt:sh sa i (+ (mpt:gh sa i) s))
    (mpt:sh ca i (+ (mpt:gh ca i) 1.0))
    (mpt:sh sb j (+ (mpt:gh sb j) s))
    (mpt:sh cb j (+ (mpt:gh cb j) 1.0)))
  (setq i 0)
  (while (< i na) (mpt:sh sa i (/ (mpt:gh sa i) (mpt:gh ca i))) (setq i (1+ i)))
  (setq j 0)
  (while (< j nb) (mpt:sh sb j (/ (mpt:gh sb j) (mpt:gh cb j))) (setq j (1+ j)))
  (list sa sb s))

;; Una orilla: (polilínea muestras paso cadenamientos). Cadenamiento del
;; punto de la orilla a la distancia tt de su inicio, y al revés.
(defun mpa:s-de-t (tt orilla / n ss f i)
  (setq n (nth 1 orilla) ss (nth 3 orilla)
        f (max 0.0 (min (float (1- n)) (/ tt (nth 2 orilla)))) i (min (fix f) (- n 2)))
  (+ (mpt:gh ss i) (* (- f i) (- (mpt:gh ss (1+ i)) (mpt:gh ss i)))))

(defun mpa:t-de-s (s orilla / n ss lo hi m)
  (setq n (nth 1 orilla) ss (nth 3 orilla))
  (cond ((<= s (mpt:gh ss 0)) 0.0)
        ((>= s (mpt:gh ss (1- n))) (* (nth 2 orilla) (1- n)))
        (T
         (setq lo 0 hi (1- n))
         (while (> (- hi lo) 1)
           (setq m (/ (+ lo hi) 2))
           (if (<= (mpt:gh ss m) s) (setq lo m) (setq hi m)))
         (* (nth 2 orilla) (+ lo (/ (- s (mpt:gh ss lo)) (- (mpt:gh ss hi) (mpt:gh ss lo))))))))

;; Las dos orillas unidas con cortes cada ancho/4 (a lo más 4000):
;; (lin1 lin2 orilla1 orilla2 largo-del-eje largo-medio-de-los-cortes)
(defun mpa:cortes (orillas ancho / lin1 lin2 l1 l2 paso m1 m2 c or1 or2 ls i suma)
  (setq lin1 (mpa:linea (car orillas)) lin2 (mpa:linea (cadr orillas))
        l1 (mpa:largo-linea lin1) l2 (mpa:largo-linea lin2)
        paso (max (/ ancho 4.0) (/ (max l1 l2) 4000.0))
        m1 (mpa:muestras lin1 (max 1 (fix (+ 0.5 (/ l1 paso)))))
        m2 (mpa:muestras lin2 (max 1 (fix (+ 0.5 (/ l2 paso)))))
        c (mpa:costuras m1 m2)
        or1 (list lin1 (car m1) (cadddr m1) (car c))
        or2 (list lin2 (car m2) (cadddr m2) (cadr c))
        ls (caddr c) i 0 suma 0.0)
  (while (<= i 50)
    (setq suma (+ suma (distance (mpa:corte-a lin1 or1 (* ls (/ i 50.0))) (mpa:corte-a lin2 or2 (* ls (/ i 50.0)))))
          i (1+ i)))
  (list lin1 lin2 or1 or2 ls (/ suma 51.0)))

;; Punto de la orilla en el cadenamiento s del eje
(defun mpa:corte-a (lin orilla s) (mpa:punto-en lin (mpa:t-de-s s orilla)))

;; Marca en pantalla las orillas (amarillo y azul) y 25 cortes (verde)
(defun mpa:dibujar (orillas g / o1 o2 i s)
  (setq o1 (car orillas) o2 (cadr orillas) i 0)
  (mapcar '(lambda (a b) (grdraw a b 2)) o1 (cdr o1))
  (mapcar '(lambda (a b) (grdraw a b 4)) o2 (cdr o2))
  (while (<= i 24)
    (setq s (* (nth 4 g) (/ i 24.0)))
    (grdraw (mpa:corte-a (car g) (nth 2 g) s) (mpa:corte-a (cadr g) (nth 3 g) s) 3)
    (setq i (1+ i))))

;; Orillas y cortes del polígono cargado: los extremos los busca solo y
;; pide confirmar los cortes en pantalla; si no están bien, se marcan los
;; extremos con dos clics (y se vuelve a preguntar). Devuelve lo de
;; mpa:cortes, o nil (Enter en lugar de un clic).
(defun mpa:geometria (ancho / ext orillas g resp p1 p2 fin)
  (if (setq ext (mpa:extremos (* 2.5 ancho)))
    (setq orillas (mpa:orillas (mpa:region (car ext) ancho) (mpa:region (cadr ext) ancho))))
  (if orillas
    (setq g (mpa:cortes orillas ancho))
    (princ "\nNo se encontraron solos los extremos del polígono del arroyo."))
  (while (not fin)
    (if g
      (progn
        (mpa:dibujar orillas g)
        (if (> (nth 5 g) (* 3.0 ancho))
          (princ (strcat "\nOjo: los cortes miden " (rtos (nth 5 g) 2 1) " m en promedio y el arroyo unos "
                         (rtos ancho 2 1) " m de ancho; parece que los extremos no son los correctos.")))
        (setq resp (getstring "\nOrillas en amarillo y azul; los cortes (verde) deben cruzar el arroyo de una orilla a la otra. ¿Están bien? [Si/No] <Si>: "))
        (redraw)
        (if (and resp (wcmatch (strcase resp) "N*")) (setq g nil) (setq fin T))))
    (if (not fin)
      (progn
        (setq p1 (getpoint "\nHaga clic junto a un extremo del arroyo (donde empieza o donde termina, no en una orilla), o Enter para cancelar: ")
              p2 (if p1 (getpoint "\nHaga clic junto al otro extremo: ")))
        (cond
          ((not (and p1 p2)) (princ "\nSin los extremos no se puede seguir el arroyo.") (setq fin T))
          ((setq orillas (mpa:orillas (mpa:region (mpa:arista-cercana p1) 0.0)
                                      (mpa:region (mpa:arista-cercana p2) 0.0)))
           (setq g (mpa:cortes orillas ancho)))
          (T (princ "\nLos dos clics marcan el mismo extremo."))))))
  g)

;;; --- Z de las orillas ---------------------------------------------------
;; De los puntos (s d z) de un lado (s = cadenamiento, d = distancia a la
;; orilla), deja los más cercanos a la orilla: un punto más cercano tapa a
;; los que están detrás de él, a lo largo del arroyo, hasta w más la
;; diferencia de distancias a la orilla (así, de un corte levantado chueco
;; o en una curva cerrada sólo queda el punto de la orilla). Devuelve
;; (n ss ds zs) ordenado por s, o nil si no hay puntos.
(defun mpa:perfil (lst w / n ts td tz sa da za i k s d deja r)
  (if lst
    (progn
      (setq n (length lst) ts (mpt:arreglo 5 n) td (mpt:arreglo 5 n) tz (mpt:arreglo 5 n)
            sa (mpt:arreglo 5 n) da (mpt:arreglo 5 n) za (mpt:arreglo 5 n) i 0)
      (foreach p lst
        (mpt:sh ts i (car p))
        (mpt:sh td i (cadr p))
        (mpt:sh tz i (caddr p))
        (setq i (1+ i)))
      (setq i 0)
      (foreach o (vl-sort-i (mapcar 'car lst) '<)
        (mpt:sh sa i (mpt:gh ts o))
        (mpt:sh da i (mpt:gh td o))
        (mpt:sh za i (mpt:gh tz o))
        (setq i (1+ i)))
      (setq r nil i 0)
      (while (< i n)
        (setq s (mpt:gh sa i) d (mpt:gh da i) deja T k (1- i))
        (while (and deja (>= k 0) (< (- s (mpt:gh sa k)) (+ w d)))
          (if (and (<= (mpt:gh da k) d) (< (- s (mpt:gh sa k)) (+ w (- d (mpt:gh da k)))))
            (setq deja nil))
          (setq k (1- k)))
        (setq k (1+ i))
        (while (and deja (< k n) (< (- (mpt:gh sa k) s) (+ w d)))
          (if (and (< (mpt:gh da k) d) (< (- (mpt:gh sa k) s) (+ w (- d (mpt:gh da k)))))
            (setq deja nil))
          (setq k (1+ k)))
        (if deja (setq r (cons (list s d (mpt:gh za i)) r)))
        (setq i (1+ i)))
      (setq n (length r) sa (mpt:arreglo 5 n) da (mpt:arreglo 5 n) za (mpt:arreglo 5 n) i n)
      (foreach p r
        (setq i (1- i))
        (mpt:sh sa i (car p))
        (mpt:sh da i (cadr p))
        (mpt:sh za i (caddr p)))
      (list n sa da za))))

;; (d z fuera) de la orilla en el cadenamiento s: entre dos puntos, en
;; línea recta (fuera = 0); antes del primero o después del último, los de
;; ese punto y fuera = lo que s queda lejos de él
(defun mpa:en-perfil (pf s / n ss ds zs lo hi m f)
  (setq n (car pf) ss (nth 1 pf) ds (nth 2 pf) zs (nth 3 pf))
  (cond
    ((<= s (mpt:gh ss 0))
     (list (mpt:gh ds 0) (mpt:gh zs 0) (- (mpt:gh ss 0) s)))
    ((>= s (mpt:gh ss (1- n)))
     (list (mpt:gh ds (1- n)) (mpt:gh zs (1- n)) (- s (mpt:gh ss (1- n)))))
    (T
     (setq lo 0 hi (1- n))
     (while (> (- hi lo) 1)
       (setq m (/ (+ lo hi) 2))
       (if (<= (mpt:gh ss m) s) (setq lo m) (setq hi m)))
     (setq f (/ (- s (mpt:gh ss lo)) (- (mpt:gh ss hi) (mpt:gh ss lo))))
     (list (+ (mpt:gh ds lo) (* f (- (mpt:gh ds hi) (mpt:gh ds lo))))
           (+ (mpt:gh zs lo) (* f (- (mpt:gh zs hi) (mpt:gh zs lo))))
           0.0))))

;; Cuánto pasa la Z de una orilla a la de la otra (0 a 1): fuera y otra,
;; lo que cada una queda más allá de sus puntos. Nada mientras la otra tenga
;; puntos hasta w más allá que ella; todo a 3w
(defun mpa:mezcla (fuera otra w)
  (max 0.0 (min 1.0 (/ (- fuera otra w) (* 2.0 w)))))

;; Pendiente (en %, como fracción): la del cuadro de MLL o la de MEMO_CONFIG;
;; sin valor, la de omisión
(defun mpa:pendiente (clave omision)
  (/ (cond ((mpt:pct (mpt:cfg clave))) (omision)) 100.0))

;;; --- un arroyo -------------------------------------------------------------
;; Puntos proyectados en el cauce del polígono ent: lista de (capa x y z), o
;; el símbolo ERROR (ya avisó). datos: (capa x y z) de los puntos levantados.
(defun mpa:arroyo (ent datos capa-malla cero dx dy / pts ancho g lin1 lin2 or1 or2 ls ds jj kk paso
                   tol tramo fondo lim pol nb x0 y0 x1 y1 b lado1 lado2 cerca1 cerca2 est ndentro nfuera
                   x y z c1 c2 v w pf1 pf2 huecos antes s1 h r k s a e e1 e2 z1 z2 f1 f2 j
                   unlado lejos suma cortes tramos seguido)
  (setq pts (mpa:vertices ent))
  (cond
    ((and (= (cdr (assoc 0 (entget ent))) "POLYLINE") (/= (logand 80 (cond ((cdr (assoc 70 (entget ent)))) (0))) 0))
     (princ "\nERROR: el polígono del arroyo debe ser una polilínea, no una malla.")
     'ERROR)
    ((< (length pts) 4)
     (princ "\nERROR: el polígono del arroyo necesita al menos 4 vértices.")
     'ERROR)
    ((progn (mpa:cargar pts)
            (setq ancho (/ (* 2.0 (mpa:area pts)) mpa:*per*))
            (< ancho 1e-6))
     (princ "\nERROR: el polígono del arroyo no tiene área.")
     'ERROR)
    ((null (setq g (mpa:geometria ancho)))
     'ERROR)
    (T
     (setq lin1 (car g) lin2 (cadr g) or1 (nth 2 g) or2 (nth 3 g) ls (nth 4 g)
           ;; puntos proyectados: un corte cada paso, con jj + 1 puntos de
           ;; orilla a orilla (jj par: uno queda en el centro)
           ds (max 0.5 dx dy (/ ancho 4.0))
           jj (* 2 (max 1 (min 4 (fix (+ 0.5 (/ ancho (* 2.0 ds)))))))
           kk (max 2 (min (fix (+ 0.999 (/ ls ds))) (1- (/ 20000 (1+ jj)))))
           paso (/ ls kk)
           tol (if (> (mpt:cfg-num "MALLA_ARROYO_DIST") 0.0)
                 (mpt:cfg-num "MALLA_ARROYO_DIST")
                 (max 1.0 (/ ancho 4.0)))
           tramo (if (> (mpt:cfg-num "MALLA_ARROYO_TRAMO") 0.0)
                   (mpt:cfg-num "MALLA_ARROYO_TRAMO")
                   (max 30.0 (* 3.0 ancho)))
           fondo (mpa:pendiente "MALLA_ARROYO_FONDO" 10.0)
           lim (max 30.0 (* 3.0 ancho))
           pol (mpa:linea (append pts (list (car pts))))
           nb (nth 4 pol) x0 1e99 y0 1e99 x1 -1e99 y1 -1e99 b 0)
     (while (< b nb)
       (setq x0 (min x0 (mpt:gh (nth 5 pol) b)) y0 (min y0 (mpt:gh (nth 6 pol) b))
             x1 (max x1 (mpt:gh (nth 7 pol) b)) y1 (max y1 (mpt:gh (nth 8 pol) b)) b (1+ b)))
     (princ (strcat "\nArroyo: eje de " (rtos ls 2 2) " m entre orillas de " (rtos (mpa:largo-linea lin1) 2 2)
                    " y " (rtos (mpa:largo-linea lin2) 2 2) " m."))
     ;; puntos levantados dentro del polígono: su cadenamiento (dice qué
     ;; tramos faltan) y, los del cuarto del cauce junto a una orilla, (s d z)
     ;; para la Z de esa orilla; por fuera, sólo los que están a menos de tol
     ;; de una orilla
     (setq lado1 nil lado2 nil cerca1 nil cerca2 nil est nil ndentro 0 nfuera 0)
     (foreach d datos
       (setq x (cadr d) y (caddr d) z (cadddr d) c1 nil c2 nil)
       (if (and (not (and capa-malla (= (strcase (car d)) (strcase capa-malla))))
                (or cero (not (equal z 0.0 1e-9)))
                (>= x (- x0 tol)) (<= x (+ x1 tol)) (>= y (- y0 tol)) (<= y (+ y1 tol)))
         (cond
           ((mpa:dentro-p x y pol)
            (setq c1 (mpa:cercano x y lin1 lim) c2 (mpa:cercano x y lin2 lim))
            (if (and c1 c2)
              (progn
                (setq v (/ (car c1) (max 1e-9 (+ (car c1) (car c2))))
                      est (cons (+ (* (- 1.0 v) (mpa:s-de-t (cadr c1) or1)) (* v (mpa:s-de-t (cadr c2) or2))) est)
                      ndentro (1+ ndentro))
                (if (<= v 0.5)
                  (setq cerca1 (cons (list (mpa:s-de-t (cadr c1) or1) (car c1) z) cerca1))
                  (setq cerca2 (cons (list (mpa:s-de-t (cadr c2) or2) (car c2) z) cerca2)))
                (cond ((<= v 0.25) (setq lado1 (cons (car cerca1) lado1)))
                      ((>= v 0.75) (setq lado2 (cons (car cerca2) lado2)))))))
           ((or (setq c1 (mpa:cercano x y lin1 tol)) (setq c2 (mpa:cercano x y lin2 tol)))
            (if c1 (setq c2 (mpa:cercano x y lin2 (car c1))))   ; la otra, sólo si está más cerca
            (cond
              ((and c2 (or (null c1) (< (car c2) (car c1))))
               (if (not (caddr c2))
                 (setq lado2 (cons (list (mpa:s-de-t (cadr c2) or2) (car c2) z) lado2) nfuera (1+ nfuera))))
              ((not (caddr c1))
               (setq lado1 (cons (list (mpa:s-de-t (cadr c1) or1) (car c1) z) lado1) nfuera (1+ nfuera))))))))
     ;; sin puntos junto a ninguna orilla: los más cercanos a cada una
     (if (and (null lado1) (null lado2)) (setq lado1 cerca1 lado2 cerca2))
     (setq w (max ds (/ ancho 2.0)) pf1 (mpa:perfil lado1 w) pf2 (mpa:perfil lado2 w))
     (princ (strcat "\n  Puntos levantados en el cauce: " (itoa ndentro) " dentro del polígono"
                    (if (> nfuera 0)
                      (strcat " y " (itoa nfuera) " junto a las orillas por fuera (a menos de " (rtos tol 2 2) " m)")
                      "")
                    "."))
     (cond
       ((and (null pf1) (null pf2))
        (princ "\nERROR: no hay puntos levantados en el cauce. Se necesitan puntos a todo lo ancho del cauce (dentro del polígono) en los extremos del tramo sin levantar.")
        'ERROR)
       (T
        (if (or (null pf1) (null pf2))
          (progn
            (princ "\n  Sólo una orilla tiene puntos: la otra toma su Z.")
            (if pf1 (setq pf2 pf1) (setq pf1 pf2))))
        (princ (strcat "\n  Z de las orillas: de los " (itoa (car pf1)) " y " (itoa (car pf2))
                       " puntos levantados más cercanos a cada una."))
        ;; tramos sin levantar: antes del primer punto dentro del polígono,
        ;; después del último y entre dos que quedan a más de tramo uno del
        ;; otro, a un corte de los puntos: (desde . hasta) en cadenamiento
        (if (setq est (vl-sort est '<))
          (progn
            (setq huecos (list (cons -1e99 (- (car est) paso))) antes (car est))
            (foreach s1 (cdr est)
              (if (> (- s1 antes) tramo) (setq huecos (cons (cons (+ antes paso) (- s1 paso)) huecos)))
              (setq antes s1))
            (setq huecos (reverse (cons (cons (+ antes paso) 1e99) huecos))))
          (setq huecos (list (cons -1e99 1e99))))
        ;; corte k en un tramo sin levantar, de la orilla 1 (a, v = 0) a la
        ;; 2 (b, v = 1): la Z de cada orilla, de los puntos levantados junto
        ;; a ella antes y después del tramo, y el fondo de una orilla a la
        ;; otra, más bajo hacia el centro. Una orilla lejos de sus puntos pasa
        ;; a la Z de la otra.
        (setq r nil k 0 unlado 0 lejos 0 suma 0.0 cortes 0 tramos 0 h huecos seguido nil)
        (while (<= k kk)
          (setq s (* paso k))
          (while (and h (> s (cdar h))) (setq h (cdr h)))
          (if (and h (>= s (caar h)))
            (progn
              (if (not seguido) (setq tramos (1+ tramos)))
              (setq seguido T
                    a (mpa:corte-a lin1 or1 s)
                    b (mpa:corte-a lin2 or2 s)
                    e (distance a b))
              (if (> e 1e-6)
                (progn
                  (setq e1 (mpa:en-perfil pf1 s) e2 (mpa:en-perfil pf2 s)
                        z1 (cadr e1) z2 (cadr e2)                     ; Z de cada orilla
                        f1 (mpa:mezcla (caddr e1) (caddr e2) w)
                        f2 (mpa:mezcla (caddr e2) (caddr e1) w)
                        z1 (+ z1 (* f1 (- z2 z1)))                  ; (sólo una de las dos cambia)
                        z2 (+ z2 (* f2 (- z1 z2)))
                        j 0 suma (+ suma e) cortes (1+ cortes))
                  (cond ((and (> (caddr e1) w) (> (caddr e2) w)) (setq lejos (1+ lejos)))
                        ((or (> (caddr e1) w) (> (caddr e2) w)) (setq unlado (1+ unlado))))
                  (while (<= j jj)
                    (setq v (/ (float j) jj)
                          r (cons (list "MEMO_ARROYO"
                                        (+ (car a) (* v (- (car b) (car a))))
                                        (+ (cadr a) (* v (- (cadr b) (cadr a))))
                                        (- (+ z1 (* v (- z2 z1))) (* fondo e (min v (- 1.0 v)))))
                                  r)
                          j (1+ j))))))
            (setq seguido nil))
          (setq k (1+ k)))
        (if (> cortes 0)
          (progn
            (princ (strcat "\n  Tramos sin levantar: " (itoa tramos) ", de unos " (rtos (* paso cortes) 2 0)
                           " m en total (entre puntos, los de más de " (rtos tramo 2 0)
                           " m; MEMO_CONFIG > MALLA_ARROYO_TRAMO). Ahí se proyecta siguiendo el arroyo."))
            (princ (strcat "\n  Cauce: " (itoa (length r)) " puntos proyectados siguiendo el arroyo (cortes cada "
                           (rtos paso 2 2) " m, " (itoa (1+ jj)) " por corte; ancho medio "
                           (rtos (/ suma cortes) 2 2) " m)."))
            (princ (strcat "\n  Fondo con " (mpt:pct-txt (* 100.0 fondo)) "% de cada orilla hacia el centro."))
            (if (> unlado 0)
              (princ (strcat "\n  En " (itoa unlado) " cortes sólo un lado tiene puntos cerca: ahí la orilla sin puntos toma la Z de la otra.")))
            (if (> lejos 0)
              (princ (strcat "\n  En " (itoa lejos) " cortes (más allá de los puntos levantados) el cauce sigue con la Z de los últimos."))))
          (princ (strcat "\n  El arroyo está levantado en todo su largo (ningún tramo de más de "
                         (rtos tramo 2 0) " m sin puntos): no se proyecta nada.")))
        r)))))

;; Pide el o los polígonos de arroyo y devuelve (T . puntos proyectados), o
;; nil si hubo un error (ya avisó). Enter: sin arroyo.
(defun mpa:arroyos (datos capa-malla cero dx dy / ss i r res)
  (princ "\nSeleccione el polígono del arroyo (polilínea cerrada a lo largo del cauce), o Enter para seguir sin arroyo:")
  (setq ss (ssget '((0 . "LWPOLYLINE,POLYLINE"))) i 0 res (list T))
  (if (null ss)
    (princ "\n  Sin arroyo (no se seleccionó una polilínea): la malla se hace con la red normal.")
    (while (and res (< i (sslength ss)))
      (setq r (mpa:arroyo (ssname ss i) datos capa-malla cero dx dy))
      (if (= r 'ERROR) (setq res nil) (setq res (append res r)))
      (setq i (1+ i))))
  (setq mpa:*px* nil mpa:*py* nil mpa:*pc* nil)
  res)

;;; =====================================================================
;;;  MEMO_MallaInterp.lsp - Interpolación ENTRE curvas de nivel
;;;  (se agrega al inicio de MP_MallaPuntos.lsp al construir el bundle)
;;;
;;;  Método anterior (IDW): promediaba todas las curvas "cercanas" con
;;;  peso 1/d². Daba escalones junto a cada curva, dejaba huecos cuando
;;;  las curvas estaban separadas más de ~20 m y curvas lejanas de otros
;;;  niveles se colaban en el promedio.
;;;
;;;  Método nuevo (ENTRECURVAS), como CivilCAD:
;;;   1. Busca la curva más cercana al punto (z1, distancia d1).
;;;   2. Busca la curva más cercana del OTRO LADO del punto con otra
;;;      elevación (z2, d2).
;;;   3. z = z1 + (z2 - z1) * d1 / (d1 + d2)   (lineal entre las dos)
;;;   En cimas, fondos y bordes (no hay curva del otro lado) toma z1.
;;;  Usa la distancia a los SEGMENTOS (no sólo a los vértices) y un índice
;;;  por celdas para no revisar todas las curvas en cada punto.
;;;
;;;  MEMO_CONFIG:
;;;   MALLA_METODO  ENTRECURVAS (defecto) o IDW (el método anterior)
;;;   MALLA_RADIO   distancia máxima de búsqueda; 0 = automática
;;; =====================================================================

;;; Distancia de p al segmento (x1 y1 x2 y2 ...) -> (d qx qy)
(defun mpi:dist-seg (px py seg / ax ay bx by dx dy l2 tt qx qy)
  (setq ax (nth 0 seg) ay (nth 1 seg) bx (nth 2 seg) by (nth 3 seg)
        dx (- bx ax) dy (- by ay)
        l2 (+ (* dx dx) (* dy dy)))
  (if (< l2 1e-12)
    (setq qx ax qy ay)
    (progn
      (setq tt (/ (+ (* (- px ax) dx) (* (- py ay) dy)) (float l2)))
      (if (< tt 0.0) (setq tt 0.0))
      (if (> tt 1.0) (setq tt 1.0))
      (setq qx (+ ax (* tt dx)) qy (+ ay (* tt dy)))
    )
  )
  (list (sqrt (+ (* (- px qx) (- px qx)) (* (- py qy) (- py qy)))) qx qy)
)

;;; Celda (ix iy) -> lista de segmentos
(defun mpi:celda (ix iy / fila)
  (if (setq fila (cdr (assoc iy mpi:*filas*)))
    (cdr (assoc ix fila))
  )
)

;;; Celdas del anillo r alrededor de (cx cy), sólo las que existen
(defun mpi:anillo (cx cy r / res ix iy)
  (if (= r 0)
    (setq res (list (list cx cy)))
    (progn
      (setq ix (- cx r))
      (while (<= ix (+ cx r))
        (setq res (cons (list ix (- cy r)) (cons (list ix (+ cy r)) res))
              ix (1+ ix))
      )
      (setq iy (1+ (- cy r)))
      (while (< iy (+ cy r))
        (setq res (cons (list (- cx r) iy) (cons (list (+ cx r) iy) res))
              iy (1+ iy))
      )
    )
  )
  res
)

;;; Prepara la interpolación (llamado una vez por MALLA-PUNTOS)
(defun mpi:preparar (contour-data)
  (setq mpi:*metodo* (mpi:metodo))
  (if (/= mpi:*metodo* "IDW")
    (mpi:construir-indice contour-data)
    0
  )
)

;;; Construye el índice a partir de contour-data: ((z verts cerrada) ...)
(defun mpi:construir-indice (contour-data / id v a lsum nseg trip seg x0 x1 y0 y1
                                    ix ix1 iy iy1 diag ord filas fila celda
                                    iyact ixact radio)
  (setq id 0 mpi:*segs* nil lsum 0.0 nseg 0
        mpi:*x0* 1e99 mpi:*y0* 1e99 mpi:*xmax* -1e99 mpi:*ymax* -1e99)
  ;; 1. Segmentos (x1 y1 x2 y2 z id)
  (foreach c contour-data
    (setq id (1+ id) v (cadr c))
    (if (and (caddr c) (> (length v) 2)) (setq v (append v (list (car v)))))
    (if (= (length v) 1) (setq v (list (car v) (car v))))
    (setq a (car v) v (cdr v))
    (foreach b v
      (setq mpi:*segs* (cons (list (car a) (cadr a) (car b) (cadr b) (car c) id) mpi:*segs*)
            lsum (+ lsum (distance (list (car a) (cadr a)) (list (car b) (cadr b))))
            nseg (1+ nseg)
            mpi:*x0* (min mpi:*x0* (car a) (car b)) mpi:*xmax* (max mpi:*xmax* (car a) (car b))
            mpi:*y0* (min mpi:*y0* (cadr a) (cadr b)) mpi:*ymax* (max mpi:*ymax* (cadr a) (cadr b))
            a b)
    )
  )
  ;; 2. Tamaño de celda
  (setq diag (distance (list mpi:*x0* mpi:*y0*) (list mpi:*xmax* mpi:*ymax*)))
  (if (< diag 1e-6) (setq diag 1.0))
  (setq mpi:*s* (max (/ diag 150.0) (if (> nseg 0) (/ lsum nseg) 0.0) 1e-3)
        mpi:*nx* (fix (/ (- mpi:*xmax* mpi:*x0*) mpi:*s*))
        mpi:*ny* (fix (/ (- mpi:*ymax* mpi:*y0*) mpi:*s*)))
  ;; 3. Índice: cada segmento va a las celdas de su rectángulo
  (setq trip nil)
  (foreach seg mpi:*segs*
    (setq x0 (min (nth 0 seg) (nth 2 seg)) x1 (max (nth 0 seg) (nth 2 seg))
          y0 (min (nth 1 seg) (nth 3 seg)) y1 (max (nth 1 seg) (nth 3 seg))
          ix1 (fix (/ (- x1 mpi:*x0*) mpi:*s*))
          iy (fix (/ (- y0 mpi:*y0*) mpi:*s*))
          iy1 (fix (/ (- y1 mpi:*y0*) mpi:*s*)))
    (while (<= iy iy1)
      (setq ix (fix (/ (- x0 mpi:*x0*) mpi:*s*)))
      (while (<= ix ix1)
        (setq trip (cons (list iy ix seg) trip) ix (1+ ix))
      )
      (setq iy (1+ iy))
    )
  )
  ;; ordenar por fila y columna y agrupar: ((iy (ix seg...) ...) ...)
  (setq ord (vl-sort trip '(lambda (p q) (if (= (car p) (car q)) (< (cadr p) (cadr q)) (< (car p) (car q)))))
        filas nil fila nil celda nil iyact nil ixact nil)
  (foreach t3 ord
    (if (/= (car t3) iyact)
      (progn
        (if celda (setq fila (cons (cons ixact (reverse celda)) fila)))
        (if fila (setq filas (cons (cons iyact (reverse fila)) filas)))
        (setq iyact (car t3) ixact (cadr t3) fila nil celda nil)
      )
    )
    (if (/= (cadr t3) ixact)
      (progn
        (if celda (setq fila (cons (cons ixact (reverse celda)) fila)))
        (setq ixact (cadr t3) celda nil)
      )
    )
    (setq celda (cons (caddr t3) celda))
  )
  (if celda (setq fila (cons (cons ixact (reverse celda)) fila)))
  (if fila (setq filas (cons (cons iyact (reverse fila)) filas)))
  (setq mpi:*filas* filas trip nil ord nil)
  ;; 4. Radio máximo de búsqueda
  (setq radio (if memo:cfg-num (memo:cfg-num "MALLA_RADIO") 0.0))
  (setq mpi:*rmax* (* 0.25 diag))
  (if (> radio 0.0)
    (setq mpi:*rmax* radio)
    (setq mpi:*rmax* (mpi:radio-auto mpi:*rmax*))
  )
  nseg
)

;;; Separación típica entre curvas (mediana de una muestra) x 3
(defun mpi:radio-auto (tope / paso i lista d n med)
  (setq paso (max 1 (/ (length mpi:*segs*) 150)) i 0 lista nil)
  (foreach seg mpi:*segs*
    (if (= (rem i paso) 0)
      (if (setq d (mpi:dist-otra-z (nth 0 seg) (nth 1 seg) (nth 4 seg) tope))
        (setq lista (cons d lista))
      )
    )
    (setq i (1+ i))
  )
  (if lista
    (progn
      (setq lista (vl-sort lista '<) n (length lista)
            med (nth (/ n 2) lista))
      (max (* 3.0 med) (* 2.0 mpi:*s*))
    )
    tope
  )
)

;;; Distancia desde (px py) a la curva más cercana con elevación /= z
(defun mpi:dist-otra-z (px py z tope / cx cy r mejor fin lim r3)
  (setq cx (fix (/ (- px mpi:*x0*) mpi:*s*)) cy (fix (/ (- py mpi:*y0*) mpi:*s*))
        r 0 fin nil mejor nil)
  (while (not fin)
    (foreach c (mpi:anillo cx cy r)
      (foreach seg (mpi:celda (car c) (cadr c))
        (if (not (equal (nth 4 seg) z 1e-9))
          (progn
            (setq r3 (car (mpi:dist-seg px py seg)))
            (if (or (null mejor) (< r3 mejor)) (setq mejor r3))
          )
        )
      )
    )
    (setq lim (* r mpi:*s*))
    (if (or (and mejor (<= mejor lim)) (> lim tope) (mpi:fuera-p cx cy r))
      (setq fin T))
    (setq r (1+ r))
  )
  mejor
)

;;; T si el anillo r ya cubre todo el índice
(defun mpi:fuera-p (cx cy r)
  (and (<= (- cx r) 0) (>= (+ cx r) mpi:*nx*)
       (<= (- cy r) 0) (>= (+ cy r) mpi:*ny*))
)

;;; Elevación por interpolación entre curvas, o nil si no hay curva cerca
(defun mpi:entre-curvas (pt / px py cx cy r fin cand seg res id prev lim
                              b1 b2 d z dx1 dy1 dx2 dy2 e)
  (setq px (car pt) py (cadr pt)
        cx (fix (/ (- px mpi:*x0*) mpi:*s*)) cy (fix (/ (- py mpi:*y0*) mpi:*s*))
        r 0 fin nil cand nil)
  (while (not fin)
    ;; cand: lista de (id d qx qy z) con la menor distancia por curva
    (foreach c (mpi:anillo cx cy r)
      (foreach seg (mpi:celda (car c) (cadr c))
        (setq res (mpi:dist-seg px py seg) id (nth 5 seg)
              prev (assoc id cand))
        (cond
          ((null prev)
           (setq cand (cons (list id (car res) (cadr res) (caddr res) (nth 4 seg)) cand)))
          ((< (car res) (cadr prev))
           (setq cand (subst (list id (car res) (cadr res) (caddr res) (nth 4 seg)) prev cand)))
        )
      )
    )
    (setq lim (* r mpi:*s*) b1 nil b2 nil)
    ;; b1 = curva más cercana
    (foreach e cand (if (or (null b1) (< (cadr e) (cadr b1))) (setq b1 e)))
    ;; b2 = la más cercana del otro lado y con otra elevación
    (if b1
      (progn
        (setq dx1 (- (caddr b1) px) dy1 (- (cadddr b1) py))
        (foreach e cand
          (if (not (equal (nth 4 e) (nth 4 b1) 1e-9))
            (progn
              (setq dx2 (- (caddr e) px) dy2 (- (cadddr e) py))
              (if (and (< (+ (* dx1 dx2) (* dy1 dy2)) 0.0)
                       (or (null b2) (< (cadr e) (cadr b2))))
                (setq b2 e))
            )
          )
        )
      )
    )
    ;; Todo segmento a menos de "lim" ya fue revisado, así que:
    (cond
      ((and b1 (< (cadr b1) 1e-6)) (setq fin T))                 ; sobre la curva
      ((and b2 (<= (cadr b2) lim)) (setq fin T))                 ; b1 y b2 definitivos
      ((and b1 (<= (cadr b1) lim) (> lim mpi:*rmax*)) (setq fin T)) ; no hay curva del otro lado
      ((> lim (* 2.0 mpi:*rmax*)) (setq fin T))                  ; lejos de todo
      ((mpi:fuera-p cx cy r) (setq fin T))
    )
    (setq r (1+ r))
  )
  (cond
    ((or (null b1) (> (cadr b1) (* 2.0 mpi:*rmax*))) nil)        ; sin curvas cerca: sin punto
    ((< (cadr b1) 1e-6) (nth 4 b1))
    (b2 (+ (nth 4 b1) (* (- (nth 4 b2) (nth 4 b1)) (/ (cadr b1) (+ (cadr b1) (cadr b2))))))
    (T (nth 4 b1))                                               ; cima, fondo o borde
  )
)

;;; IDW: exactamente el método anterior de MALLA-PUNTOS v4.7
(defun mpi:idw (pt prepared-curves power / sum_w sum_we elev verts is-closed cl-result d w)
  (setq sum_w 0.0 sum_we 0.0)
  (foreach c prepared-curves
    (if (mp-is-near-curve pt c)
      (progn
        (setq elev (car c) verts (cadr c) is-closed (caddr c))
        (setq cl-result (mp-dist-to-poly pt verts is-closed))
        (if cl-result
          (progn
            (setq d (car cl-result))
            (if (< d 0.001) (setq d 0.001))
            (setq w (/ 1.0 (expt d power)))
            (setq sum_w (+ sum_w w))
            (setq sum_we (+ sum_we (* w elev)))
          )
        )
      )
    )
  )
  (if (> sum_w 0.0) (/ sum_we sum_w))
)

(defun mpi:metodo ()
  (if (and memo:cfg (= (strcase (memo:cfg "MALLA_METODO")) "IDW")) "IDW" "ENTRECURVAS")
)

;;; Punto de entrada usado por MALLA-PUNTOS
(defun mpi:elevacion (pt prepared-curves power)
  (if (= mpi:*metodo* "IDW")
    (mpi:idw pt prepared-curves power)
    (mpi:entre-curvas pt)
  )
)

(vl-load-com)

;; =============================================================
;; MALLA-PUNTOS v4.7 - Malla de puntos con IDW + Coloreo + Etiquetas
;; DCL integrado (no requiere archivo externo)
;; Incluye opcion de dibujar poligono de recorte
;; Validacion por palabra completa (Si/No/Dibujar)
;; Compatible con AutoCAD en espanol e ingles
;; Puntos estilo circulo con punto central (PDMODE=35, PDSIZE=-0.3)
;; Sin conflicto con comando nativo MALLA (MESH)
;; =============================================================

;; === Variables globales configurables (valores por defecto del dialogo) ===
(setq *curv-layers* '("CVL_CURV_D" "CVL_CURV_G"))
(setq *mp-pt-layer*   "MALLA_PUNTOS")   ; Capa para puntos (modo sin color)
(setq *mp-power*      2)                  ; Exponente IDW (1=lineal, 2=estandar, 3=mas suave)
(setq *mp-decimals*   2)                  ; Decimales de redondeo en elevacion
(setq *mp-max-pts*    50000)              ; Umbral para pedir confirmacion
(setq *mp-search-radius* 10.0)            ; Radio de busqueda para curvas cercanas

;; === Variables por defecto para el dialogo DCL ===
(setq *mp-def-dx*          0.50)
(setq *mp-def-dy*          0.50)
(setq *mp-def-color-on*    nil)
(setq *mp-def-capas*       10)
(setq *mp-def-prefijo*     "MP_COTA")
(setq *mp-def-bati*        nil)
(setq *mp-def-etiq*        nil)
(setq *mp-def-etiq-alt*    0.6)
(setq *mp-def-etiq-sep*    1.2)
(setq *mp-def-etiq-dec*    2)
(setq *mp-def-etiq-anc*    0.7)
(setq *mp-def-etiq-abs*    nil)
(setq *mp-def-etiq-capa-u* nil)
(setq *mp-def-etiq-capa-n* "ETIQUETAS_Z")
(setq *mp-def-leyenda*     nil)
(setq *mp-def-csv*         nil)
(setq *mp-def-csv-nom*     "MALLA_PUNTOS")
(setq *mp-def-datos*      "PUNTOS")    ; PUNTOS o CURVAS (recuerda la última mientras el dibujo esté abierto)
(setq *mp-def-arroyo*     "0")         ; 1 = desde puntos, seguir un arroyo (polígono a lo largo del cauce)
(setq *mp-def-relleno*    "0")         ; 1 = desde puntos, rellenar hasta el borde del polígono con talud

;; ============================================================
;; DCL INTEGRADO - Escribir dialogo de configuracion a temp file
;; ============================================================
(defun mp:escribir-dcl-config (/ f)
  (setq f (open (strcat (getvar "TEMPPREFIX") "mp_config.dcl") "w"))
  (if (not f) (progn (princ "\nError: no se pudo crear DCL temporal.") (exit)))
  (write-line "mp_config : dialog {" f)
  (write-line "  label = \"MALLA-PUNTOS v4.7 - Configuracion\";" f)
  (write-line "  : column {" f)
  ;; --- SECCION MALLA ---
  (write-line "    : boxed_column {" f)
  (write-line "      label = \"Malla de Puntos\";" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"Interpolar desde:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : radio_row { key = \"rr_datos\";" f)
  (write-line "          : radio_button { key = \"rb_puntos\"; label = \"Puntos con elevacion\"; }" f)
  (write-line "          : radio_button { key = \"rb_curvas\"; label = \"Curvas de nivel\"; }" f)
  (write-line "        }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_relleno\"; label = \"Rellenar hasta el borde del poligono con talud (con Puntos)\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"\"; width = 22; fixed_width = true; }" f)
  (write-line "        : text { label = \"Porcentaje en talud:\"; width = 42; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_talud\"; edit_width = 6; fixed_width = true; }" f)
  (write-line "        : text { label = \"%\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_arroyo\"; label = \"Seguir un arroyo (poligono a lo largo del cauce; con Puntos)\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"\"; width = 22; fixed_width = true; }" f)
  (write-line "        : text { label = \"De orilla a orilla baja hacia el centro:\"; width = 42; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_fondo\"; edit_width = 6; fixed_width = true; }" f)
  (write-line "        : text { label = \"%\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"Distancia X:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_dx\"; edit_width = 10; }" f)
  (write-line "        : text { label = \"Distancia Y:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_dy\"; edit_width = 10; }" f)
  (write-line "      }" f)
  (write-line "    }" f)
  (write-line "    spacer;" f)
  ;; --- SECCION COLOREO ---
  (write-line "    : boxed_column {" f)
  (write-line "      label = \"Coloreo por Cota Z\";" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"Activar coloreo:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_color\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"  Capas de color:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : radio_column { key = \"rc_capas\";" f)
  (write-line "          : radio_button { key = \"rb_5\";  label = \"5\";  }" f)
  (write-line "          : radio_button { key = \"rb_10\"; label = \"10\"; }" f)
  (write-line "          : radio_button { key = \"rb_15\"; label = \"15\"; }" f)
  (write-line "          : radio_button { key = \"rb_20\"; label = \"20\"; }" f)
  (write-line "          : radio_button { key = \"rb_custom\"; label = \"Personalizado:\"; }" f)
  (write-line "        }" f)
  (write-line "        : edit_box { key = \"eb_numcapas\"; edit_width = 6; value = \"10\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"  Prefijo capas:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_prefijo\"; edit_width = 15; }" f)
  (write-line "        : text { label = \"Batimetria:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_bati\"; }" f)
  (write-line "      }" f)
  (write-line "    }" f)
  (write-line "    spacer;" f)
  ;; --- SECCION ETIQUETAS ---
  (write-line "    : boxed_column {" f)
  (write-line "      label = \"Etiquetas de Elevacion\";" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"Activar etiquetas:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_etiq\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"  Altura texto:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_altura\"; edit_width = 8; }" f)
  (write-line "        : text { label = \"Separacion:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_sep\"; edit_width = 8; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"  Decimales:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_dec\"; edit_width = 8; }" f)
  (write-line "        : text { label = \"Ancho texto:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_ancho\"; edit_width = 8; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"  Valor absoluto Z:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_abs\"; }" f)
  (write-line "        : text { label = \"Capa unica:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_etiq_capa\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"  Nombre capa etiq:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_etiq_capa_nom\"; edit_width = 20; }" f)
  (write-line "      }" f)
  (write-line "    }" f)
  (write-line "    spacer;" f)
  ;; --- SECCION OPCIONES ---
  (write-line "    : boxed_column {" f)
  (write-line "      label = \"Opciones\";" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"Leyenda de cotas:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_leyenda\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"Exportar malla:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : toggle { key = \"tgl_csv\"; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : text { label = \"  Nombre archivo:\"; width = 18; fixed_width = true; }" f)
  (write-line "        : edit_box { key = \"eb_csv_nom\"; edit_width = 20; }" f)
  (write-line "      }" f)
  (write-line "      : row {" f)
  (write-line "        : toggle { key = \"tgl_solo\"; label = \"Solo exportar (no dibujar la malla)\"; }" f)
  (write-line "      }" f)
  (write-line "    }" f)
  (write-line "    spacer;" f)
  ;; --- BOTONES ---
  (write-line "    : row {" f)
  (write-line "      : button { key = \"btn_ayuda\"; label = \"Ayuda\"; width = 12; }" f)
  (write-line "      : button { key = \"btn_cancel\"; label = \"Cancelar\"; width = 12; }" f)
  (write-line "      : button { key = \"btn_ok\"; label = \"Aceptar\"; is_default = true; width = 12; }" f)
  (write-line "    }" f)
  (write-line "    errtile;" f)
  (write-line "  }" f)
  (write-line "}" f)
  (close f)
  (strcat (getvar "TEMPPREFIX") "mp_config.dcl")
)

;; ============================================================
;; CALLBACKS DEL DIALOGO
;; ============================================================

;; Activar/desactivar seccion de coloreo
(defun mp:dlg-toggle-color (/ val)
  (setq val (= (get_tile "tgl_color") "1"))
  (mode_tile "rb_5"           (if val 0 1))
  (mode_tile "rb_10"          (if val 0 1))
  (mode_tile "rb_15"          (if val 0 1))
  (mode_tile "rb_20"          (if val 0 1))
  (mode_tile "rb_custom"      (if val 0 1))
  (if (and val (= (get_tile "rb_custom") "1"))
    (mode_tile "eb_numcapas" 0)
    (mode_tile "eb_numcapas" 1))
  (mode_tile "eb_prefijo"     (if val 0 1))
  (mode_tile "tgl_bati"       (if val 0 1))
  (if (not val)
    (progn
      (set_tile "tgl_leyenda" "0")
      (mode_tile "tgl_leyenda" 1)
    )
  )
)

;; Activar/desactivar edit_box de capas personalizadas
(defun mp:dlg-toggle-capas-custom (/ val)
  (setq val (= (get_tile "rb_custom") "1"))
  (mode_tile "eb_numcapas" (if val 0 1))
)

;; Desmarcar otros radio buttons de capas
(defun mp:dlg-radio-capas ()
  (if (/= (get_tile "rb_custom") "1")
    (mode_tile "eb_numcapas" 1))
)

;; Activar/desactivar seccion de etiquetas
(defun mp:dlg-toggle-etiquetas (/ val)
  (setq val (= (get_tile "tgl_etiq") "1"))
  (mode_tile "eb_altura"       (if val 0 1))
  (mode_tile "eb_sep"          (if val 0 1))
  (mode_tile "eb_dec"          (if val 0 1))
  (mode_tile "eb_ancho"        (if val 0 1))
  (mode_tile "tgl_abs"         (if val 0 1))
  (mode_tile "tgl_etiq_capa"  (if val 0 1))
  (if (and val (= (get_tile "tgl_etiq_capa") "1"))
    (mode_tile "eb_etiq_capa_nom" 0)
    (mode_tile "eb_etiq_capa_nom" 1))
)

;; Activar/desactivar nombre de capa unica
(defun mp:dlg-toggle-etiq-capa (/ val-etiq val-capa)
  (setq val-etiq (= (get_tile "tgl_etiq") "1"))
  (setq val-capa (= (get_tile "tgl_etiq_capa") "1"))
  (if (and val-etiq val-capa)
    (mode_tile "eb_etiq_capa_nom" 0)
    (mode_tile "eb_etiq_capa_nom" 1))
)

;; Activar/desactivar nombre de archivo CSV
(defun mp:dlg-toggle-csv (/ val)
  (setq val (= (get_tile "tgl_csv") "1"))
  (mode_tile "eb_csv_nom" (if val 0 1))
  (mode_tile "tgl_solo" (if val 0 1))
)

;; Leer numero de capas desde dialogo
(defun mp:dlg-leer-num-capas (/ tmp)
  (if (= (get_tile "rb_custom") "1")
    (progn
      (setq tmp (atoi (get_tile "eb_numcapas")))
      (if (< tmp 2) (setq tmp 2))
      (if (> tmp 100) (setq tmp 100))
      tmp
    )
    (cond
      ((= (get_tile "rb_5") "1") 5)
      ((= (get_tile "rb_10") "1") 10)
      ((= (get_tile "rb_15") "1") 15)
      ((= (get_tile "rb_20") "1") 20)
      (T 10)
    )
  )
)

;; Leer toda la configuracion del dialogo
(defun mp:dlg-leer-config (/ tmp-h tmp-s tmp-w tmp-d tmp-cn)
  (setq tmp-h (distof (get_tile "eb_altura")))
  (if (not tmp-h) (setq tmp-h 0.6))
  (setq tmp-s (distof (get_tile "eb_sep")))
  (if (not tmp-s) (setq tmp-s 1.2))
  (setq tmp-d (atoi (get_tile "eb_dec")))
  (if (not tmp-d) (setq tmp-d 2))
  (setq tmp-w (distof (get_tile "eb_ancho")))
  (if (not tmp-w) (setq tmp-w 0.7))
  (setq tmp-cn (get_tile "eb_etiq_capa_nom"))
  (if (or (not tmp-cn) (= tmp-cn "")) (setq tmp-cn "ETIQUETAS_Z"))
  (list
    (distof (get_tile "eb_dx"))
    (distof (get_tile "eb_dy"))
    (= (get_tile "tgl_color") "1")
    (mp:dlg-leer-num-capas)
    (if (= (get_tile "eb_prefijo") "") "MP_COTA" (get_tile "eb_prefijo"))
    (= (get_tile "tgl_bati") "1")
    (= (get_tile "tgl_etiq") "1")
    tmp-h
    tmp-s
    tmp-d
    tmp-w
    (= (get_tile "tgl_abs") "1")
    (= (get_tile "tgl_etiq_capa") "1")
    tmp-cn
    (= (get_tile "tgl_leyenda") "1")
    (progn
      (setenv "MEMO_MALLA_SOLO" (get_tile "tgl_solo"))
      (setq *mpx:solo* (and (= (get_tile "tgl_csv") "1") (= (get_tile "tgl_solo") "1")))
      (= (get_tile "tgl_csv") "1"))
    (if (= (get_tile "eb_csv_nom") "") "MALLA_PUNTOS" (get_tile "eb_csv_nom"))
    (if (= (get_tile "rb_curvas") "1") "CURVAS" "PUNTOS")
    (get_tile "tgl_arroyo")
    (get_tile "tgl_relleno")
    (mpt:pct (get_tile "eb_talud"))
    (mpt:pct (get_tile "eb_fondo"))
  )
)

;; Inicializar valores del dialogo con las variables globales
(defun mp:dlg-inicializar ()
  (set_tile (if (= *mp-def-datos* "CURVAS") "rb_curvas" "rb_puntos") "1")
  (set_tile "tgl_arroyo" (if (= *mp-def-arroyo* "1") "1" "0"))
  (set_tile "tgl_relleno" (if (= *mp-def-relleno* "1") "1" "0"))
  (set_tile "eb_talud" (mpt:pct-txt (mp:pct-inicial "MALLA_RELLENO_TALUD" 50.0)))
  (set_tile "eb_fondo" (mpt:pct-txt (mp:pct-inicial "MALLA_ARROYO_FONDO" 10.0)))
  (mp:dlg-toggle-pct)
  (set_tile "eb_dx" (rtos *mp-def-dx* 2 2))
  (set_tile "eb_dy" (rtos *mp-def-dy* 2 2))
  (if *mp-def-color-on*
    (set_tile "tgl_color" "1")
    (set_tile "tgl_color" "0")
  )
  (cond
    ((= *mp-def-capas* 5)  (set_tile "rb_5" "1"))
    ((= *mp-def-capas* 10) (set_tile "rb_10" "1"))
    ((= *mp-def-capas* 15) (set_tile "rb_15" "1"))
    ((= *mp-def-capas* 20) (set_tile "rb_20" "1"))
    (T
      (set_tile "rb_custom" "1")
      (set_tile "eb_numcapas" (itoa *mp-def-capas*))
    )
  )
  (set_tile "eb_prefijo" *mp-def-prefijo*)
  (if *mp-def-bati*
    (set_tile "tgl_bati" "1")
    (set_tile "tgl_bati" "0")
  )
  (if *mp-def-etiq*
    (set_tile "tgl_etiq" "1")
    (set_tile "tgl_etiq" "0")
  )
  (set_tile "eb_altura" (rtos *mp-def-etiq-alt* 2 2))
  (set_tile "eb_sep" (rtos *mp-def-etiq-sep* 2 2))
  (set_tile "eb_dec" (itoa *mp-def-etiq-dec*))
  (set_tile "eb_ancho" (rtos *mp-def-etiq-anc* 2 2))
  (if *mp-def-etiq-abs*
    (set_tile "tgl_abs" "1")
    (set_tile "tgl_abs" "0")
  )
  (if *mp-def-etiq-capa-u*
    (set_tile "tgl_etiq_capa" "1")
    (set_tile "tgl_etiq_capa" "0")
  )
  (set_tile "eb_etiq_capa_nom" *mp-def-etiq-capa-n*)
  (if *mp-def-leyenda*
    (set_tile "tgl_leyenda" "1")
    (set_tile "tgl_leyenda" "0")
  )
  (if *mp-def-csv*
    (set_tile "tgl_csv" "1")
    (set_tile "tgl_csv" "0")
  )
  (set_tile "eb_csv_nom" *mp-def-csv-nom*)
  (set_tile "tgl_solo" (if (= (getenv "MEMO_MALLA_SOLO") "1") "1" "0"))
  (mp:dlg-toggle-color)
  (mp:dlg-toggle-etiquetas)
  (mp:dlg-toggle-csv)
)

;; Ayuda
(defun mp:dlg-ayuda ()
  (alert
    (strcat
      "MALLA-PUNTOS v4.7\n"
      "======================\n\n"
      "1. Elija de donde interpolar:\n"
      "   - PUNTOS con elevacion: red de triangulos (TIN), como\n"
      "     CivilCAD. La malla pasa por los puntos medidos.\n"
      "   - Rellenar hasta el borde (con PUNTOS): interpola y,\n"
      "     donde termina la interpolacion, sigue hasta el borde\n"
      "     del poligono (orilla del canal) subiendo con el\n"
      "     Porcentaje en talud (50%).\n"
      "   - Seguir un arroyo (con PUNTOS): seleccione un poligono\n"
      "     cerrado a lo largo del cauce. Donde falta levantar,\n"
      "     proyecta entre los puntos levantados a lo ancho del\n"
      "     cauce en los extremos, siguiendo su camino; de\n"
      "     orilla a orilla baja hacia el centro (10%).\n"
      "   Los dos porcentajes quedan guardados en MEMO_CONFIG.\n"
      "   - CURVAS de nivel: entre la curva cercana y la siguiente.\n"
      "   Configure las distancias de la malla (X/Y).\n"
      "2. Active COLOREO para puntos por rango de cota Z.\n"
      "   - Elija numero de capas (5/10/15/20/personalizado).\n"
      "   - El prefijo nombra las capas (ej: MP_COTA_1, MP_COTA_2...).\n"
      "   - BATIMETRIA invierte la escala de colores.\n"
      "3. Active ETIQUETAS para texto con la elevacion Z.\n"
      "   - Altura, separacion, decimales y ancho del texto.\n"
      "   - VALOR ABSOLUTO muestra Z positivo (para batimetria).\n"
      "   - CAPA UNICA pone todas las etiquetas en una sola capa.\n"
      "4. LEYENDA crea un cuadro visual con los colores por rango.\n"
      "5. CSV exporta los puntos a un archivo.\n\n"
      "DESPUES del dialogo:\n"
      "  - Puede seleccionar poligonos de recorte (Si).\n"
      "  - Puede DIBUJAR un poligono de recorte (Dibujar).\n"
      "  - O indicar el area de la malla (No).\n"
      "  - Con PUNTOS, al final seleccione los puntos\n"
      "    (Enter = todos los puntos visibles).\n\n"
      "COMANDOS:\n"
      "  MALLA-PUNTOS   -> comando principal\n"
      "  MLL            -> alias\n"
      "  EXPORTAR-PUNTOS / EXP -> exportar CSV\n\n"
      "NOTAS:\n"
      "  - PUNTOS: objetos PUNTO con Z (de ICE o IXYZ). Fuera del\n"
      "    contorno de los puntos no se pone malla (salvo con\n"
      "    Rellenar hasta el borde). MEMO_CONFIG >\n"
      "    lado maximo quita triangulos largos sobre huecos.\n"
      "  - Las curvas deben estar en capas: CVL_CURV_D / CVL_CURV_G\n"
      "  - Las curvas deben tener elevacion asignada (DXF 38).\n"
      "  - Los puntos se muestran como circulo con punto central\n"
      "    (PDMODE=35, PDSIZE=-0.3 en unidades absolutas)."
    )
  )
)

;; ============================================================
;; FUNCIONES AUXILIARES
;; ============================================================

;; Formatear tiempo
(defun mp-format-time (seconds / mins secs)
  (setq mins (fix (/ seconds 60)))
  (setq secs (fix (- seconds (* mins 60))))
  (if (> mins 0)
    (strcat (itoa mins) " min " (itoa secs) " seg")
    (strcat (itoa secs) " seg")
  )
)

;; Verificar punto dentro de poligono (metodo de angulos)
(defun mp-point-in-poly (pt poly-verts / x y n i angle-sum angle1 angle2)
  (setq x (car pt) y (cadr pt))
  (setq n (length poly-verts))
  (setq angle-sum 0.0) (setq i 0)
  (while (< i (1- n))
    (setq angle1 (angle (nth i poly-verts) (list x y)))
    (setq angle2 (angle (nth (1+ i) poly-verts) (list x y)))
    (setq angle-sum (+ angle-sum (mp-angle-diff angle1 angle2)))
    (setq i (1+ i))
  )
  (setq angle1 (angle (nth (1- n) poly-verts) (list x y)))
  (setq angle2 (angle (nth 0 poly-verts) (list x y)))
  (setq angle-sum (+ angle-sum (mp-angle-diff angle1 angle2)))
  (if (or
        (equal (abs angle-sum) (* 2 pi) 0.0001)
        (equal (abs angle-sum) (* 2 pi) 0.001)
        (equal (abs angle-sum) (* 2 pi) 0.01)
      )
    T nil
  )
)

;; Diferencia de angulos
(defun mp-angle-diff (a1 a2 / diff)
  (setq diff (- a2 a1))
  (while (> diff pi) (setq diff (- diff (* 2 pi))))
  (while (< diff (- pi)) (setq diff (+ diff (* 2 pi))))
  diff
)

;; Obtener vertices de poligono cerrado
(defun mp-get-poly-verts (ent / edata pts pt)
  (setq edata (entget ent)) (setq pts nil)
  (foreach item edata
    (if (and (= (car item) 10) (listp (cdr item)))
      (progn
        (setq pt (cdr item))
        (setq pts (cons (list (car pt) (cadr pt)) pts))
      )
    )
  )
  (if (not (equal (car pts) (last pts) 0.001))
    (setq pts (append pts (list (car pts))))
  )
  (reverse pts)
)

;; Obtener vertices de polilinea
(defun mp-get-verts (ent / edata pts pt)
  (setq edata (entget ent)) (setq pts nil)
  (foreach item edata
    (if (and (= (car item) 10) (listp (cdr item)))
      (progn
        (setq pt (cdr item))
        (setq pts (cons (list (car pt) (cadr pt)) pts))
      )
    )
  )
  (reverse pts)
)

;; Verificar si capa esta en lista
(defun mp-layer-match (lay layer-list / ll)
  (setq ll (mapcar 'strcase layer-list))
  (member (strcase lay) ll)
)

;; Distancia punto-segmento
(defun mp-dist-pt-seg (p a b / ax ay bx by px py sdx sdy len2 tt cx cy)
  (setq ax (car a) ay (cadr a) bx (car b) by (cadr b) px (car p) py (cadr p))
  (setq sdx (- bx ax) sdy (- by ay))
  (setq len2 (+ (* sdx sdx) (* sdy sdy)))
  (if (< len2 1e-10)
    (list (distance p a) a)
    (progn
      (setq tt (/ (+ (* (- px ax) sdx) (* (- py ay) sdy)) len2))
      (if (< tt 0.0) (setq tt 0.0))
      (if (> tt 1.0) (setq tt 1.0))
      (setq cx (+ ax (* tt sdx)) cy (+ ay (* tt sdy)))
      (list (distance p (list cx cy)) (list cx cy))
    )
  )
)

;; Distancia punto-polilinea
(defun mp-dist-to-poly (pt verts is-closed / n md d cp seg-result i)
  (setq n (length verts))
  (if (< n 2)
    (if verts (list (distance pt (car verts)) (car verts)) nil)
    (progn
      (setq md 1e99 cp nil i 0)
      (while (< i (1- n))
        (setq seg-result (mp-dist-pt-seg pt (nth i verts) (nth (1+ i) verts)))
        (setq d (car seg-result))
        (if (< d md)
          (progn (setq md d) (setq cp (cadr seg-result)))
        )
        (setq i (1+ i))
      )
      (if is-closed
        (progn
          (setq seg-result (mp-dist-pt-seg pt (nth (1- n) verts) (nth 0 verts)))
          (setq d (car seg-result))
          (if (< d md)
            (progn (setq md d) (setq cp (cadr seg-result)))
          )
        )
      )
      (if cp (list md cp) nil)
    )
  )
)

;; Pre-calcular datos de curvas (con bounding box)
(defun mp-prepare-curves (contour-data / prepared)
  (setq prepared nil)
  (foreach c contour-data
    (setq elev (car c) verts (cadr c) is-closed (caddr c))
    (setq xmin 1e99 xmax -1e99 ymin 1e99 ymax -1e99)
    (foreach pt verts
      (setq x (car pt) y (cadr pt))
      (if (< x xmin) (setq xmin x)) (if (> x xmax) (setq xmax x))
      (if (< y ymin) (setq ymin y)) (if (> y ymax) (setq ymax y))
    )
    (setq prepared (cons (list elev verts is-closed xmin xmax ymin ymax) prepared))
  )
  prepared
)

;; Verificar si punto esta cerca de curva (bounding box check)
(defun mp-is-near-curve (pt curve-data / x y xmin xmax ymin ymax radius)
  (setq x (car pt) y (cadr pt))
  (setq xmin (nth 3 curve-data) xmax (nth 4 curve-data)
        ymin (nth 5 curve-data) ymax (nth 6 curve-data))
  (setq radius *mp-search-radius*)
  (and
    (>= x (- xmin radius)) (<= x (+ xmax radius))
    (>= y (- ymin radius)) (<= y (+ ymax radius))
  )
)

;; ============================================================
;; FUNCIONES DE COLOREO Y ETIQUETADO
;; ============================================================

;; Crear capa con TrueColor
(defun mp-crear-capa (nombre color-rgb / tc)
  (if (not (tblsearch "LAYER" nombre))
    (progn
      (setq tc (+ (* (car color-rgb) 65536) (* (cadr color-rgb) 256) (caddr color-rgb)))
      (entmake (list
        (cons 0 "LAYER")
        (cons 100 "AcDbSymbolTableRecord")
        (cons 100 "AcDbLayerTableRecord")
        (cons 2 nombre)
        (cons 70 0)
        (cons 62 256)
        (cons 420 tc)
        (cons 6 "Continuous")
      ))
    )
  )
  T
)

;; Escala CCN 17 colores RGB
(defun mp-rgb-ccn (indice total batimetria
                   / escala ratio pos-frac pos-entera c1 c2 r g b)
  (setq escala
    '(
      (36 18 0) (100 50 0) (150 0 0) (255 0 0) (255 71 26)
      (255 100 0) (255 150 0) (255 255 0) (10 208 6) (6 147 44)
      (10 214 156) (0 200 255) (0 100 255) (0 0 255) (26 21 157)
      (16 13 99) (11 9 68)
    )
  )
  (if batimetria (setq escala (reverse escala)))
  (if (<= total 1)
    (setq ratio 0.0)
    (setq ratio (/ (float (1- indice)) (float (1- total))))
  )
  (setq pos-frac (* ratio (1- (length escala))))
  (setq pos-entera (fix pos-frac))
  (if (>= pos-entera (1- (length escala)))
    (setq pos-entera (1- (length escala)))
  )
  (if (= pos-entera (1- (length escala)))
    (nth pos-entera escala)
    (progn
      (setq c1 (nth pos-entera escala) c2 (nth (1+ pos-entera) escala)
            pos-frac (- pos-frac pos-entera))
      (setq r (fix (+ (car c1) (* pos-frac (- (car c2) (car c1))))))
      (setq g (fix (+ (cadr c1) (* pos-frac (- (cadr c2) (cadr c1))))))
      (setq b (fix (+ (caddr c1) (* pos-frac (- (caddr c2) (caddr c1))))))
      (list (max 0 (min 255 r)) (max 0 (min 255 g)) (max 0 (min 255 b)))
    )
  )
)

;; RGB -> hex string
(defun mp-rgb-a-hex (rgb / r g b)
  (defun mp-byte-hex (n / d)
    (setq d '("0" "1" "2" "3" "4" "5" "6" "7" "8" "9"
              "A" "B" "C" "D" "E" "F"))
    (strcat (nth (/ n 16) d) (nth (rem n 16) d))
  )
  (setq r (car rgb) g (cadr rgb) b (caddr rgb))
  (strcat "#" (mp-byte-hex r) (mp-byte-hex g) (mp-byte-hex b))
)

;; Generar lista de capas por cota
(defun mp-generar-capas-base (min-z max-z num-capas batimetria prefijo
                                       / intervalo i z-inicio z-fin nombre color lista-capas)
  (setq intervalo (if (> (- max-z min-z) 0.0) (/ (- max-z min-z) num-capas) 1.0))
  (setq i 1 lista-capas '())
  (repeat num-capas
    (setq z-inicio (+ min-z (* intervalo (1- i))))
    (setq z-fin    (+ min-z (* intervalo i)))
    (setq nombre   (strcat prefijo "_" (itoa i)))
    (setq color    (mp-rgb-ccn i num-capas batimetria))
    (setq lista-capas (cons (list nombre z-inicio z-fin color 0) lista-capas))
    (setq i (1+ i))
  )
  (list (reverse lista-capas) intervalo)
)

;; Crear leyenda de cotas
(defun mp-crear-leyenda (capas-info / punto-base y-pos escala-leyenda rgb-ley tc)
  (setq punto-base (getpoint "\n  Punto para la leyenda: "))
  (if punto-base
    (progn
      (if (not (tblsearch "LAYER" "LEYENDA_COTAS"))
        (mp-crear-capa "LEYENDA_COTAS" '(255 255 255))
      )
      (setq escala-leyenda (getvar "DIMSCALE"))
      (if (not escala-leyenda) (setq escala-leyenda 1.0))
      (entmake (list
        '(0 . "TEXT") (cons 8 "LEYENDA_COTAS")
        (cons 10 punto-base) (cons 40 (* 2.5 escala-leyenda))
        (cons 1 "LEYENDA DE COTAS Z")
        (cons 7 (getvar "TEXTSTYLE")) (cons 62 7)
      ))
      (setq y-pos (- (cadr punto-base) (* 4.0 escala-leyenda)))
      (foreach info (reverse capas-info)
        (setq rgb-ley (nth 3 info))
        (setq tc (+ (* (car rgb-ley) 65536) (* (cadr rgb-ley) 256) (caddr rgb-ley)))
        (entmake (list
          '(0 . "LWPOLYLINE") (cons 8 "LEYENDA_COTAS") (cons 420 tc)
          '(100 . "AcDbEntity") '(100 . "AcDbPolyline") (cons 90 4) (cons 70 1)
          (cons 10 (list (car punto-base) y-pos 0))
          (cons 10 (list (+ (car punto-base) (* 3.0 escala-leyenda)) y-pos 0))
          (cons 10 (list
            (+ (car punto-base) (* 3.0 escala-leyenda))
            (+ y-pos (* 2.0 escala-leyenda)) 0
          ))
          (cons 10 (list (car punto-base) (+ y-pos (* 2.0 escala-leyenda)) 0))
        ))
        (entmake (list
          '(0 . "TEXT") (cons 8 "LEYENDA_COTAS") (cons 420 tc)
          (cons 10 (list
            (+ (car punto-base) (* 4.0 escala-leyenda))
            (+ y-pos (* 0.5 escala-leyenda)) 0
          ))
          (cons 40 (* 2.0 escala-leyenda))
          (cons 1 (strcat
            (nth 0 info) "  Z: " (rtos (nth 1 info) 2 2) " - "
            (rtos (nth 2 info) 2 2) "  (" (itoa (nth 4 info)) " pts)"
          ))
          (cons 7 (getvar "TEXTSTYLE"))
        ))
        (setq y-pos (- y-pos (* 3.0 escala-leyenda)))
      )
      (princ "  Leyenda creada.")
    )
  )
)

;; Eliminar entidades de capas
(defun mp-eliminar-entidades-por-capa (lista-nombres / ss i)
  (foreach nom lista-nombres
    (setq ss (ssget "X" (list (cons 8 nom))))
    (if ss
      (progn
        (setq i 0)
        (repeat (sslength ss) (entdel (ssname ss i)) (setq i (1+ i)))
      )
    )
  )
)

;; Reemplazar indice en lista
(defun mp-reemplazar-indice (lista idx nuevo / i resultado)
  (setq i 0 resultado '())
  (foreach item lista
    (if (= i idx)
      (setq resultado (cons nuevo resultado))
      (setq resultado (cons item resultado))
    )
    (setq i (1+ i))
  )
  (reverse resultado)
)

;; Exportar puntos a CSV
(defun mp-export-points (pt-layer filename / ss i ent pt)
  (setq ss (ssget "X" (list (cons 0 "POINT") (cons 8 pt-layer))))
  (if ss
    (progn
      (setq file (open filename "w"))
      (write-line "X,Y,Z" file)
      (setq i 0)
      (while (< i (sslength ss))
        (setq ent (ssname ss i) pt (cdr (assoc 10 (entget ent))))
        (write-line
          (strcat
            (rtos (car pt) 2 3) ","
            (rtos (cadr pt) 2 3) ","
            (rtos (caddr pt) 2 3)
          )
          file
        )
        (setq i (1+ i))
      )
      (close file)
      (princ (strcat "\nPuntos exportados a: " filename))
    )
    (princ "\nNo hay puntos para exportar.")
  )
)

;; ============================================================
;; DIALOGO DE RESULTADOS (DCL temporal)
;; ============================================================
(defun mp-show-dialog (count total-pts contour-count use-poly poly-count elapsed
                       export-file color-on num-capas capas-info datos-modo
                       / dcl_file dcl_id time-str)
  (setq time-str (mp-format-time elapsed))
  (setq dcl_file (strcat (getvar "TEMPPREFIX") "mp_result.dcl"))
  (setq file (open dcl_file "w"))
  (if file
    (progn
      (write-line "mp_result : dialog {" file)
      (write-line "  label = \"MALLA DE PUNTOS - COMPLETADO\";" file)
      (write-line "  : column {" file)
      (write-line "    : text { label = \"========================================\"; }" file)
      (write-line "    : text { label = \"     PROCESO COMPLETADO EXITOSAMENTE\"; }" file)
      (write-line "    : text { label = \"========================================\"; }" file)
      (write-line "    spacer_1;" file)
      (write-line "    : row {" file)
      (write-line "      : text { label = \"Puntos generados:\"; width = 25; }" file)
      (write-line "      : text { key = \"count\"; width = 15; }" file)
      (write-line "    }" file)
      (write-line "    : row {" file)
      (write-line "      : text { label = \"Puntos evaluados:\"; width = 25; }" file)
      (write-line "      : text { key = \"total\"; width = 15; }" file)
      (write-line "    }" file)
      (write-line "    : row {" file)
      (write-line (strcat "      : text { label = \""
                          (if (= datos-modo "CURVAS") "Curvas utilizadas:" "Puntos utilizados:")
                          "\"; width = 25; }") file)
      (write-line "      : text { key = \"curves\"; width = 15; }" file)
      (write-line "    }" file)
      (write-line "    : row {" file)
      (write-line "      : text { label = \"Poligonos recorte:\"; width = 25; }" file)
      (write-line "      : text { key = \"polys\"; width = 15; }" file)
      (write-line "    }" file)
      (write-line "    : row {" file)
      (write-line "      : text { label = \"Tiempo ejecucion:\"; width = 25; }" file)
      (write-line "      : text { key = \"time\"; width = 15; }" file)
      (write-line "    }" file)
      (if color-on
        (progn
          (write-line "    : row {" file)
          (write-line "      : text { label = \"Color por cota:\"; width = 25; }" file)
          (write-line "      : text { key = \"colorinfo\"; width = 15; }" file)
          (write-line "    }" file)
        )
      )
      (write-line "    spacer_1;" file)
      (write-line "    : text { label = \"========================================\"; }" file)
      (if export-file
        (progn
          (write-line "    : row {" file)
          (write-line "      : text { label = \"Exportado a:\"; width = 25; }" file)
          (write-line "      : text { key = \"export\"; width = 15; }" file)
          (write-line "    }" file)
          (write-line "    spacer_1;" file)
        )
      )
      (write-line "    : text { label = \"Sugerencias:\"; }" file)
      (write-line "    : text { label = \"  Los puntos ya estan configurados como\"; }" file)
      (write-line "    : text { label = \"  circulo con punto central (PDMODE=35).\"; }" file)
      (write-line
        (strcat "    : text { label = \"  Capa puntos: " *mp-pt-layer* "\"; }")
        file
      )
      (write-line "    : text { label = \"  EXPORTAR-PUNTOS para exportar a CSV\"; }" file)
      (write-line "    spacer_1;" file)
      (write-line "    : row {" file)
      (write-line "      : button { label = \"Aceptar\"; key = \"accept\"; is_default = true; width = 20; }" file)
      (write-line "    }" file)
      (write-line "  }" file)
      (write-line "}" file)
      (close file)
      (setq dcl_id (load_dialog dcl_file))
      (if (> dcl_id 0)
        (progn
          (if (new_dialog "mp_result" dcl_id)
            (progn
              (set_tile "count" (itoa count))
              (set_tile "total" (itoa total-pts))
              (set_tile "curves" (itoa contour-count))
              (if (and use-poly (not (= use-poly "N")))
                (set_tile "polys" (itoa poly-count))
                (set_tile "polys" "No usado")
              )
              (set_tile "time" time-str)
              (if color-on
                (set_tile "colorinfo" (strcat "SI (" (itoa num-capas) " capas)"))
              )
              (if export-file
                (progn
                  (if (> (strlen export-file) 35)
                    (setq export-file
                      (strcat "..." (substr export-file (- (strlen export-file) 32))))
                  )
                  (set_tile "export" export-file)
                )
              )
              (action_tile "accept" "(done_dialog 1)")
              (start_dialog)
            )
            (princ "\nNo se pudo crear el dialogo.")
          )
          (unload_dialog dcl_id)
        )
        (princ "\nError al cargar el archivo DCL.")
      )
    )
    (princ "\nError al crear el archivo DCL.")
  )
)

;; ============================================================
;; Callback: guardar config y cerrar dialogo
;; ============================================================
;; Porcentaje para el cuadro: el de MEMO_CONFIG; sin él, el de la vez
;; anterior; si no, el de omisión
(defun mp:pct-inicial (k omision)
  (cond ((mpt:pct (if memo:cfg (memo:cfg k)))) ((mpt:pct (cdr (assoc k mpt:*cuadro*)))) (omision)))

;; Cada porcentaje se escribe sólo con su casilla marcada
(defun mp:dlg-toggle-pct ()
  (mode_tile "eb_talud" (if (= (get_tile "tgl_relleno") "1") 0 1))
  (mode_tile "eb_fondo" (if (= (get_tile "tgl_arroyo") "1") 0 1)))

(defun mp:dlg-guardar-y-cerrar (/ c)
  (setq c (mp:dlg-leer-config))
  (cond
    ((null (nth 20 c))
     (set_tile "error" "Porcentaje en talud: escriba un numero entre -1000 y 1000 (por ejemplo 50).")
     (mode_tile "eb_talud" 2))
    ((null (nth 21 c))
     (set_tile "error" "De orilla a orilla baja hacia el centro: escriba un numero entre -1000 y 1000 (por ejemplo 10).")
     (mode_tile "eb_fondo" 2))
    (T (setq *mp:cfg* c) (done_dialog 1))))

;; ============================================================
;; COMANDO PRINCIPAL: MALLA-PUNTOS (con dialogo DCL)
;; ============================================================
(defun c:MALLA-PUNTOS (/ *error* old-cmdecho old-filedia
  dlg-resultado cfg
  ss-cont n-cont ent-cont edata-cont elev-cont
  contour-data verts is-closed prepared-curves
  p1 p2 xmin xmax ymin ymax
  mp-dx mp-dy mp-nx mp-ny
  gx gy gz sum_w sum_we w d cl-result pt
  pt-layer power decimals
  count total ok ans
  i j ss-old k
  use-poly poly-ss poly-ents poly-verts-list
  point-list contour-count poly-count
  start-time end-time elapsed time-str
  color-on num-capas color-prefijo batimetria
  capas-info color-intervalo capas-resultado
  min-z max-z all-elevs tmp-z
  capa-indice capa-rgb capa-tc
  etiq-on etiq-alt etiq-sep etiq-dec etiq-anc etiq-abs
  etiq-capa-uni etiq-capa-nombre
  leyenda-on csv-on csv-nom export-file export-opt
  lista-previas idx poly-idx dcl-id ruta-dcl
  old-osmode lay-ent lay-name lay-data draw-ok ent-new
  resp-poly resp-poly-ok old-pdmode old-pdsize
  datos-modo red-info caja i0 i1 j0 j1 arroyo-on relleno-on)

  (setq ok T)
  (setq start-time (getvar "DATE"))
  (setq old-cmdecho (getvar "CMDECHO"))
  (setq old-filedia (getvar "FILEDIA"))

  ;; --- Limpiar cualquier comando activo pendiente de sesiones previas ---
  (while (> (getvar "CMDACTIVE") 0)
    (command "")
  )

  (setvar "CMDECHO" 0)
  (setq *mp:cfg* nil)

  (defun *error* (msg)
    (if old-cmdecho (setvar "CMDECHO" old-cmdecho))
    (if old-filedia (setvar "FILEDIA" old-filedia))
    (if old-pdmode (setvar "PDMODE" old-pdmode))
    (if old-pdsize (setvar "PDSIZE" old-pdsize))
    (mpt:liberar)
    (if (not (wcmatch (strcase msg)
              "*CANCEL*,*EXIT*,*QUIT*,*INTERRUPCION*,*BREAK*,*ABORT*"))
      (princ (strcat "\n[ERROR] " msg))
    )
    (princ)
  )

  ;; ============================================================
  ;; 1) Lanzar dialogo DCL
  ;; ============================================================
  (setq ruta-dcl (mp:escribir-dcl-config))
  (setq dcl-id (load_dialog ruta-dcl))
  (if (< dcl-id 0)
    (progn
      (princ "\nError al cargar DCL.")
      (setvar "CMDECHO" old-cmdecho)
      (setvar "FILEDIA" old-filedia)
      (princ) (exit)
    )
  )

  (if (not (new_dialog "mp_config" dcl-id))
    (progn
      (princ "\nError al crear dialogo.")
      (unload_dialog dcl-id)
      (setvar "CMDECHO" old-cmdecho)
      (setvar "FILEDIA" old-filedia)
      (princ) (exit)
    )
  )

  (action_tile "tgl_color"       "(mp:dlg-toggle-color)")
  (action_tile "rb_custom"       "(mp:dlg-toggle-capas-custom)")
  (action_tile "rb_5"            "(mp:dlg-radio-capas)")
  (action_tile "rb_10"           "(mp:dlg-radio-capas)")
  (action_tile "rb_15"           "(mp:dlg-radio-capas)")
  (action_tile "rb_20"           "(mp:dlg-radio-capas)")
  (action_tile "tgl_etiq"        "(mp:dlg-toggle-etiquetas)")
  (action_tile "tgl_etiq_capa"   "(mp:dlg-toggle-etiq-capa)")
  (action_tile "tgl_csv"         "(mp:dlg-toggle-csv)")
  (action_tile "btn_ayuda"       "(mp:dlg-ayuda)")
  (action_tile "btn_cancel"      "(done_dialog 0)")
  (action_tile "tgl_relleno"     "(mp:dlg-toggle-pct)")
  (action_tile "tgl_arroyo"      "(mp:dlg-toggle-pct)")
  (action_tile "btn_ok"          "(mp:dlg-guardar-y-cerrar)")

  (mp:dlg-inicializar)

  (setq dlg-resultado (start_dialog))
  (unload_dialog dcl-id)

  (if (/= dlg-resultado 1)
    (progn
      (princ "\nOperacion cancelada.")
      (setvar "CMDECHO" old-cmdecho)
      (setvar "FILEDIA" old-filedia)
      (princ) (exit)
    )
  )

  ;; ============================================================
  ;; 2) Leer configuracion
  ;; ============================================================
  (if (not *mp:cfg*)
    (progn
      (alert "Error: no se pudo leer la configuracion.")
      (setvar "CMDECHO" old-cmdecho)
      (setvar "FILEDIA" old-filedia)
      (princ) (exit)
    )
  )

  (setq cfg *mp:cfg*)
  (setq mp-dx            (nth 0 cfg))
  (setq mp-dy            (nth 1 cfg))
  (setq color-on         (nth 2 cfg))
  (setq num-capas        (nth 3 cfg))
  (setq color-prefijo    (nth 4 cfg))
  (setq batimetria       (nth 5 cfg))
  (setq etiq-on          (nth 6 cfg))
  (setq etiq-alt         (nth 7 cfg))
  (setq etiq-sep         (nth 8 cfg))
  (setq etiq-dec         (nth 9 cfg))
  (setq etiq-anc         (nth 10 cfg))
  (setq etiq-abs         (nth 11 cfg))
  (setq etiq-capa-uni    (nth 12 cfg))
  (setq etiq-capa-nombre (nth 13 cfg))
  (setq leyenda-on       (nth 14 cfg))
  (setq csv-on           (nth 15 cfg))
  (setq csv-nom          (nth 16 cfg))
  (setq datos-modo (if (= (nth 17 cfg) "CURVAS") "CURVAS" "PUNTOS"))
  (setq *mp-def-datos* datos-modo)
  (setq *mp-def-arroyo* (if (= (nth 18 cfg) "1") "1" "0")
        arroyo-on (and (= datos-modo "PUNTOS") (= *mp-def-arroyo* "1")))
  (setq *mp-def-relleno* (if (= (nth 19 cfg) "1") "1" "0")
        relleno-on (and (= datos-modo "PUNTOS") (= *mp-def-relleno* "1")))
  ;; porcentajes del cuadro: se usan en esta corrida y quedan en MEMO_CONFIG
  (setq mpt:*cuadro* (list (cons "MALLA_RELLENO_TALUD" (mpt:pct-txt (nth 20 cfg)))
                           (cons "MALLA_ARROYO_FONDO" (mpt:pct-txt (nth 21 cfg)))))
  (if memo:cfg-set
    (foreach p mpt:*cuadro*
      (if (not (equal (mpt:pct (memo:cfg (car p))) (mpt:pct (cdr p)) 1e-9))
        (memo:cfg-set (car p) (cdr p)))))

  (if (not mp-dx) (setq mp-dx 0.50))
  (if (not mp-dy) (setq mp-dy 0.50))
  (if (<= mp-dx 0.0)
    (progn (princ "\nERROR: Distancia X debe ser > 0.") (setq ok nil))
  )
  (if (<= mp-dy 0.0)
    (progn (princ "\nERROR: Distancia Y debe ser > 0.") (setq ok nil))
  )
  (if (and leyenda-on (not color-on))
    (setq leyenda-on nil)
  )
  (if (and etiq-on (not color-on))
    (progn (setq etiq-capa-uni T) (setq etiq-capa-nombre *mp-pt-layer*))
  )
  ;; MemoPRO: pregunta carpeta y formato (XYZ para HYPACK, CSV o TXT)
  (setq export-file (if (and csv-on csv-nom) (mpx:pedir-archivo csv-nom)))
  (if (and csv-on (not export-file)) (setq csv-on nil *mpx:solo* nil))
  (if (not csv-on) (setq *mpx:solo* nil))
  (if *mpx:solo* (princ "\n  Solo exportar: la malla no se dibuja."))

  ;; --- Configurar visualizacion de puntos: circulo con punto central ---
  (setq old-pdmode (getvar "PDMODE"))
  (setq old-pdsize (getvar "PDSIZE"))
  (setvar "PDMODE" 35)     ; circulo con punto en el centro
  (setvar "PDSIZE" -0.3)   ; 0.3 en unidades absolutas (negativo = absoluto)

  (princ "\n")
  (princ "============================================================\n")
  (princ "      MALLA DE PUNTOS v4.7 + MemoPRO 3.2.20 (puntos o curvas)\n")
  (princ "============================================================\n")
  (princ (strcat "\n  Distancia X: " (rtos mp-dx 2 2) "  Y: " (rtos mp-dy 2 2)))
  (princ (strcat "\n  Interpolar desde: "
    (cond ((= datos-modo "CURVAS") "CURVAS DE NIVEL")
          (arroyo-on "PUNTOS con elevación, siguiendo un arroyo")
          (T "PUNTOS con elevación (red de triángulos)"))
    (if relleno-on "; relleno hasta el borde con talud" "")))
  (if color-on
    (progn
      (princ (strcat "\n  Coloreo: SI (" (itoa num-capas) " capas, prefijo: " color-prefijo ")"))
      (if batimetria (princ "  [BATIMETRIA]"))
      (if etiq-on
        (princ (strcat
          "\n  Etiquetas: SI (h=" (rtos etiq-alt 2 2)
          " sep=" (rtos etiq-sep 2 2) " dec=" (itoa etiq-dec) ")"
        ))
      )
    )
    (princ "\n  Coloreo: NO (puntos en capa unica)")
  )
  (if csv-on
    (princ (strcat "\n  Exportar malla: " export-file))
  )
  (princ "\n  Puntos: circulo con punto central, tamaño 0.3 (absoluto)")

  (setq pt-layer *mp-pt-layer* power *mp-power* decimals *mp-decimals* poly-count 0)

  ;; ============================================================
  ;; 3) Poligono de recorte (Si / No / Dibujar)
  ;; ============================================================
  (if ok
    (progn
      (setq resp-poly-ok nil)
      (while (not resp-poly-ok)
        (setq resp-poly
          (getstring
            "\nUsar poligono de recorte? [Si/No/Dibujar] <No>: "
          )
        )
        (if (or (null resp-poly) (= resp-poly ""))
          (setq resp-poly "N")
        )
        (setq resp-poly (strcase resp-poly))

        (cond
          ;; --- Si ---
          ((member resp-poly '("S" "SI" "Y" "YES"))
           (setq use-poly "S")
           (setq resp-poly-ok T)
          )
          ;; --- No ---
          ((member resp-poly '("N" "NO"))
           (setq use-poly "N")
           (setq resp-poly-ok T)
          )
          ;; --- Dibujar ---
          ((member resp-poly '("D" "DI" "DIB" "DIBU" "DIBUJ" "DIBUJA" "DIBUJAR"))
           (setq use-poly "D")
           (setq resp-poly-ok T)
          )
          ;; --- Cualquier otra cosa ---
          (T
           (princ "\nOpcion no valida. Escriba Si, No o Dibujar.")
          )
        )
      )

      (cond
        ;; --- Opcion Dibujar ---
        ((= use-poly "D")
         (setq old-osmode (getvar "OSMODE"))
         (setvar "OSMODE" 5)   ; ENDPOINT + CENTER

         ;; Crear capa POLIGONO si no existe
         (if (not (tblsearch "LAYER" "POLIGONO"))
           (entmake
             (list
               '(0 . "LAYER")
               '(100 . "AcDbSymbolTableRecord")
               '(100 . "AcDbLayerTableRecord")
               (cons 2 "POLIGONO")
               (cons 70 0)
               (cons 62 1)
               (cons 370 30)
               (cons 6 "Continuous")
             )
           )
         )

         ;; Asegurar color rojo y grosor 3.0
         (if (tblsearch "LAYER" "POLIGONO")
           (progn
             (setq lay-data (entget (tblobjname "LAYER" "POLIGONO")))
             (if (assoc 62 lay-data)
               (setq lay-data (subst (cons 62 1) (assoc 62 lay-data) lay-data))
               (setq lay-data (append lay-data (list (cons 62 1))))
             )
             (if (assoc 370 lay-data)
               (setq lay-data (subst (cons 370 30) (assoc 370 lay-data) lay-data))
               (setq lay-data (append lay-data (list (cons 370 30))))
             )
             (entmod lay-data)
           )
         )

         (princ "\nDibuje el poligono de recorte (LWPOLYLINE cerrada).")
         (setvar "CLAYER" "POLIGONO")

         (setq draw-ok nil)
         (while (not draw-ok)
           (vl-cmdf "_.PLINE")
           (while (> (getvar "CMDACTIVE") 0)
             (vl-cmdf PAUSE)
           )
           (vl-cmdf "")
           ;; Drenar cualquier comando pendiente
           (while (> (getvar "CMDACTIVE") 0)
             (vl-cmdf "")
           )

           (setq ent-new (entlast))
           (if (and ent-new
                    (= (cdr (assoc 0 (entget ent-new))) "LWPOLYLINE")
                    (> (length (mp-get-poly-verts ent-new)) 2))
             (progn
               (setq poly-ents (list ent-new))
               (setq poly-verts-list (list (mp-get-poly-verts ent-new)))
               (setq poly-count 1)
               (setq draw-ok T)
               (princ "\nPoligono de recorte dibujado correctamente.")
             )
             (progn
               (princ "\nNo se dibujo una LWPOLYLINE valida. Intente de nuevo.")
               (if ent-new (entdel ent-new))
             )
           )
         )

         (setvar "OSMODE" old-osmode)
        )

        ;; --- Opcion Si ---
        ((= use-poly "S")
         (princ "\nSelecciona uno o mas poligonos (LWPOLYLINE):")
         (setq poly-ss (ssget '((0 . "LWPOLYLINE"))))
         (if (not poly-ss)
           (progn
             (princ "\nNo se seleccionaron poligonos. Area completa.")
             (setq use-poly "N")
           )
           (progn
             (setq poly-ents nil poly-verts-list nil i 0)
             (while (< i (sslength poly-ss))
               (setq ent (ssname poly-ss i))
               (setq poly-ents (cons ent poly-ents))
               (setq verts (mp-get-poly-verts ent))
               (if (> (length verts) 2)
                 (setq poly-verts-list (cons verts poly-verts-list))
                 (princ "\nPoligono con < 3 vertices ignorado.")
               )
               (setq i (1+ i))
             )
             (if (not poly-verts-list)
               (progn
                 (princ "\nNo hay poligonos validos.")
                 (setq use-poly "N")
               )
               (progn
                 (setq poly-count (length poly-verts-list))
                 (princ (strcat "\n" (itoa poly-count) " poligonos seleccionados."))
               )
             )
           )
         )
        )

        ;; --- Opcion No ---
        (T
         (setq use-poly "N")
        )
      )
    )
  )

  ;; ============================================================
  ;; 4) Area de la malla
  ;; ============================================================
  (if (and ok (or (null use-poly) (= use-poly "N")))
    (progn
      (princ "\nIndique el area de la malla (2 esquinas).")
      (setq p1 (getpoint "\nEsquina 1: "))
      (if (not p1) (setq ok nil))
    )
  )
  (if (and ok (or (null use-poly) (= use-poly "N")))
    (progn
      (setq p2 (getcorner p1 "\nEsquina 2: "))
      (if (not p2) (setq ok nil))
    )
  )
  (if (and ok use-poly (not (= use-poly "N")))
    (progn
      (setq xmin 1e99 xmax -1e99 ymin 1e99 ymax -1e99)
      (foreach verts poly-verts-list
        (foreach pt verts
          (setq x (car pt) y (cadr pt))
          (if (< x xmin) (setq xmin x)) (if (> x xmax) (setq xmax x))
          (if (< y ymin) (setq ymin y)) (if (> y ymax) (setq ymax y))
        )
      )
      (setq p1 (list xmin ymin) p2 (list xmax ymax))
      (princ (strcat
        "\nArea: X=" (rtos xmin 2 2) " a " (rtos xmax 2 2)
        " Y=" (rtos ymin 2 2) " a " (rtos ymax 2 2)
      ))
    )
  )

  ;; ============================================================
  ;; 5) Puntos o curvas, y capas de color
  ;; ============================================================
  (if (and ok (= datos-modo "PUNTOS"))
    (progn
      (setq red-info (mpt:desde-dibujo pt-layer (if arroyo-on (list mp-dx mp-dy))))
      (if (not red-info)
        (setq ok nil)
        (progn
          (if relleno-on (mpr:preparar))
          (setq contour-count (- (car red-info) mpt:*proyectados*))
          (if color-on
            (progn
              (setq min-z (cadr red-info) max-z (caddr red-info))
              (princ (strcat "\nRango cotas: " (rtos min-z 2 2) " a " (rtos max-z 2 2)))
              (princ (strcat "\nCalculando " (itoa num-capas) " rangos de color..."))
              (setq capas-resultado
                (mp-generar-capas min-z max-z num-capas batimetria color-prefijo))
              (setq capas-info (car capas-resultado))
              (setq color-intervalo (cadr capas-resultado))
              (princ (strcat "  Intervalo/rango: " (rtos color-intervalo 2 3)))
            )
          )
        )
      )
    )
  )
  (if (and ok (= datos-modo "CURVAS"))
    (progn
      (princ "\nBuscando curvas con elevacion...")
      (setq ss-cont (ssget "X" (list (cons 0 "LWPOLYLINE"))))
      (if (not ss-cont)
        (progn
          (princ "\nERROR: No se encontraron LWPOLYLINE.")
          (setq ok nil)
        )
        (progn
          (setq contour-data nil n-cont (sslength ss-cont) i 0)
          (while (< i n-cont)
            (setq ent-cont (ssname ss-cont i))
            (setq edata-cont (entget ent-cont))
            (if (and
                  (mp-layer-match (cdr (assoc 8 edata-cont)) *curv-layers*)
                  (assoc 38 edata-cont)
                  (or (/= (cdr (assoc 38 edata-cont)) 0.0) (= (strcase (memo:cfg "MALLA_CURVA_CERO")) "SI"))
                )
              (progn
                (setq elev-cont (cdr (assoc 38 edata-cont)))
                (setq verts (mp-get-verts ent-cont))
                (setq is-closed
                  (and (assoc 70 edata-cont)
                       (= (logand (cdr (assoc 70 edata-cont)) 1) 1))
                )
                (setq contour-data (cons (list elev-cont verts is-closed) contour-data))
              )
            )
            (setq i (1+ i))
          )
          (if (not contour-data)
            (progn
              (princ (strcat "\nERROR: " (itoa n-cont) " LWPOLYLINE sin elevacion."))
              (princ "\nUse ASIGNA-M o ASIGNA-P primero.")
              (setq ok nil)
            )
            (progn
              (setq contour-count (length contour-data))
              (princ (strcat "\n" (itoa contour-count) " curvas encontradas."))
              (princ "\nPreparando datos de curvas...")
              (setq prepared-curves (mp-prepare-curves contour-data))
              (princ (strcat "\nMetodo: " (mpi:metodo) " (cambiar con MEMO_CONFIG)"))
              (mpi:preparar contour-data)
              (if color-on
                (progn
                  (setq all-elevs (mapcar 'car contour-data))
                  (setq min-z (apply 'min all-elevs))
                  (setq max-z (apply 'max all-elevs))
                  ;; MemoPRO: BATIMETRIA sólo invierte la escala de colores; antes invertía
                  ;; también este rango (no la Z de cada punto) y todo salía de un color
                  (princ (strcat "\nRango cotas: " (rtos min-z 2 2) " a " (rtos max-z 2 2)))
                  (princ (strcat "\nCalculando " (itoa num-capas) " rangos de color..."))
                  (setq capas-resultado
                    (mp-generar-capas min-z max-z num-capas batimetria color-prefijo))
                  (setq capas-info (car capas-resultado))
                  (setq color-intervalo (cadr capas-resultado))
                  (princ (strcat "  Intervalo/rango: " (rtos color-intervalo 2 3)))
                )
              )
            )
          )
        )
      )
    )
  )

  ;; ============================================================
  ;; 6) Generar puntos
  ;; ============================================================
  (if ok
    (progn
      (setq xmin (min (car p1) (car p2))
            xmax (max (car p1) (car p2)))
      (setq ymin (min (cadr p1) (cadr p2))
            ymax (max (cadr p1) (cadr p2)))
      (setq mp-nx (fix (/ (- xmax xmin) mp-dx)))
      (setq mp-ny (fix (/ (- ymax ymin) mp-dy)))
      (if (< mp-nx 1) (setq mp-nx 1))
      (if (< mp-ny 1) (setq mp-ny 1))
      ;; MemoPRO: desde puntos, sólo las filas y columnas de la zona de los
      ;; puntos (fuera de ella no hay malla). Con un polígono mucho más grande
      ;; salían millones de nodos vacíos y tardaba horas. Los nodos son los mismos.
      ;; Al rellenar hasta el borde, toda el área.
      (if red-info
        (progn
          (setq caja (nth 6 red-info))
          (if (or (> (car caja) xmax) (< (caddr caja) xmin)
                  (> (cadr caja) ymax) (< (cadddr caja) ymin))
            (progn
              (princ "\nLos puntos con elevación quedan fuera del área de la malla: no se crea nada.")
              (setq ok nil))
            (progn
              (setq i0 (max 0 (fix (/ (- (car caja) xmin) mp-dx)))
                    i1 (min mp-nx (1+ (fix (/ (- (caddr caja) xmin) mp-dx))))
                    j0 (max 0 (fix (/ (- (cadr caja) ymin) mp-dy)))
                    j1 (min mp-ny (1+ (fix (/ (- (cadddr caja) ymin) mp-dy)))))
              (if (and (not relleno-on) (or (> i0 0) (< i1 mp-nx) (> j0 0) (< j1 mp-ny)))
                (progn
                  (princ (strcat "\nMalla ajustada a la zona de los puntos (el área completa daba "
                                 (itoa (1+ mp-nx)) " x " (itoa (1+ mp-ny)) ")."))
                  (setq xmin (+ xmin (* i0 mp-dx)) ymin (+ ymin (* j0 mp-dy))
                        mp-nx (- i1 i0) mp-ny (- j1 j0))))))))
      (setq total (* (1+ mp-nx) (1+ mp-ny)))
      (if ok
        (princ (strcat
          "\nMalla: " (itoa (1+ mp-nx)) " x " (itoa (1+ mp-ny))
          " = " (itoa total) " pts"
          (if (and use-poly (not (= use-poly "N"))) " (poligono)." ".")
        ))
      )
      (if (and ok (> total *mp-max-pts*))
        (progn
          (setq ans (getstring
            (strcat "\nADVERTENCIA: " (itoa total) " pts. Continuar? [S/N]: ")))
          (if (and ans (not (member (strcase ans) '("" "S" "SI" "Y" "YES"))))
            (progn (princ "\nCancelado.") (setq ok nil))
          )
        )
      )
      (if ok
        (progn
          (setq ss-old (if (not *mpx:solo*) (ssget "X" (list (cons 0 "POINT") (cons 8 pt-layer)))))
          (if ss-old
            (progn
              (setq k 0)
              (while (< k (sslength ss-old))
                (entdel (ssname ss-old k))
                (setq k (1+ k))
              )
              (princ (strcat "\nEliminados " (itoa (sslength ss-old)) " puntos previos."))
            )
          )
          (if (not (tblsearch "LAYER" pt-layer))
            (progn
              (entmake (list
                (cons 0 "LAYER")
                (cons 100 "AcDbSymbolTableRecord")
                (cons 100 "AcDbLayerTableRecord")
                (cons 2 pt-layer) (cons 70 0) (cons 62 7) (cons 6 "Continuous")
              ))
              (princ (strcat "\nCapa creada: " pt-layer))
            )
          )
          (if (and etiq-on etiq-capa-uni
                   (tblsearch "LAYER" etiq-capa-nombre))
            (progn
              (mp-eliminar-entidades-por-capa (list etiq-capa-nombre))
              (princ (strcat "\nLimpiada capa: " etiq-capa-nombre))
            )
          )
          (if (tblsearch "LAYER" "LEYENDA_COTAS")
            (progn
              (mp-eliminar-entidades-por-capa (list "LEYENDA_COTAS"))
            )
          )
        )
      )

      (if ok (progn
      (princ "\nGenerando puntos...")
      (setq count 0 total-pts 0 j 0 point-list nil)

      (while (<= j mp-ny)
        (setq gy (+ ymin (* j mp-dy)) i 0)
        (while (<= i mp-nx)
          (setq gx (+ xmin (* i mp-dx)))
          (setq total-pts (1+ total-pts))
          (setq inside-poly nil)
          (if (and use-poly (not (= use-poly "N")))
            (progn
              (setq poly-idx 0)
              (while (and (not inside-poly) (< poly-idx (length poly-verts-list)))
                (if (mp-point-in-poly (list gx gy) (nth poly-idx poly-verts-list))
                  (setq inside-poly T)
                )
                (setq poly-idx (1+ poly-idx))
              )
            )
            (setq inside-poly T)
          )
          (if inside-poly
            (progn
              (setq pt (list gx gy))
              (setq gz (if red-info (cond ((mpt:z pt)) (relleno-on (mpr:z pt))) (mpi:elevacion pt prepared-curves power)))
              (if gz
                (progn
                  (setq gz
                    (/ (fix (+ (* gz (expt 10.0 decimals)) (if (< gz 0.0) -0.5 0.5))) (expt 10.0 decimals)))
                  (if color-on
                    (progn
                      (cond
                        ((and memo:tc-usar-p (memo:tc-usar-p)) (setq capa-indice (memo:tc-indice-z gz)))
                        ((> (- max-z min-z) 0.0)
                          (setq capa-indice
                            (1+ (fix (/ (- gz min-z) color-intervalo)))))
                        (T (setq capa-indice 1))
                      )
                      (setq capa-indice
                        (max 1 (min (length capas-info) capa-indice)))
                      (setq capa-rgb (nth 3 (nth (1- capa-indice) capas-info)))
                      (setq capa-tc
                        (+ (* (car capa-rgb) 65536)
                           (* (cadr capa-rgb) 256)
                           (caddr capa-rgb)))
                      (mpx:dibujar (list
                        '(0 . "POINT") (cons 8 pt-layer)
                        (cons 62 256) (cons 420 capa-tc)
                        (cons 10 (list gx gy gz))
                      ))
                      (if etiq-on
                        (mpx:dibujar (list
                          '(0 . "TEXT")
                          (cons 8 (if etiq-capa-uni etiq-capa-nombre pt-layer))
                          (cons 62 256) (cons 420 capa-tc)
                          (cons 7 (getvar "TEXTSTYLE"))
                          '(72 . 1) '(73 . 0)
                          (cons 10 (list gx (- gy etiq-sep) 0.0))
                          (cons 11 (list gx (- gy etiq-sep) 0.0))
                          (cons 40 etiq-alt) (cons 41 etiq-anc)
                          (cons 1 (rtos (if etiq-abs (abs gz) gz) 2 etiq-dec))
                        ))
                      )
                      (setq idx (1- capa-indice))
                      (setq capas-info
                        (mp-reemplazar-indice capas-info idx
                          (list
                            (nth 0 (nth idx capas-info))
                            (nth 1 (nth idx capas-info))
                            (nth 2 (nth idx capas-info))
                            (nth 3 (nth idx capas-info))
                            (1+ (nth 4 (nth idx capas-info)))
                          )
                        )
                      )
                    )
                    (mpx:dibujar (list
                      (cons 0 "POINT")
                      (cons 10 (list gx gy gz))
                      (cons 8 pt-layer) (cons 62 2)
                    ))
                  )
                  (setq count (1+ count))
                  (if export-file
                    (setq point-list (cons (list gx gy gz) point-list))
                  )
                )
              )
            )
          )
          (setq i (1+ i))
        )
        (if (= (rem j 10) 0)
          (princ (strcat "\r  Fila " (itoa (1+ j)) "/" (itoa (1+ mp-ny)) " ... " (itoa count) " pts"))
        )
        (setq j (1+ j))
      )

      (if (and relleno-on (> mpr:*n* 0))
        (princ (strcat "\n  Relleno hasta el borde: " (itoa mpr:*n*) " puntos fuera de la interpolación, con talud de "
                       (mpt:pct-txt (* 100.0 mpr:*talud*)) "% (hasta " (rtos mpr:*dmax* 2 2) " m del borde de los puntos).")))
      (if (and export-file (> count 0))
        (progn
          (mpx:escribir export-file (reverse point-list) decimals)
        )
      )

      (if (and color-on leyenda-on (not *mpx:solo*))
        (mp-crear-leyenda capas-info)
      )

      (setq end-time (getvar "DATE"))
      (setq elapsed (* 86400.0 (- end-time start-time)))
      (setq time-str (mp-format-time elapsed))
      (princ "\n\n============================================================")
      (princ "\n              PROCESO COMPLETADO EXITOSAMENTE")
      (princ "\n============================================================")
      (princ (strcat "\n  Puntos generados: " (itoa count)))
      (princ (strcat "\n  Puntos evaluados: " (itoa total-pts)))
      (if red-info
        (princ (strcat "\n  Puntos utilizados: " (itoa contour-count)
                       (if (> mpt:*proyectados* 0)
                         (strcat " + " (itoa mpt:*proyectados*) " proyectados en el arroyo") "")
                       " (" (itoa (nth 3 red-info)) " triángulos)"))
        (princ (strcat "\n  Curvas utilizadas: " (itoa contour-count)))
      )
      (if color-on
        (progn
          (princ (strcat "\n  Coloreo: SI (" (itoa num-capas) " rangos, capa: " pt-layer ")"))
          (princ (strcat "\n  Intervalo/rango: " (rtos color-intervalo 2 3)))
          (if etiq-on (princ "\n  Etiquetas: SI"))
          (if leyenda-on (princ "\n  Leyenda: SI"))
        )
      )
      (if (and use-poly (not (= use-poly "N")))
        (princ (strcat "\n  Poligonos: " (itoa poly-count)))
      )
      (princ (strcat "\n  Tiempo: " time-str))
      (if export-file
        (princ (strcat "\n  Exportado: " export-file (if *mpx:solo* " (solo exportar: sin dibujar)" "")))
      )
      (princ "\n============================================================")
      (princ "\n  Puntos: circulo con punto central, tamaño 0.3 (absoluto)")
      (princ (strcat "\n  Capa puntos: " pt-layer))
      (princ "\n  EXPORTAR-PUNTOS para exportar a CSV")
      (princ "\n============================================================\n")

      (mp-show-dialog
        count total-pts contour-count use-poly poly-count elapsed
        export-file color-on
        (if color-on num-capas 0)
        (if color-on capas-info nil)
        datos-modo
      )
      ))
    )
  )

  ;; ============================================================
  ;; 7) Cierre limpio (evita comando fantasma BOX/CUADRO)
  ;; ============================================================
  (while (> (getvar "CMDACTIVE") 0)
    (command "")
  )

  ;; --- Restaurar visualizacion de puntos ---
  (if old-pdmode (setvar "PDMODE" old-pdmode))
  (if old-pdsize (setvar "PDSIZE" old-pdsize))

  (setq *mp:cfg* nil)
  (mpt:liberar)
  (setvar "CMDECHO" old-cmdecho)
  (setvar "FILEDIA" old-filedia)
  (princ)
)

;; ============================================================
;; COMANDO: Exportar puntos a CSV
;; ============================================================
(defun mpx:exportar-anterior (/ pt-layer filename)
  (setq pt-layer (getstring "\nNombre de la capa con puntos: "))
  (if (not pt-layer) (setq pt-layer "MALLA_PUNTOS"))
  (setq filename (getstring "\nNombre del archivo (sin extension): "))
  (if (not filename) (setq filename "PUNTOS"))
  (setq filename (strcat (getvar "DWGPREFIX") filename ".csv"))
  (mp-export-points pt-layer filename)
  (princ)
)

;; Alias seguros (evitando nombres de comandos nativos de AutoCAD)
;; MP eliminado: chocaba con EMPALME (acad.pgp). Use MLL.
(defun c:MLL () (c:MALLA-PUNTOS))
(defun c:EXP () (c:EXPORTAR-PUNTOS))

;; ============================================================
;; MENSAJES DE CARGA
;; ============================================================
(princ "\n")
(princ "============================================================\n")
(princ "      MALLA-PUNTOS v4.7 (DCL integrado + Poligono recorte)\n")
(princ "      Comandos disponibles:\n")
(princ "      - MALLA-PUNTOS     : Generar malla de puntos (comando principal)\n")
(princ "      - MLL              : Alias de MALLA-PUNTOS\n")
(princ "      - EXPORTAR-PUNTOS  : Exportar puntos a CSV\n")
(princ "      - EXP              : Alias de EXPORTAR-PUNTOS\n")
(princ "============================================================\n")
(princ "\n   DCL integrado: no requiere archivo externo\n")
(princ "\n   Nota: se elimino el alias MALLA porque AutoCAD lo\n")
(princ "   intercepta con el comando nativo MALLA (MESH).\n")
(princ "   Use MALLA-PUNTOS o MLL en su lugar.\n")
(princ "\n   Puntos estilo circulo con punto en el centro\n")
(princ "   (PDMODE=35, PDSIZE=-0.3 en unidades absolutas).\n")
(princ "\n   Compatible con AutoCAD en espanol e ingles.\n")
(princ "\n")
(princ)

;;; MemoPRO 3.2.19: con la tabla de colores activa (TCOLOR), los rangos de color
;;; son las bandas de la tabla (las abiertas, recortadas al rango de los puntos
;;; para la leyenda).
(defun mp-generar-capas (min-z max-z num-capas batimetria prefijo)
  (if (and memo:tc-usar-p (memo:tc-usar-p))
    (progn
      (princ (strcat "\n  Colores: tabla " (memo:tc-resumen)))
      (list
        (mapcar '(lambda (c) (list (car c) (max (cadr c) (min min-z (caddr c))) (min (caddr c) (max max-z (cadr c))) (cadddr c) 0))
                (memo:tc-clases prefijo))
        0.0))
    (mp-generar-capas-base min-z max-z num-capas batimetria prefijo)))


;;; MemoPRO 3.2.19: exportar la malla en XYZ (x y z con espacios, como lo lee
;;; HYPACK), CSV (X,Y,Z con encabezado) o TXT (con tabulador), eligiendo la
;;; carpeta. Recuerda la carpeta y el formato (MEMO_MALLA_CARPETA, _EXT).
(defun mpx:pedir-archivo (nombre / ext dir ruta)
  (setq ext (cond ((getenv "MEMO_MALLA_EXT")) ("xyz"))
        dir (cond ((getenv "MEMO_MALLA_CARPETA")) ((getvar "DWGPREFIX"))))
  (if (not (member ext '("xyz" "csv" "txt"))) (setq ext "xyz"))
  (setq ruta (getfiled "Exportar malla (XYZ para HYPACK, CSV o TXT)" (strcat dir nombre "." ext)
                       (cond ((= ext "csv") "csv;xyz;txt") ((= ext "txt") "txt;xyz;csv") ("xyz;csv;txt")) 1))
  (if ruta
    (progn
      (setq ext (strcase (vl-filename-extension ruta) T))
      (if (member ext '(".xyz" ".csv" ".txt")) (setenv "MEMO_MALLA_EXT" (substr ext 2)))
      (setenv "MEMO_MALLA_CARPETA" (strcat (vl-filename-directory ruta) "\\"))
      ruta)
    (progn (princ "\nNo se exporta la malla.") nil)))

;; Con "Solo exportar" los puntos y etiquetas de la malla no se dibujan
(setq *mpx:solo* nil)
(defun mpx:dibujar (d) (if *mpx:solo* d (entmake d)))

;; Escribe los puntos ((x y z) ...) según la extensión del archivo
(defun mpx:escribir (ruta pts dec / f ext sep n)
  (setq ext (strcase (cond ((vl-filename-extension ruta)) ("")) T)
        sep (cond ((= ext ".csv") ",") ((= ext ".txt") "\t") (" ")) n 0)
  (if (setq f (open ruta "w"))
    (progn
      (if (= ext ".csv") (write-line "X,Y,Z" f))
      (foreach p pts
        (write-line (strcat (rtos (car p) 2 dec) sep (rtos (cadr p) 2 dec) sep (rtos (caddr p) 2 dec)) f)
        (setq n (1+ n)))
      (close f)
      (princ (strcat "\nMalla exportada: " (itoa n) " puntos en " ruta
                     (cond ((= ext ".csv") " (CSV)") ((= ext ".txt") " (TXT con tabulador)") (" (XYZ con espacios, para HYPACK)"))))
      n)
    (progn (princ (strcat "\nNo se pudo escribir " ruta)) nil)))

;; EXPORTAR-PUNTOS: los puntos seleccionados (Enter = los de la capa de la
;; malla), en XYZ, CSV o TXT
(defun c:EXPORTAR-PUNTOS (/ capa ss ruta pts i)
  (setq capa (if *mp-pt-layer* *mp-pt-layer* "MALLA_PUNTOS"))
  (princ (strcat "\nPuntos a exportar (Enter = todos los de la capa " capa "): "))
  (setq ss (ssget '((0 . "POINT"))))
  (if (null ss) (setq ss (ssget "_X" (list '(0 . "POINT") (cons 8 capa)))))
  (cond
    ((null ss) (princ (strcat "\nNo hay puntos para exportar (capa " capa ").")))
    ((setq ruta (mpx:pedir-archivo capa))
      (setq i 0)
      (repeat (sslength ss)
        (setq pts (cons (cdr (assoc 10 (entget (ssname ss i)))) pts) i (1+ i)))
      (mpx:escribir ruta (reverse pts) (if (numberp *mp-decimals*) *mp-decimals* 3))))
  (princ))

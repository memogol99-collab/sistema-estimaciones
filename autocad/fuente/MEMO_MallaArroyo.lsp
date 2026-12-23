;;; =====================================================================
;;;  MEMO_MallaArroyo.lsp - Malla desde puntos SIGUIENDO UN ARROYO
;;;  (se agrega al inicio de MP_MallaPuntos.lsp al construir el bundle;
;;;   usa los arreglos y la configuración de MEMO_MallaTIN.lsp)
;;;
;;;  Para un arroyo que no se pudo levantar se dibuja un polígono cerrado a
;;;  lo largo del cauce. Sus dos lados largos son las orillas y los dos
;;;  cortos los extremos: los extremos se buscan solos (donde el contorno da
;;;  la vuelta) y se marcan en pantalla para confirmarlos, o se indican con
;;;  dos clics.
;;;
;;;  Las dos orillas se unen con cortes de orilla a orilla; el eje del
;;;  arroyo pasa por el centro de los cortes y sobre él se mide el
;;;  cadenamiento. De cada lado se toma el último punto levantado (el más
;;;  cercano a la orilla): a lo largo del arroyo, su Z va de uno a otro con
;;;  la pendiente entre ellos aunque estén lejos (sigue el camino del
;;;  arroyo, no la línea recta). En cada corte:
;;;
;;;     último punto                                    último punto
;;;        *.                                                .*
;;;           '. talud 50%                        talud 50% .'
;;;              '.  orilla                       orilla  .'
;;;                 '-._          fondo 10%         _.-'
;;;                      '-._                   _.-'
;;;                           '-.__ centro __.-'
;;;
;;;  de la orilla de un lado a la del otro el fondo va en línea recta (la
;;;  diferencia entre los lados) y además baja hacia el centro. Así se
;;;  proyectan puntos en el talud y dentro del cauce, que se suman a los
;;;  levantados para la red normal de la malla.
;;;
;;;  MEMO_CONFIG:
;;;   MALLA_ARROYO_DIST   distancia máxima de los puntos a las orillas para
;;;                       usarlos; 0 = automática (30 m o 3 anchos del cauce)
;;;   MALLA_ARROYO_TALUD  pendiente (%) del último punto de cada lado a la
;;;                       orilla del polígono (50; 0 = plano)
;;;   MALLA_ARROYO_FONDO  pendiente (%) de cada orilla hacia el centro del
;;;                       cauce (10; 0 = recto de orilla a orilla)
;;; =====================================================================

;;; Polígono del arroyo mientras se buscan sus orillas: vértices X Y y largo
;;; acumulado (el índice n repite el vértice 0), vértices y perímetro
(setq mpa:*n* 0 mpa:*px* nil mpa:*py* nil mpa:*pc* nil mpa:*per* 0.0)

;;; --- geometría ----------------------------------------------------------
(defun mpa:unit (dx dy / l)
  (setq l (sqrt (+ (* dx dx) (* dy dy))))
  (if (> l 1e-12) (list (/ dx l) (/ dy l)) (list 0.0 0.0)))
(defun mpa:dot (a b) (+ (* (car a) (car b)) (* (cadr a) (cadr b))))

;; Vértices (x y) de una LWPOLYLINE, sin repetidos seguidos ni el de cierre
(defun mpa:vertices (ent / r p)
  (foreach it (entget ent)
    (if (= (car it) 10)
      (progn
        (setq p (list (float (cadr it)) (float (caddr it))))
        (if (or (null r) (> (distance p (car r)) 1e-6)) (setq r (cons p r))))))
  (if (and r (cdr r) (< (distance (car r) (last r)) 1e-6)) (setq r (cdr r)))
  (reverse r))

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

;; Marca en pantalla las orillas (amarillo y azul) y los extremos (rojo)
(defun mpa:dibujar (orillas / o1 o2)
  (setq o1 (car orillas) o2 (cadr orillas))
  (mapcar '(lambda (a b) (grdraw a b 2)) o1 (cdr o1))
  (mapcar '(lambda (a b) (grdraw a b 4)) o2 (cdr o2))
  (grdraw (car o1) (car o2) 1)
  (grdraw (last o1) (last o2) 1))

;; Orillas del polígono cargado: las busca solo y pide confirmarlas; si no
;; están bien, se marcan los extremos con dos clics. Devuelve (o1 o2) o nil.
(defun mpa:buscar-orillas (ancho / ext orillas resp p1 p2)
  (if (setq ext (mpa:extremos (* 2.5 ancho)))
    (setq orillas (mpa:orillas (mpa:region (car ext) ancho) (mpa:region (cadr ext) ancho))))
  (if orillas
    (progn
      (mpa:dibujar orillas)
      (setq resp (getstring "\nOrillas en amarillo y azul, extremos en rojo. ¿Están bien? [Si/No] <Si>: "))
      (redraw)
      (if (and resp (wcmatch (strcase resp) "N*")) (setq orillas nil)))
    (princ "\nNo se encontraron solos los extremos del polígono del arroyo."))
  (if (null orillas)
    (progn
      (setq p1 (getpoint "\nHaga clic junto a un extremo del arroyo: ")
            p2 (if p1 (getpoint "\nHaga clic junto al otro extremo: ")))
      (if (and p1 p2)
        (progn
          (setq orillas (mpa:orillas (mpa:region (mpa:arista-cercana p1) 0.0)
                                     (mpa:region (mpa:arista-cercana p2) 0.0)))
          (if (null orillas) (princ "\nERROR: los dos clics marcan el mismo extremo."))))))
  orillas)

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

;; (d z) de la orilla en el cadenamiento s: entre dos puntos, en línea
;; recta; hasta lim antes del primero o después del último, los de ese
;; punto; más lejos, nil
(defun mpa:en-perfil (pf s lim / n ss ds zs lo hi m f)
  (setq n (car pf) ss (nth 1 pf) ds (nth 2 pf) zs (nth 3 pf))
  (cond
    ((<= s (mpt:gh ss 0))
     (if (<= (- (mpt:gh ss 0) s) lim) (list (mpt:gh ds 0) (mpt:gh zs 0))))
    ((>= s (mpt:gh ss (1- n)))
     (if (<= (- s (mpt:gh ss (1- n))) lim) (list (mpt:gh ds (1- n)) (mpt:gh zs (1- n)))))
    (T
     (setq lo 0 hi (1- n))
     (while (> (- hi lo) 1)
       (setq m (/ (+ lo hi) 2))
       (if (<= (mpt:gh ss m) s) (setq lo m) (setq hi m)))
     (setq f (/ (- s (mpt:gh ss lo)) (- (mpt:gh ss hi) (mpt:gh ss lo))))
     (list (+ (mpt:gh ds lo) (* f (- (mpt:gh ds hi) (mpt:gh ds lo))))
           (+ (mpt:gh zs lo) (* f (- (mpt:gh zs hi) (mpt:gh zs lo))))))))

;; Pendiente de MEMO_CONFIG (en %, como fracción); sin valor, la de omisión
(defun mpa:pendiente (clave omision / v)
  (setq v (mpt:cfg clave))
  (/ (if (and v (/= v "")) (atof v) omision) 100.0))

;;; --- un arroyo -------------------------------------------------------------
;; Puntos proyectados en el cauce del polígono ent: lista de (capa x y z), o
;; el símbolo ERROR (ya avisó). datos: (capa x y z) de los puntos levantados.
(defun mpa:arroyo (ent datos capa-malla cero dx dy / pts ancho orillas lin1 lin2 l1 l2 paso
                   m1 m2 c or1 or2 ls ds jj kk margen talud fondo pol nb x0 y0 x1 y1 b lado1 lado2
                   dentro x y z c1 c2 v w pf1 pf2 marcas r k s a e e1 e2 z1 z2 ux uy j falta suma cortes)
  (setq pts (mpa:vertices ent))
  (cond
    ((< (length pts) 4)
     (princ "\nERROR: el polígono del arroyo necesita al menos 4 vértices.")
     'ERROR)
    ((progn (mpa:cargar pts)
            (setq ancho (/ (* 2.0 (mpa:area pts)) mpa:*per*))
            (< ancho 1e-6))
     (princ "\nERROR: el polígono del arroyo no tiene área.")
     'ERROR)
    ((null (setq orillas (mpa:buscar-orillas ancho)))
     'ERROR)
    (T
     ;; las dos orillas, unidas con cortes cada ancho/4 (a lo más 4000)
     (setq lin1 (mpa:linea (car orillas)) lin2 (mpa:linea (cadr orillas))
           l1 (mpa:largo-linea lin1) l2 (mpa:largo-linea lin2)
           paso (max (/ ancho 4.0) (/ (max l1 l2) 4000.0))
           m1 (mpa:muestras lin1 (max 1 (fix (+ 0.5 (/ l1 paso)))))
           m2 (mpa:muestras lin2 (max 1 (fix (+ 0.5 (/ l2 paso)))))
           c (mpa:costuras m1 m2)
           or1 (list lin1 (car m1) (cadddr m1) (car c))
           or2 (list lin2 (car m2) (cadddr m2) (cadr c))
           ls (caddr c) m1 nil m2 nil c nil
           ;; puntos proyectados: un corte cada ds, con jj + 1 puntos de
           ;; orilla a orilla (jj par: uno queda en el centro)
           ds (max 0.5 dx dy (/ ancho 4.0))
           jj (* 2 (max 1 (min 4 (fix (+ 0.5 (/ ancho (* 2.0 ds)))))))
           kk (max 2 (min (fix (+ 0.999 (/ ls ds))) (1- (/ 20000 (1+ jj)))))
           margen (if (> (mpt:cfg-num "MALLA_ARROYO_DIST") 0.0)
                    (mpt:cfg-num "MALLA_ARROYO_DIST")
                    (max 30.0 (* 3.0 ancho)))
           talud (mpa:pendiente "MALLA_ARROYO_TALUD" 50.0)
           fondo (mpa:pendiente "MALLA_ARROYO_FONDO" 10.0)
           pol (mpa:linea (append pts (list (car pts))))
           nb (nth 4 pol) x0 1e99 y0 1e99 x1 -1e99 y1 -1e99 b 0)
     (while (< b nb)
       (setq x0 (min x0 (mpt:gh (nth 5 pol) b)) y0 (min y0 (mpt:gh (nth 6 pol) b))
             x1 (max x1 (mpt:gh (nth 7 pol) b)) y1 (max y1 (mpt:gh (nth 8 pol) b)) b (1+ b)))
     (princ (strcat "\nArroyo: eje de " (rtos ls 2 2) " m entre orillas de " (rtos l1 2 2)
                    " y " (rtos l2 2 2) " m."))
     ;; puntos levantados: de cada lado, (s d z); dentro del cauce, (s v)
     (setq lado1 nil lado2 nil dentro nil c1 nil c2 nil)
     (foreach d datos
       (setq x (cadr d) y (caddr d) z (cadddr d))
       (if (and (not (and capa-malla (= (strcase (car d)) (strcase capa-malla))))
                (or cero (not (equal z 0.0 1e-9)))
                (>= x (- x0 margen)) (<= x (+ x1 margen)) (>= y (- y0 margen)) (<= y (+ y1 margen))
                (or (setq c1 (mpa:cercano x y lin1 margen)) (setq c2 (mpa:cercano x y lin2 margen))))
         (progn
           (if c1 (setq c2 (mpa:cercano x y lin2 (car c1))))   ; la otra, sólo si está más cerca
           (cond
             ((mpa:dentro-p x y pol)
              (setq c1 (mpa:cercano x y lin1 margen) c2 (mpa:cercano x y lin2 margen))
              (if (and c1 c2)
                (setq v (/ (car c1) (max 1e-9 (+ (car c1) (car c2))))
                      dentro (cons (list (+ (* (- 1.0 v) (mpa:s-de-t (cadr c1) or1))
                                            (* v (mpa:s-de-t (cadr c2) or2)))
                                         v)
                                   dentro))))
             ((and c2 (or (null c1) (< (car c2) (car c1))))
              (if (not (caddr c2)) (setq lado2 (cons (list (mpa:s-de-t (cadr c2) or2) (car c2) z) lado2))))
             ((not (caddr c1))
              (setq lado1 (cons (list (mpa:s-de-t (cadr c1) or1) (car c1) z) lado1))))))
       (setq c1 nil c2 nil))
     (setq w (max ds (/ ancho 2.0)) pf1 (mpa:perfil lado1 w) pf2 (mpa:perfil lado2 w))
     (princ (strcat "\n  Puntos de los lados: " (itoa (length lado1)) " de un lado y "
                    (itoa (length lado2)) " del otro (a menos de " (rtos margen 2 2) " m de las orillas)"
                    (if dentro (strcat "; " (itoa (length dentro)) " dentro del cauce (se usan como están)") "")
                    "."))
     (cond
       ((or (null pf1) (null pf2))
        (princ (strcat "\nERROR: no hay puntos con elevación de un lado del arroyo (a menos de "
                       (rtos margen 2 2) " m de la orilla). Para buscar más lejos: MEMO_CONFIG > MALLA_ARROYO_DIST."))
        'ERROR)
       (T
        (princ (strcat "\n  Z de las orillas: de los " (itoa (car pf1)) " y " (itoa (car pf2))
                       " puntos más cercanos a cada una."))
        ;; donde hay un punto levantado dentro del cauce no se proyecta
        (setq marcas (mpt:arreglo 3 (* (1+ kk) (1+ jj))))
        (vlax-safearray-fill marcas (mpt:lista (* (1+ kk) (1+ jj)) 0))
        (foreach p dentro
          (mpt:sh marcas (+ (* (1+ jj) (max 0 (min kk (fix (+ 0.5 (/ (* kk (car p)) ls))))))
                            (max 0 (min jj (fix (+ 0.5 (* jj (cadr p)))))))
                  1))
        ;; corte k, de la orilla 1 (a, v = 0) a la 2 (b, v = 1): el último
        ;; punto de cada lado (a la distancia d de su orilla, con su Z), el
        ;; talud hasta la orilla y el fondo de una orilla a la otra, más
        ;; bajo hacia el centro
        (setq r nil k 0 falta 0 suma 0.0 cortes 0)
        (while (<= k kk)
          (setq s (* ls (/ (float k) kk))
                a (mpa:punto-en lin1 (mpa:t-de-s s or1))
                b (mpa:punto-en lin2 (mpa:t-de-s s or2))
                e (distance a b)
                e1 (mpa:en-perfil pf1 s w) e2 (mpa:en-perfil pf2 s w))
          (if (and e1 e2 (> e 1e-6))
            (progn
              (setq z1 (- (cadr e1) (* talud (car e1)))          ; Z de cada orilla
                    z2 (- (cadr e2) (* talud (car e2)))
                    ux (/ (- (car b) (car a)) e) uy (/ (- (cadr b) (cadr a)) e)
                    j 0 suma (+ suma e) cortes (1+ cortes))
              ;; arriba del talud, por fuera del polígono
              (if (> (car e1) 0.1)
                (setq r (cons (list "MEMO_ARROYO" (- (car a) (* ux (car e1))) (- (cadr a) (* uy (car e1))) (cadr e1)) r)))
              (if (> (car e2) 0.1)
                (setq r (cons (list "MEMO_ARROYO" (+ (car b) (* ux (car e2))) (+ (cadr b) (* uy (car e2))) (cadr e2)) r)))
              (while (<= j jj)
                (if (= (mpt:gh marcas (+ (* (1+ jj) k) j)) 0)
                  (setq v (/ (float j) jj)
                        r (cons (list "MEMO_ARROYO"
                                      (+ (car a) (* v (- (car b) (car a))))
                                      (+ (cadr a) (* v (- (cadr b) (cadr a))))
                                      (- (+ z1 (* v (- z2 z1))) (* fondo e (min v (- 1.0 v)))))
                                r)))
                (setq j (1+ j))))
            (setq falta (1+ falta)))
          (setq k (1+ k)))
        (princ (strcat "\n  Cauce: " (itoa (length r)) " puntos proyectados siguiendo el arroyo (cortes cada "
                       (rtos (/ ls kk) 2 2) " m, " (itoa (1+ jj)) " por corte"
                       (if (> cortes 0) (strcat "; ancho medio " (rtos (/ suma cortes) 2 2) " m") "") ")."))
        (princ (strcat "\n  Talud de " (rtos (* 100.0 talud) 2 0) "% del último punto de cada lado a la orilla; fondo con "
                       (rtos (* 100.0 fondo) 2 0) "% hacia el centro (MEMO_CONFIG > MALLA_ARROYO_TALUD y MALLA_ARROYO_FONDO)."))
        (if (> falta 0)
          (princ (strcat "\n  " (itoa falta) " cortes sin puntos de los dos lados cerca: ahí la malla usa la red normal.")))
        r)))))

;; Pide el o los polígonos de arroyo y devuelve (T . puntos proyectados), o
;; nil si hubo un error (ya avisó). Enter: sin arroyo.
(defun mpa:arroyos (datos capa-malla cero dx dy / ss i r res)
  (princ "\nSeleccione el polígono del arroyo (polilínea cerrada a lo largo del cauce), o Enter para seguir sin arroyo:")
  (setq ss (ssget '((0 . "LWPOLYLINE"))) i 0 res (list T))
  (if (null ss)
    (princ "\n  Sin arroyo.")
    (while (and res (< i (sslength ss)))
      (setq r (mpa:arroyo (ssname ss i) datos capa-malla cero dx dy))
      (if (= r 'ERROR) (setq res nil) (setq res (append res r)))
      (setq i (1+ i))))
  (setq mpa:*px* nil mpa:*py* nil mpa:*pc* nil)
  res)

;;; MemoPRO 3.2.13 - archivo generado por construir_bundle.py
;;; Origen: @fuente/BNP_BordesNube.lsp

;;; =====================================================================
;;;  BNP_BordesNube.lsp - Bordes de una nube de puntos (MemoPRO)  v1.0
;;;
;;;  BNP  Bordes de una nube de puntos, como los de una superficie de
;;;       Civil 3D, en AutoCAD solo (también en ZWCAD), sin Civil 3D:
;;;         1. Con los puntos (objetos POINT) arma la red de triángulos
;;;            (TIN, Delaunay), la misma de MALLA-PUNTOS (MLL).
;;;         2. Quita los triángulos con algún lado más largo que la
;;;            "longitud máxima de lado" (en Civil 3D, "Maximum triangle
;;;            length"): son los que cruzan zonas sin puntos, por fuera de
;;;            la nube o por dentro (islas, huecos).
;;;         3. Dibuja como polilíneas cerradas el contorno de lo que queda:
;;;            el borde exterior (uno por cada zona separada) y el borde de
;;;            cada isla (bordes interiores).
;;;       Sugiere la longitud máxima (3 veces el lado típico de la red). Se
;;;       puede cambiar y volver a ver los bordes las veces que haga falta
;;;       sin volver a triangular. Todo se deshace con un solo U.
;;;
;;;  Las polilíneas pasan exactamente por los puntos del borde. Pueden ser
;;;  2D (en elevación 0) o 3D (con la Z de cada punto). Sirven de contorno
;;;  exterior y de contornos "Ocultar" de una superficie de Civil 3D, para
;;;  recortar con MLL o para medir el área con datos.
;;;
;;;  La red de triángulos es una copia de fuente/MEMO_MallaTIN.lsp con el
;;;  prefijo bnt: (la escribe herramientas/copiar_tin.py; el generador se
;;;  detiene si no es igual): BNP no necesita que MALLA-PUNTOS esté cargado.
;;; =====================================================================

(vl-load-com)

;;; ---------------------------------------------------------------------
;;; Estado mientras dura el comando
;;; ---------------------------------------------------------------------
(setq bnp:*n* 0                      ; puntos distintos
      bnp:*ox* nil bnp:*oy* nil      ; X Y del dibujo de cada punto distinto
      bnp:*x0* 0.0 bnp:*y0* 0.0      ; esquina de los puntos
      bnp:*capas* nil                ; capas visibles (memoria)
      bnp:*dcl* nil bnp:*dclid* nil  ; cuadro de diálogo
      bnp:*leido* nil bnp:*sugerida* 0.0)

;;; Ajustes que se recuerdan de una vez a otra (getenv / setenv)
(setq bnp:*omision* '(("MEMO_BNP_ISLAS" . "1")
                      ("MEMO_BNP_AREA_MIN" . "0")
                      ("MEMO_BNP_TIPO" . "0")
                      ("MEMO_BNP_CAPA_EXT" . "BORDE_EXTERIOR")
                      ("MEMO_BNP_CAPA_ISLA" . "BORDE_ISLAS")))

(defun bnp:ajuste (k / v)
  (setq v (vl-catch-all-apply 'getenv (list k)))
  (if (and (= (type v) 'STR) (/= v "")) v (cdr (assoc k bnp:*omision*))))

(defun bnp:recordar (k v) (vl-catch-all-apply 'setenv (list k v)))

;;; ---------------------------------------------------------------------
;;; Textos y números
;;; ---------------------------------------------------------------------
;; Número escrito por el usuario (" 12,5 ", "30"): el valor, o nil
(defun bnp:num (s / i c r)
  (setq r "" i 1)
  (if (= (type s) 'STR)
    (while (<= i (strlen s))
      (setq c (substr s i 1) i (1+ i))
      (cond ((= c ",") (setq r (strcat r ".")))
            ((/= c " ") (setq r (strcat r c))))))
  (if (/= r "") (distof r 2)))

;; Número como texto con hasta dec decimales, sin ceros de más (12.5, 3)
(defun bnp:txt (v dec / s)
  (setq s (rtos v 2 dec))
  (if (vl-string-search "." s)
    (progn
      (while (= (substr s (strlen s)) "0") (setq s (substr s 1 (1- (strlen s)))))
      (if (= (substr s (strlen s)) ".") (setq s (substr s 1 (1- (strlen s)))))))
  s)

;; La sugerida, redondeada a 2 cifras significativas (12.36 -> 12, 0.734 -> 0.73)
(defun bnp:redondear (v / e)
  (if (<= v 0.0)
    0.0
    (progn
      (setq e (expt 10.0 (- (fix (+ 1000.0 (/ (log v) (log 10.0)))) 1001)))
      (* e (fix (+ 0.5 (/ v e)))))))

;;; ---------------------------------------------------------------------
;;; Puntos del dibujo
;;; ---------------------------------------------------------------------
;; ¿Capa encendida y sin congelar? (con memoria por capa)
(defun bnp:visible-p (lay / r v)
  (if (setq r (assoc (strcase lay) bnp:*capas*))
    (cdr r)
    (progn
      (setq r (tblsearch "LAYER" lay)
            v (and r (>= (cdr (assoc 62 r)) 0) (= 0 (logand 1 (cdr (assoc 70 r))))))
      (setq bnp:*capas* (cons (cons (strcase lay) v) bnp:*capas*))
      v)))

;; Pide los puntos; devuelve la lista de sus (x y z)
(defun bnp:leer (/ ss todos i d datos ocultos)
  (princ "\nSeleccione los puntos (POINT) de la nube, o Enter para usar todos los visibles: ")
  (setq ss (ssget '((0 . "POINT"))) bnp:*capas* nil i 0 ocultos 0)
  (if (null ss) (setq ss (ssget "X" '((0 . "POINT") (410 . "Model"))) todos T))
  (if ss
    (while (< i (sslength ss))
      (setq d (entget (ssname ss i)))
      (if (and todos (not (bnp:visible-p (cdr (assoc 8 d)))))
        (setq ocultos (1+ ocultos))
        (setq datos (cons (cdr (assoc 10 d)) datos)))
      (setq i (1+ i))))
  (if (> ocultos 0)
    (princ (strcat "\n  " (itoa ocultos) " puntos en capas apagadas o congeladas: no se usan.")))
  datos)

(defun bnp:ox (i) (vlax-safearray-get-element bnp:*ox* i))
(defun bnp:oy (i) (vlax-safearray-get-element bnp:*oy* i))

;; Junta los repetidos (misma X,Y a una décima de milímetro: Z promedio) y
;; arma la red. Devuelve (puntos-distintos repetidos triángulos).
(defun bnp:preparar (pts / x0 y0 x1 y1 u m ax ay az bx by lx ly lz lox loy claves xx yy gx gy gs gn ga gb rep n)
  (setq x0 1e99 y0 1e99 x1 -1e99 y1 -1e99)
  (foreach p pts
    (setq x0 (min x0 (car p)) x1 (max x1 (car p)) y0 (min y0 (cadr p)) y1 (max y1 (cadr p))))
  ;; enteros relativos a la esquina, en décimas de milímetro (más grueso si
  ;; los puntos ocupan más de 4 km), como MLL: la orientación sale exacta
  (setq u (max 0.0001 (/ (max (- x1 x0) (- y1 y0)) 4e7))
        bnt:*u* u bnp:*x0* x0 bnp:*y0* y0
        m (length pts)
        ax (bnt:arreglo 5 m) ay (bnt:arreglo 5 m) az (bnt:arreglo 5 m)
        bx (bnt:arreglo 5 m) by (bnt:arreglo 5 m))
  (vlax-safearray-fill bx (mapcar '(lambda (p) (float (car p))) pts))
  (vlax-safearray-fill by (mapcar '(lambda (p) (float (cadr p))) pts))
  (vlax-safearray-fill az (mapcar '(lambda (p) (float (caddr p))) pts))
  (setq lx (mapcar '(lambda (p) (float (fix (+ 0.5 (/ (- (car p) x0) u))))) pts)
        ly (mapcar '(lambda (p) (float (fix (+ 0.5 (/ (- (cadr p) y0) u))))) pts))
  (vlax-safearray-fill ax lx)
  (vlax-safearray-fill ay ly)
  (setq claves (mapcar '(lambda (a b) (+ (* a 4.1e7) b)) lx ly) lx nil ly nil gx nil rep 0)
  (foreach k (vl-sort-i claves '<)
    (setq xx (vlax-safearray-get-element ax k) yy (vlax-safearray-get-element ay k))
    (if (and gx (= xx gx) (= yy gy))
      (setq gs (+ gs (vlax-safearray-get-element az k)) gn (1+ gn) rep (1+ rep))
      (progn
        (if gx (setq lx (cons gx lx) ly (cons gy ly) lz (cons (/ gs gn) lz) lox (cons ga lox) loy (cons gb loy)))
        (setq gx xx gy yy gs (vlax-safearray-get-element az k) gn 1
              ga (vlax-safearray-get-element bx k) gb (vlax-safearray-get-element by k)))))
  (setq lx (cons gx lx) ly (cons gy ly) lz (cons (/ gs gn) lz) lox (cons ga lox) loy (cons gb loy)
        claves nil ax nil ay nil az nil bx nil by nil
        n (length lx) bnp:*n* n
        bnt:*x* (bnt:arreglo 5 n) bnt:*y* (bnt:arreglo 5 n) bnt:*z* (bnt:arreglo 5 n)
        bnp:*ox* (bnt:arreglo 5 n) bnp:*oy* (bnt:arreglo 5 n))
  (vlax-safearray-fill bnt:*x* lx)
  (vlax-safearray-fill bnt:*y* ly)
  (vlax-safearray-fill bnt:*z* lz)
  (vlax-safearray-fill bnp:*ox* lox)
  (vlax-safearray-fill bnp:*oy* loy)
  (setq lx nil ly nil lz nil lox nil loy nil)
  (list n rep (if (>= n 3) (bnt:triangular n) 0)))

;;; ---------------------------------------------------------------------
;;; Bordes
;;; ---------------------------------------------------------------------
;;; En la red cada triángulo tiene tres aristas (una por lado, en sentido
;;; horario); la arista e va del punto (bnt:gt e) al punto de la arista
;;; siguiente del mismo triángulo, y bnt:*h* dice cuál es la arista de
;;; enfrente en el triángulo vecino (-1 si no hay).

;; Arista siguiente del mismo triángulo
(defun bnp:sig (e) (if (= (rem e 3) 2) (- e 2) (1+ e)))

;; ¿La arista e es borde? (su triángulo queda y el de enfrente no, o no hay)
(defun bnp:borde-p (e vivo / o)
  (and (= (vlax-safearray-get-element vivo (/ e 3)) 1)
       (or (= (setq o (vlax-safearray-get-element bnt:*h* e)) -1)
           (= (vlax-safearray-get-element vivo (/ o 3)) 0))))

;; Bordes de la red sin los triángulos que tienen un lado mayor que lmax
;; (0 = no quita ninguno). Devuelve (lazos sueltos quedan): cada lazo es la
;; lista de puntos (índices) de un borde cerrado, con la zona con puntos a
;; su derecha (los exteriores en sentido horario, las islas al revés);
;; sueltos, cuántos puntos no quedan en ningún triángulo; quedan, cuántos
;; triángulos quedan.
(defun bnp:bordes (lmax / l2 nt vivo usado visto tt a b c quedan e cur n lazo lazos pasos k fin sueltos i)
  (setq nt bnt:*nt*
        ;; un lado igual a lmax sí queda (con margen para el redondeo)
        l2 (if (> lmax 0.0) (* (expt (/ lmax bnt:*u*) 2) (+ 1.0 1e-9)) 0.0)
        vivo (bnt:arreglo 3 (/ nt 3)) usado (bnt:arreglo 3 bnp:*n*) visto (bnt:arreglo 3 nt)
        tt 0 quedan 0)
  (while (< tt nt)
    (setq a (bnt:gt tt) b (bnt:gt (+ tt 1)) c (bnt:gt (+ tt 2)))
    (if (or (= l2 0.0) (and (<= (bnt:d2 a b) l2) (<= (bnt:d2 b c) l2) (<= (bnt:d2 c a) l2)))
      (progn
        (vlax-safearray-put-element vivo (/ tt 3) 1)
        (vlax-safearray-put-element usado a 1)
        (vlax-safearray-put-element usado b 1)
        (vlax-safearray-put-element usado c 1)
        (setq quedan (1+ quedan))))
    (setq tt (+ tt 3)))
  ;; cada borde se recorre por sus aristas: la siguiente sale del punto
  ;; donde termina la anterior; para hallarla se gira alrededor de ese
  ;; punto por los triángulos que quedan hasta salir a un borde. Así, dos
  ;; zonas que se tocan en un solo punto dan dos bordes.
  (setq e 0 lazos nil)
  (while (< e nt)
    (if (and (= (vlax-safearray-get-element visto e) 0) (bnp:borde-p e vivo))
      (progn
        (setq cur e lazo nil pasos 0 fin nil)
        (while (not fin)
          (vlax-safearray-put-element visto cur 1)
          (setq lazo (cons (bnt:gt cur) lazo)
                n (bnp:sig cur) k 0)
          (while (and (not (bnp:borde-p n vivo)) (< k nt))
            (setq n (bnp:sig (vlax-safearray-get-element bnt:*h* n)) k (1+ k)))
          (setq cur n pasos (1+ pasos))
          (if (or (= cur e) (> pasos nt)) (setq fin T)))
        (setq lazos (cons (reverse lazo) lazos))))
    (setq e (1+ e)))
  (setq i 0 sueltos 0)
  (while (< i bnp:*n*)
    (if (= (vlax-safearray-get-element usado i) 0) (setq sueltos (1+ sueltos)))
    (setq i (1+ i)))
  (list (reverse lazos) (max 0 (- sueltos bnt:*saltados*)) quedan))

;; Área con signo (positiva en contra del reloj) y perímetro de un lazo
(defun bnp:medir (lazo / s per p x1 y1 x2 y2)
  (setq s 0.0 per 0.0 p (last lazo)
        x1 (- (bnp:ox p) bnp:*x0*) y1 (- (bnp:oy p) bnp:*y0*))
  (foreach q lazo
    (setq x2 (- (bnp:ox q) bnp:*x0*) y2 (- (bnp:oy q) bnp:*y0*)
          s (+ s (- (* x1 y2) (* x2 y1)))
          per (+ per (sqrt (+ (* (- x2 x1) (- x2 x1)) (* (- y2 y1) (- y2 y1)))))
          x1 x2 y1 y2))
  (list (/ s 2.0) per))

;;; ---------------------------------------------------------------------
;;; Dibujo
;;; ---------------------------------------------------------------------
;; Crea la capa si no existe
(defun bnp:capa (nombre color)
  (if (not (tblsearch "LAYER" nombre))
    (entmake (list '(0 . "LAYER") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbLayerTableRecord")
                   (cons 2 nombre) '(70 . 0) (cons 62 color) '(6 . "Continuous")))))

;; ¿Capa apagada o congelada? (los bordes no se verían)
(defun bnp:oculta-p (nombre / r)
  (and (setq r (tblsearch "LAYER" nombre))
       (or (< (cdr (assoc 62 r)) 0) (= 1 (logand 1 (cdr (assoc 70 r)))))))

;; Polilínea cerrada por los puntos del lazo: 2D en elevación 0 (tipo 0) o
;; 3D con la Z de cada punto (tipo 1). Devuelve su nombre, o nil.
(defun bnp:polilinea (lazo capa tipo / ok)
  (if (= tipo 1)
    (progn
      (setq ok (entmake (list '(0 . "POLYLINE") '(100 . "AcDbEntity") (cons 8 capa) '(100 . "AcDb3dPolyline")
                              '(66 . 1) '(10 0.0 0.0 0.0) '(70 . 9))))
      (foreach i lazo
        (if ok
          (setq ok (entmake (list '(0 . "VERTEX") '(100 . "AcDbEntity") (cons 8 capa) '(100 . "AcDbVertex")
                                  '(100 . "AcDb3dPolylineVertex")
                                  (list 10 (bnp:ox i) (bnp:oy i) (bnt:pz i)) '(70 . 32))))))
      (if ok (setq ok (entmake (list '(0 . "SEQEND") '(100 . "AcDbEntity") (cons 8 capa))))))
    (setq ok (entmake (append (list '(0 . "LWPOLYLINE") '(100 . "AcDbEntity") (cons 8 capa)
                                    '(100 . "AcDbPolyline") (cons 90 (length lazo)) '(70 . 1) '(38 . 0.0))
                              (mapcar '(lambda (i) (list 10 (bnp:ox i) (bnp:oy i))) lazo)))))
  (if ok (entlast)))

;; Dibuja los bordes y dice qué hizo. res: lo de bnp:bordes. Devuelve los
;; nombres de las polilíneas.
(defun bnp:dibujar (res cfg lmax / tipo islas amin ce ci m nombres n-ext n-isl n-chicas n-sin
                      a-ext a-isl a-todas p-ext fallas e)
  (setq tipo (cdr (assoc "tipo" cfg)) islas (cdr (assoc "islas" cfg)) amin (cdr (assoc "area" cfg))
        ce (cdr (assoc "capa_ext" cfg)) ci (cdr (assoc "capa_isla" cfg))
        n-ext 0 n-isl 0 n-chicas 0 n-sin 0 a-ext 0.0 a-isl 0.0 a-todas 0.0 p-ext 0.0 fallas 0)
  (bnp:capa ce 1)
  (foreach lazo (car res)
    (setq m (bnp:medir lazo))
    (cond
      ((< (car m) 0.0)                                   ; exterior (horario)
       (setq n-ext (1+ n-ext) a-ext (- a-ext (car m)) p-ext (+ p-ext (cadr m)))
       ;; se dibuja en contra del reloj, como se acostumbra
       (if (setq e (bnp:polilinea (reverse lazo) ce tipo)) (setq nombres (cons e nombres)) (setq fallas (1+ fallas))))
      (T                                                 ; isla
       (setq a-todas (+ a-todas (car m)))
       (cond
         ((not islas) (setq n-sin (1+ n-sin)))
         ((< (car m) amin) (setq n-chicas (1+ n-chicas)))
         (T
          (if (= n-isl 0) (bnp:capa ci 5))
          (setq n-isl (1+ n-isl) a-isl (+ a-isl (car m)))
          (if (setq e (bnp:polilinea (reverse lazo) ci tipo)) (setq nombres (cons e nombres)) (setq fallas (1+ fallas))))))))
  (princ (strcat "\nCon lados de hasta " (bnp:txt lmax 2) " quedan " (itoa (caddr res)) " de "
                 (itoa (/ bnt:*nt* 3)) " triángulos."))
  (princ (strcat "\n  Borde exterior: " (itoa n-ext) (if (= n-ext 1) " polilínea" " polilíneas (zonas separadas)")
                 " en la capa " ce "; perímetro " (bnp:txt p-ext 2) ", área " (bnp:txt a-ext 2) "."))
  (cond
    ((not islas)
     (princ (strcat "\n  Islas: " (itoa n-sin) ", sin dibujar (casilla Dibujar las islas apagada).")))
    ((= (+ n-isl n-chicas) 0) (princ "\n  Islas: ninguna."))
    (T
     (princ (strcat "\n  Islas: " (itoa n-isl) (if (= n-isl 1) " polilínea" " polilíneas") " en la capa " ci
                    "; área " (bnp:txt a-isl 2)
                    (if (> n-chicas 0)
                      (strcat " (" (itoa n-chicas) " de área menor que " (bnp:txt amin 2) " no se dibujaron)")
                      "")
                    "."))))
  (princ (strcat "\n  Área con puntos (exterior menos islas): " (bnp:txt (- a-ext a-todas) 2) "."))
  (if (> (cadr res) 0)
    (princ (strcat "\n  " (itoa (cadr res)) " puntos quedaron fuera de los bordes (sueltos, o sólo con triángulos más largos).")))
  (if (> fallas 0)
    (princ (strcat "\n  ATENCIÓN: " (itoa fallas) " polilíneas no se pudieron dibujar.")))
  (foreach c (if (> n-isl 0) (list ce ci) (list ce))
    (if (bnp:oculta-p c)
      (princ (strcat "\n  ATENCIÓN: la capa " c " está apagada o congelada: los bordes no se ven."))))
  nombres)

(defun bnp:borrar (nombres) (foreach e nombres (entdel e)))

;;; ---------------------------------------------------------------------
;;; Cuadro de diálogo
;;; ---------------------------------------------------------------------
(defun bnp:dcl-escribir (/ ruta f)
  (setq ruta (vl-filename-mktemp "bnp" nil ".dcl") f (open ruta "w"))
  (foreach l (list
               "bnp_bordes : dialog { label = \"Bordes de nube de puntos (BNP)\";"
               "  : boxed_column { label = \"Puntos\";"
               "    : text { key = \"t_puntos\"; width = 78; }"
               "    : text { key = \"t_lados\"; width = 78; } }"
               "  : boxed_column { label = \"Triangulos que se quitan (como Civil 3D)\";"
               "    : row { : edit_box { key = \"eb_lado\"; label = \"Longitud maxima de lado:\"; edit_width = 12; }"
               "            : button { key = \"b_sugerida\"; label = \"Usar la sugerida\"; } }"
               "    : text { key = \"t_sugerida\"; width = 78; } }"
               "  : boxed_column { label = \"Bordes\";"
               "    : toggle { key = \"tg_islas\"; label = \"Dibujar las islas (bordes interiores)\"; }"
               "    : edit_box { key = \"eb_area\"; label = \"No dibujar islas de area menor que:\"; edit_width = 12; }"
               "    : popup_list { key = \"pl_tipo\"; label = \"Polilineas:\"; width = 48; }"
               "    : edit_box { key = \"eb_capa_ext\"; label = \"Capa del borde exterior:\"; edit_width = 28; }"
               "    : edit_box { key = \"eb_capa_isla\"; label = \"Capa de las islas:\"; edit_width = 28; } }"
               "  errtile;"
               "  ok_cancel; }")
    (write-line l f))
  (close f)
  ruta)

;; Botón Aceptar: revisa lo escrito; si está bien lo deja en bnp:*leido*
(defun bnp:aceptar (/ lado islas area ce ci r)
  (setq lado (bnp:num (get_tile "eb_lado"))
        islas (= (get_tile "tg_islas") "1")
        area (bnp:num (get_tile "eb_area"))
        ce (vl-string-trim " " (get_tile "eb_capa_ext"))
        ci (vl-string-trim " " (get_tile "eb_capa_isla")))
  (if (not islas) (setq area (if (and area (>= area 0.0)) area 0.0)))
  (cond
    ((or (null lado) (< lado 0.0))
     (set_tile "error" "Longitud maxima de lado: escriba un numero (0 = no quitar ninguno).")
     (mode_tile "eb_lado" 2))
    ((or (null area) (< area 0.0))
     (set_tile "error" "Islas de area menor que: escriba un numero (0 = dibujarlas todas).")
     (mode_tile "eb_area" 2))
    ((not (snvalid ce))
     (set_tile "error" "Capa del borde exterior: el nombre no es valido.")
     (mode_tile "eb_capa_ext" 2))
    ((and islas (not (snvalid ci)))
     (set_tile "error" "Capa de las islas: el nombre no es valido.")
     (mode_tile "eb_capa_isla" 2))
    ((and (setq r (tblsearch "LAYER" ce)) (= 4 (logand 4 (cdr (assoc 70 r)))))
     (set_tile "error" (strcat "La capa " ce " esta bloqueada: desbloqueela o escriba otra."))
     (mode_tile "eb_capa_ext" 2))
    ((and islas (setq r (tblsearch "LAYER" ci)) (= 4 (logand 4 (cdr (assoc 70 r)))))
     (set_tile "error" (strcat "La capa " ci " esta bloqueada: desbloqueela o escriba otra."))
     (mode_tile "eb_capa_isla" 2))
    (T
     (setq bnp:*leido* (list (cons "lado" lado) (cons "islas" islas) (cons "area" area)
                             (cons "tipo" (atoi (get_tile "pl_tipo"))) (cons "capa_ext" ce)
                             (cons "capa_isla" (if (snvalid ci) ci (cdr (assoc "MEMO_BNP_CAPA_ISLA" bnp:*omision*))))))
     (done_dialog 1))))

;; Abre el cuadro con los valores de cfg. info: (texto-puntos texto-lados
;; texto-sugerida sugerida). Devuelve los valores nuevos, o nil (Cancelar).
(defun bnp:cuadro (cfg info)
  (if (null bnp:*dclid*)
    (setq bnp:*dcl* (bnp:dcl-escribir) bnp:*dclid* (load_dialog bnp:*dcl*)))
  (cond
    ((or (< bnp:*dclid* 0) (not (new_dialog "bnp_bordes" bnp:*dclid*)))
     (alert "No se pudo abrir el cuadro de BNP.")
     nil)
    (T
     (set_tile "t_puntos" (car info))
     (set_tile "t_lados" (cadr info))
     (set_tile "t_sugerida" (caddr info))
     (setq bnp:*sugerida* (cadddr info) bnp:*leido* nil)
     (set_tile "eb_lado" (bnp:txt (cdr (assoc "lado" cfg)) 3))
     (set_tile "tg_islas" (if (cdr (assoc "islas" cfg)) "1" "0"))
     (set_tile "eb_area" (bnp:txt (cdr (assoc "area" cfg)) 3))
     (start_list "pl_tipo")
     (add_list "2D, en elevacion 0")
     (add_list "3D, con la Z de cada punto")
     (end_list)
     (set_tile "pl_tipo" (itoa (cdr (assoc "tipo" cfg))))
     (set_tile "eb_capa_ext" (cdr (assoc "capa_ext" cfg)))
     (set_tile "eb_capa_isla" (cdr (assoc "capa_isla" cfg)))
     (mode_tile "eb_area" (if (cdr (assoc "islas" cfg)) 0 1))
     (mode_tile "eb_capa_isla" (if (cdr (assoc "islas" cfg)) 0 1))
     (action_tile "b_sugerida" "(set_tile \"eb_lado\" (bnp:txt bnp:*sugerida* 3)) (set_tile \"error\" \"\")")
     (action_tile "tg_islas" "(mode_tile \"eb_area\" (if (= (get_tile \"tg_islas\") \"1\") 0 1)) (mode_tile \"eb_capa_isla\" (if (= (get_tile \"tg_islas\") \"1\") 0 1))")
     (action_tile "accept" "(bnp:aceptar)")
     (action_tile "cancel" "(done_dialog 0)")
     (if (= (start_dialog) 1) bnp:*leido*))))

;; Ajustes del cuadro: los de la vez anterior (salvo la longitud, que es la
;; sugerida para estos puntos)
(defun bnp:cfg-inicial (sug / tipo area)
  (setq tipo (atoi (bnp:ajuste "MEMO_BNP_TIPO")) area (bnp:num (bnp:ajuste "MEMO_BNP_AREA_MIN")))
  (list (cons "lado" sug)
        (cons "islas" (/= (bnp:ajuste "MEMO_BNP_ISLAS") "0"))
        (cons "area" (if (and area (>= area 0.0)) area 0.0))
        (cons "tipo" (if (member tipo '(0 1)) tipo 0))
        (cons "capa_ext" (if (snvalid (bnp:ajuste "MEMO_BNP_CAPA_EXT")) (bnp:ajuste "MEMO_BNP_CAPA_EXT")
                           (cdr (assoc "MEMO_BNP_CAPA_EXT" bnp:*omision*))))
        (cons "capa_isla" (if (snvalid (bnp:ajuste "MEMO_BNP_CAPA_ISLA")) (bnp:ajuste "MEMO_BNP_CAPA_ISLA")
                            (cdr (assoc "MEMO_BNP_CAPA_ISLA" bnp:*omision*))))))

(defun bnp:guardar-cfg (cfg)
  (bnp:recordar "MEMO_BNP_ISLAS" (if (cdr (assoc "islas" cfg)) "1" "0"))
  (bnp:recordar "MEMO_BNP_AREA_MIN" (bnp:txt (cdr (assoc "area" cfg)) 3))
  (bnp:recordar "MEMO_BNP_TIPO" (itoa (cdr (assoc "tipo" cfg))))
  (bnp:recordar "MEMO_BNP_CAPA_EXT" (cdr (assoc "capa_ext" cfg)))
  (bnp:recordar "MEMO_BNP_CAPA_ISLA" (cdr (assoc "capa_isla" cfg))))

;; Suelta el cuadro y la memoria de la red
(defun bnp:terminar ()
  (if bnp:*dclid* (unload_dialog bnp:*dclid*))
  (if bnp:*dcl* (vl-file-delete bnp:*dcl*))
  (setq bnp:*dcl* nil bnp:*dclid* nil bnp:*ox* nil bnp:*oy* nil bnp:*n* 0
        bnt:*x* nil bnt:*y* nil bnt:*z* nil bnt:*t* nil bnt:*h* nil bnt:*nt* 0))

;;; ---------------------------------------------------------------------
;;; Comando
;;; ---------------------------------------------------------------------
(defun c:BNP (/ *error* doc dimzin pts prep lados sug cfg info r res nombres fin resp)
  (defun *error* (m)
    (if nombres (bnp:borrar nombres))
    (bnp:terminar)
    (if dimzin (setvar "DIMZIN" dimzin))
    (if doc (vl-catch-all-apply 'vla-EndUndoMark (list doc)))
    (if (and m (not (wcmatch (strcase m) "*CANCEL*,*QUIT*,*EXIT*,*ABORT*")))
      (princ (strcat "\nBNP: " m)))
    (princ))
  (setq doc (vla-get-ActiveDocument (vlax-get-acad-object))
        dimzin (getvar "DIMZIN"))
  (setvar "DIMZIN" 0)
  (vla-StartUndoMark doc)
  (setq pts (bnp:leer))
  (cond
    ((< (length pts) 3)
     (princ (strcat "\nSe necesitan al menos 3 puntos (POINT); hay " (itoa (length pts)) ".")))
    (T
     (princ (strcat "\nTriangulando " (itoa (length pts)) " puntos..."))
     (setq prep (bnp:preparar pts) pts nil)
     (cond
       ((= (caddr prep) 0)
        (princ "\nLos puntos están todos en una línea (o en el mismo lugar): no forman triángulos."))
       (T
        (setq lados (bnt:lados)
              sug (bnp:redondear (* 3.0 (car lados)))
              info (list (strcat (itoa (car prep)) " puntos distintos y " (itoa (caddr prep)) " triangulos"
                                 (if (> (cadr prep) 0)
                                   (strcat " (" (itoa (cadr prep)) (if (= (cadr prep) 1) " repetido" " repetidos")
                                           " en la misma X,Y)")
                                   ""))
                         (strcat "Lado tipico de los triangulos: " (bnp:txt (car lados) 3)
                                 "; el mas largo: " (bnp:txt (cadr lados) 3))
                         (strcat "Sugerida: " (bnp:txt sug 3) " (3 veces el lado tipico). Con 0 no se quita ninguno.")
                         sug)
              cfg (bnp:cfg-inicial sug))
        (princ (strcat "\r  " (itoa (car prep)) " puntos distintos y " (itoa (caddr prep)) " triángulos"
                       (if (> (cadr prep) 0)
                         (strcat " (" (itoa (cadr prep)) (if (= (cadr prep) 1) " repetido" " repetidos")
                                 " en la misma X,Y)")
                         "")
                       "."))
        (if (> bnt:*saltados* 0)
          (princ (strcat "\n  " (itoa bnt:*saltados*) " puntos casi encimados de otro: no se usan.")))
        (princ (strcat "\n  Lado típico de los triángulos: " (bnp:txt (car lados) 3)
                       "; el más largo: " (bnp:txt (cadr lados) 3) "."))
        (while (not fin)
          (setq r (bnp:cuadro cfg info))
          (cond
            ((null r) (setq fin T) (princ "\nBNP cancelado: no se dibujó nada."))
            (T
             (setq cfg r res (bnp:bordes (cdr (assoc "lado" cfg))))
             (cond
               ((null (car res))
                (alert (strcat "Con una longitud máxima de " (bnp:txt (cdr (assoc "lado" cfg)) 3)
                               " no queda ningún triángulo.\nEscriba una mayor; la sugerida es "
                               (bnp:txt sug 3) ".")))
               (T
                (setq nombres (bnp:dibujar res cfg (cdr (assoc "lado" cfg))))
                (initget "Si Cambiar Quitar")
                (setq resp (getkword "\n¿Están bien los bordes? [Si/Cambiar/Quitar] <Si>: "))
                (cond
                  ((= resp "Cambiar")
                   (bnp:borrar nombres)
                   (setq nombres nil))
                  ((= resp "Quitar")
                   (bnp:borrar nombres)
                   (setq nombres nil fin T)
                   (princ "\nBordes quitados."))
                  (T
                   (bnp:guardar-cfg cfg)
                   (setq nombres nil fin T)
                   (princ "\nListo. U deshace los bordes."))))))))))))
  (bnp:terminar)
  (setvar "DIMZIN" dimzin)
  (vla-EndUndoMark doc)
  (princ))

(defun c:BORDESNUBE () (c:BNP))

;;; >>> RED DE TRIÁNGULOS (copia de fuente/MEMO_MallaTIN.lsp con el prefijo bnt:;
;;;     la escribe herramientas/copiar_tin.py: no la edite aquí)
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

(setq bnt:*x* nil
      bnt:*y* nil
      bnt:*z* nil
      bnt:*u* 1.0
      bnt:*t* nil
      bnt:*h* nil
      bnt:*nt* 0
      bnt:*hprev* nil
      bnt:*hnext* nil
      bnt:*htri* nil
      bnt:*hhash* nil
      bnt:*nh* 1
      bnt:*cx* 0.0
      bnt:*cy* 0.0
      bnt:*inicio* 0
      bnt:*saltados* 0)

;; tipo: 3 = entero largo (vbLong), 5 = real (vbDouble)
(defun bnt:arreglo (tipo n) (vlax-make-safearray tipo (cons 0 (max 0 (1- n)))))

(defun bnt:lista (n v / r) (repeat n (setq r (cons v r))) r)

(defun bnt:px (i) (vlax-safearray-get-element bnt:*x* i))

(defun bnt:py (i) (vlax-safearray-get-element bnt:*y* i))

(defun bnt:pz (i) (vlax-safearray-get-element bnt:*z* i))

(defun bnt:gt (i) (vlax-safearray-get-element bnt:*t* i))

(defun bnt:gh (a i) (vlax-safearray-get-element a i))

(defun bnt:sh (a i v) (vlax-safearray-put-element a i v))

;; (ay-cy)(bx-cx) - (ax-cx)(by-cy): negativo si a b c van contra reloj.
;; Con coordenadas enteras menores de 4e7 el resultado es exacto.
(defun bnt:orient (ax ay bx by cx cy)
  (- (* (- ay cy) (- bx cx)) (* (- ax cx) (- by cy))))

;; Orientación de (qx qy) con los puntos a y b (lo de arriba, con a y b por
;; su número; es lo que más se repite, por eso lee los arreglos directo)
(defun bnt:orient-i (qx qy a b / bx by)
  (setq bx (vlax-safearray-get-element bnt:*x* b) by (vlax-safearray-get-element bnt:*y* b))
  (- (* (- qy by) (- (vlax-safearray-get-element bnt:*x* a) bx))
     (* (- qx bx) (- (vlax-safearray-get-element bnt:*y* a) by))))

;; T si el punto m está claramente dentro del círculo del triángulo i j k
;; (horario). Casi sobre el círculo (cuatro puntos concíclicos, como en una
;; cuadrícula) cuenta como fuera: esa arista no se voltea.
(defun bnt:ilegal (i j k m / x y px py dx dy ex ey fx fy ap bp cp)
  (setq x bnt:*x* y bnt:*y*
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
(defun bnt:circulo (ax ay bx by cx cy / dx dy ex ey bl cl d u w)
  (setq dx (- bx ax) dy (- by ay) ex (- cx ax) ey (- cy ay)
        d (- (* dx ey) (* dy ex)))
  (if (/= d 0.0)
    (progn
      (setq bl (+ (* dx dx) (* dy dy)) cl (+ (* ex ex) (* ey ey))
            d (/ 0.5 d)
            u (* (- (* ey bl) (* dy cl)) d)
            w (* (- (* dx cl) (* ex bl)) d))
      (list (+ (* u u) (* w w)) (+ ax u) (+ ay w)))))

(defun bnt:d2 (a b / dx dy)
  (setq dx (- (bnt:px a) (bnt:px b)) dy (- (bnt:py a) (bnt:py b)))
  (+ (* dx dx) (* dy dy)))

;; Índice del punto más cerca de (x0 y0) sin contar "salvo"
(defun bnt:mas-cerca (n x0 y0 salvo / i d dmin r dx dy)
  (setq i 0 dmin nil r nil)
  (while (< i n)
    (if (/= i salvo)
      (progn
        (setq dx (- (bnt:px i) x0) dy (- (bnt:py i) y0) d (+ (* dx dx) (* dy dy)))
        (if (and (or (null dmin) (< d dmin)) (or (< salvo 0) (> d 0.0)))
          (setq dmin d r i))))
    (setq i (1+ i)))
  r)

;; Ángulo aproximado desde el centro, para buscar en el casco
(defun bnt:clave (px py / dx dy s p)
  (setq dx (- px bnt:*cx*) dy (- py bnt:*cy*) s (+ (abs dx) (abs dy))
        p (if (> s 0.0) (/ dx s) 0.0))
  (rem (fix (* (/ (if (> dy 0.0) (- 3.0 p) (+ 1.0 p)) 4.0) bnt:*nh*)) bnt:*nh*))

(defun bnt:unir (a b)
  (bnt:sh bnt:*h* a b)
  (if (/= b -1) (bnt:sh bnt:*h* b a)))

(defun bnt:agregar (i0 i1 i2 a b c / tt)
  (setq tt bnt:*nt*)
  (bnt:sh bnt:*t* tt i0)
  (bnt:sh bnt:*t* (+ tt 1) i1)
  (bnt:sh bnt:*t* (+ tt 2) i2)
  (bnt:unir tt a)
  (bnt:unir (+ tt 1) b)
  (bnt:unir (+ tt 2) c)
  (setq bnt:*nt* (+ tt 3))
  tt)

;; Arista volteada del otro lado del casco (raro): corrige la referencia
(defun bnt:arreglar-casco (bl a / e fin)
  (setq e bnt:*inicio* fin nil)
  (while (not fin)
    (if (= (bnt:gh bnt:*htri* e) bl)
      (progn (bnt:sh bnt:*htri* e a) (setq fin T))
      (progn
        (setq e (bnt:gh bnt:*hprev* e))
        (if (= e bnt:*inicio*) (setq fin T))))))

;; Voltea aristas hasta que cumplan Delaunay (pila en lugar de recursión)
(defun bnt:legalizar (a / tr he pila b a0 ar al b0 bl p0 p1 hbl fin)
  (setq fin nil ar 0 tr bnt:*t* he bnt:*h*)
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
        (if (bnt:ilegal p0 (vlax-safearray-get-element tr a) (vlax-safearray-get-element tr al) p1)
          (progn
            (vlax-safearray-put-element tr a p1)
            (vlax-safearray-put-element tr b p0)
            (setq hbl (vlax-safearray-get-element he bl))
            (if (= hbl -1) (bnt:arreglar-casco bl a))
            (bnt:unir a hbl)
            (bnt:unir b (vlax-safearray-get-element he ar))
            (bnt:unir ar bl)
            (setq pila (cons (+ b0 (rem (+ b 1) 3)) pila)))
          (if pila (setq a (car pila) pila (cdr pila)) (setq fin T))))))
  ar)

;; Agrega el punto i (afuera del casco actual) con sus triángulos
(defun bnt:insertar (i px py / start e q tt nn j key fin)
  (setq key (bnt:clave px py) j 0 fin nil)
  (while (and (not fin) (< j bnt:*nh*))
    (setq start (bnt:gh bnt:*hhash* (rem (+ key j) bnt:*nh*)))
    (if (and (/= start -1) (/= start (bnt:gh bnt:*hnext* start)))
      (setq fin T)
      (setq j (1+ j))))
  (if (not fin) (setq start bnt:*inicio*))
  (setq start (bnt:gh bnt:*hprev* start) e start fin nil)
  ;; primera arista del casco que el punto ve
  (while (not fin)
    (setq q (bnt:gh bnt:*hnext* e))
    (if (>= (bnt:orient-i px py e q) 0.0)
      (progn
        (setq e q)
        (if (= e start) (setq e -1 fin T)))
      (setq fin T)))
  (if (/= e -1)
    (progn
      (setq tt (bnt:agregar e i (bnt:gh bnt:*hnext* e) -1 -1 (bnt:gh bnt:*htri* e)))
      (bnt:sh bnt:*htri* i (bnt:legalizar (+ tt 2)))
      (bnt:sh bnt:*htri* e tt)
      ;; hacia adelante por el casco
      (setq nn (bnt:gh bnt:*hnext* e) fin nil)
      (while (not fin)
        (setq q (bnt:gh bnt:*hnext* nn))
        (if (< (bnt:orient-i px py nn q) 0.0)
          (progn
            (setq tt (bnt:agregar nn i q (bnt:gh bnt:*htri* i) -1 (bnt:gh bnt:*htri* nn)))
            (bnt:sh bnt:*htri* i (bnt:legalizar (+ tt 2)))
            (bnt:sh bnt:*hnext* nn nn)
            (setq nn q))
          (setq fin T)))
      ;; hacia atrás
      (if (= e start)
        (progn
          (setq fin nil)
          (while (not fin)
            (setq q (bnt:gh bnt:*hprev* e))
            (if (< (bnt:orient-i px py q e) 0.0)
              (progn
                (setq tt (bnt:agregar q i e -1 (bnt:gh bnt:*htri* e) (bnt:gh bnt:*htri* q)))
                (bnt:legalizar (+ tt 2))
                (bnt:sh bnt:*htri* q tt)
                (bnt:sh bnt:*hnext* e e)
                (setq e q))
              (setq fin T)))))
      ;; casco nuevo
      (setq bnt:*inicio* e)
      (bnt:sh bnt:*hprev* i e)
      (bnt:sh bnt:*hnext* e i)
      (bnt:sh bnt:*hprev* nn i)
      (bnt:sh bnt:*hnext* i nn)
      (bnt:sh bnt:*hhash* (bnt:clave px py) i)
      (bnt:sh bnt:*hhash* (bnt:clave (bnt:px e) (bnt:py e)) e))
    (setq bnt:*saltados* (1+ bnt:*saltados*))))

;; Triangula los n puntos de bnt:*x* bnt:*y*. Devuelve cuántos triángulos
;; hizo (0 si los puntos están alineados).
(defun bnt:triangular (n / i i0 i1 i2 ax ay bx by cxx cyy xmn ymn xmx ymx dmin c k
                         px py xp yp dists ids)
  (setq bnt:*nt* 0 bnt:*saltados* 0
        bnt:*t* (bnt:arreglo 3 (* 3 (max 1 (- (* 2 n) 5))))
        bnt:*h* (bnt:arreglo 3 (* 3 (max 1 (- (* 2 n) 5)))))
  (if (>= n 3)
    (progn
      (setq i 0 xmn 1e99 ymn 1e99 xmx -1e99 ymx -1e99)
      (while (< i n)
        (setq px (bnt:px i) py (bnt:py i)
              xmn (min xmn px) xmx (max xmx px) ymn (min ymn py) ymx (max ymx py) i (1+ i)))
      (setq cxx (/ (+ xmn xmx) 2.0) cyy (/ (+ ymn ymx) 2.0)
            ;; semilla: el punto más cerca del centro, el más cerca de él...
            i0 (bnt:mas-cerca n cxx cyy -1) ax (bnt:px i0) ay (bnt:py i0)
            i1 (bnt:mas-cerca n ax ay i0) bx (bnt:px i1) by (bnt:py i1)
            ;; ... y el que forma con ellos el círculo más chico
            i 0 dmin nil i2 nil)
      (while (< i n)
        (if (and (/= i i0) (/= i i1)
                 (setq c (bnt:circulo ax ay bx by (bnt:px i) (bnt:py i)))
                 (or (null dmin) (< (car c) dmin)))
          (setq dmin (car c) i2 i))
        (setq i (1+ i)))
      (if i2
        (progn
          (if (< (bnt:orient ax ay bx by (bnt:px i2) (bnt:py i2)) 0.0)
            (setq k i1 i1 i2 i2 k bx (bnt:px i1) by (bnt:py i1)))
          (setq c (bnt:circulo ax ay bx by (bnt:px i2) (bnt:py i2))
                bnt:*cx* (cadr c) bnt:*cy* (caddr c)
                i 0 dists nil)
          ;; los demás, por distancia al centro de ese círculo
          (while (< i n)
            (setq px (- (bnt:px i) bnt:*cx*) py (- (bnt:py i) bnt:*cy*)
                  dists (cons (+ (* px px) (* py py)) dists) i (1+ i)))
          (setq ids (vl-sort-i (reverse dists) '<) dists nil
                bnt:*nh* (max 1 (fix (+ 0.999999 (sqrt n))))
                bnt:*hprev* (bnt:arreglo 3 n)
                bnt:*hnext* (bnt:arreglo 3 n)
                bnt:*htri* (bnt:arreglo 3 n)
                bnt:*hhash* (bnt:arreglo 3 bnt:*nh*)
                bnt:*inicio* i0)
          (vlax-safearray-fill bnt:*hhash* (bnt:lista bnt:*nh* -1))
          (bnt:sh bnt:*hnext* i0 i1) (bnt:sh bnt:*hprev* i2 i1)
          (bnt:sh bnt:*hnext* i1 i2) (bnt:sh bnt:*hprev* i0 i2)
          (bnt:sh bnt:*hnext* i2 i0) (bnt:sh bnt:*hprev* i1 i0)
          (bnt:sh bnt:*htri* i0 0) (bnt:sh bnt:*htri* i1 1) (bnt:sh bnt:*htri* i2 2)
          (bnt:sh bnt:*hhash* (bnt:clave ax ay) i0)
          (bnt:sh bnt:*hhash* (bnt:clave bx by) i1)
          (bnt:sh bnt:*hhash* (bnt:clave (bnt:px i2) (bnt:py i2)) i2)
          (bnt:agregar i0 i1 i2 -1 -1 -1)
          (setq k 0 xp nil yp nil)
          (foreach i ids
            (setq px (bnt:px i) py (bnt:py i))
            (if (and (not (and xp (= px xp) (= py yp)))
                     (progn (setq xp px yp py) T)
                     (/= i i0) (/= i i1) (/= i i2))
              (bnt:insertar i px py))
            (if (= (rem (setq k (1+ k)) 5000) 0)
              (princ (strcat "\r  Triangulando: " (itoa k) " de " (itoa n) " puntos..."))))
          (setq bnt:*hprev* nil bnt:*hnext* nil bnt:*htri* nil bnt:*hhash* nil)))))
  (/ bnt:*nt* 3))

;; Lado típico (mediana de una muestra) y más largo de la red, en unidades
;; del dibujo
(defun bnt:lados (/ tt paso a b c l1 l2 l3 mayor muestra)
  (setq tt 0 mayor 0.0 muestra nil paso (* 3 (max 1 (/ bnt:*nt* 1200))))
  (while (< tt bnt:*nt*)
    (setq a (bnt:gt tt) b (bnt:gt (+ tt 1)) c (bnt:gt (+ tt 2))
          l1 (bnt:d2 a b) l2 (bnt:d2 b c) l3 (bnt:d2 c a)
          mayor (max mayor l1 l2 l3))
    (if (= (rem tt paso) 0) (setq muestra (cons l1 (cons l2 (cons l3 muestra)))))
    (setq tt (+ tt 3)))
  (list (* bnt:*u* (sqrt (nth (nth (/ (length muestra) 2) (vl-sort-i muestra '<)) muestra)))
        (* bnt:*u* (sqrt mayor))))

;;; <<< FIN DE LA RED DE TRIÁNGULOS

(princ "\nBNP_BordesNube cargado: BNP (o BORDESNUBE) dibuja el borde exterior y las islas de una nube de puntos.")
(princ)

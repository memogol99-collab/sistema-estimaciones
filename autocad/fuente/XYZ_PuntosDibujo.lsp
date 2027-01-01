;;; ============================================================================
;;; MemoPRO 3.2.11 - PROCESAR TAMBIEN PUNTOS DEL DIBUJO (no solo archivos)
;;;
;;; En el cuadro Procesar (PZ, o el boton "Procesar Z" de XYZ) la "Fuente de
;;; datos" puede ser "Puntos del dibujo": Invertir Z, Offset constante Z,
;;; Ajustar Z por rangos, Eliminar rango Z y Analizar Z minima / maxima se
;;; aplican a los POINT seleccionados en pantalla.
;;;  - La regla es la MISMA que con archivos (xyz:transform): rangos
;;;    [min,max), el ultimo incluye su maximo, sin superposiciones; cada punto
;;;    se ajusta UNA sola vez segun su Z original.
;;;  - Solo cambia la Z de cada POINT: X, Y, capa y propiedades se conservan.
;;;  - Capas bloqueadas: sus puntos no se tocan (se informan).
;;;  - Todo queda en un solo paso de deshacer (U). Si algo falla a medias se
;;;    restauran los puntos ya cambiados.
;;;  - Vista previa: cuenta los puntos que cambian (por rango) sin modificar.
;;;  - Lotes de XYZ-Tools: se marcan como editados (revisar etiquetas, clases
;;;    y leyenda), igual que con IZ / OZ.
;;; ============================================================================
(setq xyz:draw-sources '("Archivo XYZ / TXT / CSV" "Puntos del dibujo (POINT seleccionados)"))
(setq xyz:draw-ops '("Invertir Z" "Offset constante Z" "Ajustar Z por rangos" "Eliminar rango Z"
                     "Unir archivos XYZ" "Analizar Z minima / maxima"))
(setq xyz:draw-tags '("INVERTIR_Z" "OFFSET_Z" "RANGOS_Z" "ELIMINAR_RANGO_Z" "" ""))
(setq xyz:draw-file-keys '("file" "pick_input" "sep" "decimal" "cx" "cy" "cz" "skip" "badrows"
  "files" "add_file" "remove_file" "duplicates" "tol" "suffix" "outdec" "output" "pick_output" "import_after"))
(setq *xyz:draw-sel* nil)

;;; Cuadro: con Puntos del dibujo se apagan lectura, union y salida de archivo.
(defun xyz:process-state (/ draw key)
  (setq draw (= (get_tile "source") "1"))
  (foreach key xyz:draw-file-keys (mode_tile key (if draw 1 0)))
  (mode_tile "pick_points" (if draw 0 1))
  (set_tile "points_status"
    (cond ((not draw) "")
          (*xyz:draw-sel* (strcat (itoa (sslength *xyz:draw-sel*)) " puntos seleccionados"))
          (T "Al ejecutar se piden los puntos"))))

;;; Seleccion en pantalla, siempre FUERA del cuadro. Queda para Vista previa y
;;; Ejecutar (no se vuelve a pedir).
(defun xyz:draw-select (/ ss)
  (princ "\nSeleccione los puntos (POINT) a procesar: ")
  (setq ss (ssget '((0 . "POINT"))) *xyz:draw-sel* ss)
  (princ (if ss (strcat "\n" (itoa (sslength ss)) " puntos seleccionados.") "\nNo se seleccionaron puntos."))
  ss)

;;; Validacion con Puntos del dibujo: solo lo que usa la operacion elegida.
(defun xyz:validate-draw (cfg / mode value key)
  (setq mode (atoi (xyzt:get "operation" cfg)))
  (if (= mode 4)
    (xyzt:fail "Unir archivos XYZ trabaja con archivos: elija Fuente de datos Archivo. Para pasar puntos del dibujo a un archivo use Exportar."))
  (if (= mode 1)
    (progn
      (setq value (xyzt:setting-number (xyzt:get "amount" cfg)))
      (if (or (null value) (> (abs value) 1e10)) (xyzt:fail "Offset Z: escriba un numero (por ejemplo -0.50)."))
      (setq cfg (xyzt:put 'p-amount value cfg))))
  (if (= mode 2) (setq cfg (xyzt:put 'p-ranges (xyz:parse-ranges (xyzt:get "ranges" cfg)) cfg)))
  (if (= mode 3)
    (progn
      (foreach key '("remove_min" "remove_max")
        (setq value (xyzt:setting-number (xyzt:get key cfg)))
        (if (or (null value) (> (abs value) 1e10))
          (xyzt:fail "Eliminar rango Z: escriba Eliminar desde Z y Hasta Z como numeros."))
        (setq cfg (xyzt:put (if (= key "remove_min") 'p-remove_min 'p-remove_max) value cfg)))
      (if (> (xyzt:get 'p-remove_min cfg) (xyzt:get 'p-remove_max cfg))
        (xyzt:fail "Limites del rango a eliminar invertidos."))))
  (xyzt:put 'draw T cfg))

;;; Rango de un punto: mismo criterio que xyz:transform ([min,max); el ultimo
;;; incluye su maximo). Devuelve la posicion del rango o nil.
(defun xyz:range-of (z ranges / i k entry lastentry)
  (setq i 0 k nil lastentry (last ranges))
  (foreach entry ranges
    (if (and (null k) (>= z (car entry))
             (or (< z (cadr entry)) (and (equal entry lastentry) (<= z (cadr entry)))))
      (setq k i))
    (setq i (1+ i)))
  k)
(defun xyz:draw-locked (layer / rec)
  (setq rec (tblsearch "LAYER" layer))
  (and rec (= 4 (logand 4 (cdr (assoc 70 rec))))))
(defun xyz:draw-lot (xd / app)
  (setq app (cadr xd))
  (if (equal (car app) "IXYZ7") (cdr (assoc 1000 (cdr app)))))

;;; Recorre la seleccion. Con commit = nil solo cuenta (vista previa); con T
;;; cambia la Z de cada POINT (o lo borra en Eliminar rango Z) y anota en
;;; *xyz:screen-log* como restaurarlo.
(defun xyz:draw-plan (cfg ss commit / mode amount ranges lo hi n i en ed xd p z value k lay locks lot
                       total locked omitted same changed removed counts samples before after lots)
  (setq mode (atoi (xyzt:get "operation" cfg))
        amount (cond ((xyzt:get 'p-amount cfg)) (T 0.0))
        ranges (xyzt:get 'p-ranges cfg)
        lo (cond ((xyzt:get 'p-remove_min cfg)) (T 0.0))
        hi (cond ((xyzt:get 'p-remove_max cfg)) (T 0.0))
        n (if ss (sslength ss) 0) i 0 locks nil lots nil samples nil
        total 0 locked 0 omitted 0 same 0 changed 0 removed 0
        counts (mapcar '(lambda (r) 0) ranges)
        before (xyzt:empty-stat) after (xyzt:empty-stat))
  (while (< i n)
    (setq en (ssname ss (float i)) i (1+ i)
          ed (if en (entget en '("IXYZ7"))) xd (assoc -3 ed) p (cdr (assoc 10 ed)))
    (if xd (setq ed (vl-remove xd ed)))
    (cond
      ((or (/= (cdr (assoc 0 ed)) "POINT") (/= (length p) 3) (not (numberp (caddr p))))
        (setq omitted (1+ omitted)))
      ((and (/= mode 5)
            (progn
              (setq lay (strcase (cdr (assoc 8 ed))))
              (if (not (assoc lay locks)) (setq locks (cons (cons lay (xyz:draw-locked lay)) locks)))
              (cdr (assoc lay locks))))
        (setq locked (1+ locked)))
      (T
        (setq total (1+ total) z (caddr p) before (xyzt:stat-add before p)
              value (xyz:transform z mode amount ranges lo hi))
        (if (and (= mode 2) (setq k (xyz:range-of z ranges)))
          (setq counts (xyz:replace-index counts k (1+ (nth k counts)))))
        (cond
          ((null value)
            (if commit
              (progn
                (if (not (entdel en)) (xyzt:fail "No se pudo borrar un punto. Se restauran los cambios."))
                (setq *xyz:screen-log* (cons (list "DEL" en) *xyz:screen-log*))))
            (setq removed (1+ removed)))
          ((= value z) (setq same (1+ same) after (xyzt:stat-add after p)))
          (T
            (if commit
              (progn
                (if (not (entmod (subst (cons 10 (list (car p) (cadr p) value)) (assoc 10 ed) ed)))
                  (xyzt:fail "No se pudo cambiar un punto. Se restauran los cambios."))
                (setq *xyz:screen-log* (cons (list "Z" en z) *xyz:screen-log*))))
            (setq changed (1+ changed) after (xyzt:stat-add after (list (car p) (cadr p) value)))))
        (if (or (null value) (/= value z))
          (progn
            (if (< (length samples) 6) (setq samples (cons (list z value) samples)))
            (if (and (setq lot (xyz:draw-lot xd)) (not (member lot lots))) (setq lots (cons lot lots)))))))
    (if (= 0 (rem i 10000)) (princ (strcat "\rXYZ-Tools: " (itoa i) " de " (itoa n) " puntos..."))))
  (list (cons 'selected n) (cons 'total total) (cons 'locked locked) (cons 'omitted omitted)
        (cons 'same same) (cons 'changed changed) (cons 'removed removed) (cons 'counts counts)
        (cons 'samples (reverse samples)) (cons 'before before) (cons 'after after)
        (cons 'lots lots) (cons 'applied commit)))

;;; Deshace lo anotado: "Z" (Z original de un POINT), "DEL" (el punto borrado
;;; vuelve) y "ENTMOD" (historial de un lote). Devuelve cuantos fallaron.
(defun xyz:draw-restore (changes / change ed res failed)
  (setq failed 0)
  (foreach change changes
    (setq res
      (cond
        ((= (car change) "DEL") (vl-catch-all-apply 'entdel (list (cadr change))))
        ((= (car change) "Z")
          (if (setq ed (entget (cadr change)))
            (vl-catch-all-apply 'entmod
              (list (subst (cons 10 (list (cadr (assoc 10 ed)) (caddr (assoc 10 ed)) (caddr change)))
                           (assoc 10 ed) ed)))))
        (T (vl-catch-all-apply 'entmod (list (caddr change))))))
    (if (or (null res) (vl-catch-all-error-p res)) (setq failed (1+ failed))))
  failed)

(defun xyz:draw-num (v) (rtos v 2 3))
(defun xyz:draw-text (cfg plan title / mode ranges counts text k r b a s)
  (setq mode (atoi (xyzt:get "operation" cfg)) ranges (xyzt:get 'p-ranges cfg)
        counts (xyzt:get 'counts plan) b (xyzt:get 'before plan) a (xyzt:get 'after plan))
  (setq text (strcat title "\n" (nth mode xyz:draw-ops) " - puntos del dibujo"
                     "\nPuntos seleccionados: " (itoa (xyzt:get 'selected plan))))
  (cond
    ((= mode 1) (setq text (strcat text "\nOffset Z: " (xyz:draw-num (xyzt:get 'p-amount cfg)))))
    ((= mode 2)
      (setq k 0)
      (foreach r ranges
        (setq text (strcat text "\n  Z " (xyz:draw-num (car r)) " a " (xyz:draw-num (cadr r))
                           (if (= k (1- (length ranges))) " (incluye el maximo)" "")
                           ", ajuste " (xyz:draw-num (caddr r)) ": " (itoa (nth k counts)) " puntos")
              k (1+ k))))
    ((= mode 3)
      (setq text (strcat text "\nEliminar Z de " (xyz:draw-num (xyzt:get 'p-remove_min cfg))
                         " a " (xyz:draw-num (xyzt:get 'p-remove_max cfg))))))
  (if (= mode 5)
    (if (> (car (car b)) 0)
      (setq text (strcat text "\nZ minima: " (xyz:draw-num (cadr b)) " | Z maxima: " (xyz:draw-num (caddr b))
                         "\nPromedio de Z: " (xyz:draw-num (cadr (car b))))))
    (progn
      (setq text (strcat text
        (if (= mode 3)
          (strcat (if (xyzt:get 'applied plan) "\nPuntos eliminados: " "\nSe eliminarian: ") (itoa (xyzt:get 'removed plan)))
          (strcat (if (xyzt:get 'applied plan) "\nPuntos modificados: " "\nCambiarian de Z: ") (itoa (xyzt:get 'changed plan))))
        (if (= mode 2) "\nFuera de los rangos, sin cambio: " "\nSin cambio: ") (itoa (xyzt:get 'same plan))))
      (if (> (car (car b)) 0)
        (setq text (strcat text "\nZ antes: " (xyz:draw-num (cadr b)) " a " (xyz:draw-num (caddr b)))))
      (if (> (car (car a)) 0)
        (setq text (strcat text "\nZ despues: " (xyz:draw-num (cadr a)) " a " (xyz:draw-num (caddr a)))))
      (if (xyzt:get 'samples plan)
        (progn
          (setq text (strcat text "\nEjemplos:"))
          (foreach s (xyzt:get 'samples plan)
            (setq text (strcat text "\n  Z " (xyz:draw-num (car s)) " -> "
                               (if (cadr s) (xyz:draw-num (cadr s)) "se elimina"))))))))
  (if (> (xyzt:get 'locked plan) 0)
    (setq text (strcat text "\nEn capas bloqueadas (no se tocan): " (itoa (xyzt:get 'locked plan)))))
  (if (> (xyzt:get 'omitted plan) 0)
    (setq text (strcat text "\nOmitidos (no son POINT o ya no existen): " (itoa (xyzt:get 'omitted plan)))))
  (if (and (xyzt:get 'applied plan) (/= mode 5))
    (setq text (strcat text
                       (if (xyzt:get 'lots plan) "\nLotes de XYZ-Tools marcados como editados: revise etiquetas, clases y leyenda." "")
                       "\nU deshace toda la operacion.")))
  text)

(defun xyz:draw-preview (cfg / ss)
  (setq ss (cond (*xyz:draw-sel*) ((xyz:draw-select))))
  (alert (if ss (xyz:draw-text cfg (xyz:draw-plan cfg ss nil) "Vista previa (no modifica el dibujo)")
           "Vista previa: no se seleccionaron puntos.")))

;;; Ejecutar con Puntos del dibujo (despues de cerrar el cuadro).
(defun xyz:draw-process (cfg / *error* doc mark ss mode plan rollback-failed text)
  (setq doc (vla-get-ActiveDocument (vlax-get-acad-object)) mark nil *xyz:screen-log* nil
        mode (atoi (xyzt:get "operation" cfg)) *xyzt:failure* nil)
  (defun *error* (msg)
    (setq msg (if *xyzt:failure* *xyzt:failure* msg) *xyzt:failure* nil)
    (setq rollback-failed (xyz:draw-restore *xyz:screen-log*))
    (if mark (vl-catch-all-apply 'vla-EndUndoMark (list doc)))
    ;; Tambien se libera la interfaz temporal de XYZ y sus variables.
    (if (and *xyzt:dclid* (numberp savedcm) (numberp saveddz) (numberp savedpd))
      (progn (xyzt:cleanup) (setvar "CMDECHO" savedcm) (setvar "DIMZIN" saveddz) (setvar "PDSIZE" savedpd)))
    (princ (strcat "\nProcesar puntos del dibujo detenido: " (if msg msg "sin mensaje")))
    (cond
      ((> rollback-failed 0)
        (princ (strcat "\nNo se pudieron restaurar " (itoa rollback-failed) " cambios; revise el dibujo y use U.")))
      (*xyz:screen-log* (princ "\nSe restauraron los puntos modificados.")))
    (setq *xyz:screen-log* nil *xyz:draw-sel* nil)
    (princ))
  (setq ss (cond (*xyz:draw-sel*) ((xyz:draw-select))))
  (cond
    ((null ss) (princ "\nNo se seleccionaron puntos; no se cambio nada."))
    ((= mode 5)
      (xyz:print-z-stats (xyzt:get 'before (xyz:draw-plan cfg ss nil)) "Z Min / Max - puntos del dibujo"))
    (T
      (if (= 0 (logand 1 (getvar "UNDOCTL"))) (xyzt:fail "Active DESHACER (UNDO) antes de modificar puntos."))
      (vla-StartUndoMark doc) (setq mark T)
      (setq plan (xyz:draw-plan cfg ss T))
      (xyz:mark-edited-lots (xyzt:get 'lots plan) (nth mode xyz:draw-tags) *xyz:screen-log*)
      (vla-EndUndoMark doc) (setq mark nil *xyz:screen-log* nil)
      (vl-catch-all-apply 'vla-Regen (list doc 1))
      (setq text (xyz:draw-text cfg plan "Puntos del dibujo procesados"))
      (princ (strcat "\n" text)) (alert text)))
  (setq *xyz:draw-sel* nil)
  (princ))

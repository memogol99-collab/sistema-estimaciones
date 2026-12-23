;;; MemoPRO 3.2.11 - archivo generado por construir_bundle.py
;;; Origen: @fuente/TOPO_CLIPIT.lsp

;;; =====================================================================
;;;  CLIPIT - Recortar una imagen con una polilínea (MemoPRO)
;;;   1) Selecciona la polilínea cerrada (rectángulo o polígono).
;;;   2) Selecciona la imagen (ráster) a recortar.
;;;  La imagen queda recortada al contorno de la polilínea (si la
;;;  polilínea tiene arcos, se toman como rectas entre sus vértices).
;;;
;;;  Funciona en AutoCAD y ZWCAD, en inglés o en español:
;;;   - primero recorta por ActiveX (ClipBoundary), que no depende del
;;;     idioma ni de las preguntas del comando;
;;;   - si no se puede, usa _IMAGECLIP con opciones internacionales
;;;     (_Delete, _New boundary, _Polygonal).
;;;  (La versión anterior mandaba la polilínea donde el comando espera
;;;  un punto y no recortaba.)
;;; =====================================================================

;; Pide un objeto de los tipos indicados (wcmatch). Si el clic cae en el
;; vacío vuelve a pedir; con Enter o ESC devuelve nil.
(defun clipit:elegir (msg tipos / sel ent r fin)
  (while (not (or r fin))
    (vl-catch-all-apply 'setvar '("ERRNO" 0))
    (setq sel (entsel msg))
    (cond
      ((null sel)
       (if (eq (getvar "ERRNO") 7)
         (princ "\n  No tocaste ningún objeto; intenta de nuevo.")
         (setq fin T)))
      ((wcmatch (cdr (assoc 0 (entget (setq ent (car sel))))) tipos)
       (setq r ent))
      (T (princ "\n  Ese objeto no sirve aquí; intenta de nuevo."))))
  r)

;; Vértices de la polilínea en coordenadas universales (WCS), sin repetir
;; el primero al final. Sirve para LWPOLYLINE y POLYLINE.
(defun clipit:puntos (ent / fin i p pts)
  (setq fin (vl-catch-all-apply 'vlax-curve-getEndParam (list ent)))
  (if (not (vl-catch-all-error-p fin))
    (progn
      (setq fin (fix (+ fin 1e-9)) i 0)
      (while (<= i fin)
        (setq p (vlax-curve-getPointAtParam ent i))
        (if (and p (not (and pts (equal p (car pts) 1e-9))))
          (setq pts (cons p pts)))
        (setq i (1+ i)))
      (setq pts (reverse pts))
      (if (and (cdr pts) (equal (car pts) (last pts) 1e-9))
        (setq pts (reverse (cdr (reverse pts)))))))
  pts)

;; Recorte por ActiveX: lista plana x1 y1 x2 y2 ... cerrada (el primer
;; punto se repite al final). Devuelve T si la imagen quedó recortada.
(defun clipit:activex (img pts / obj lst arr r)
  (setq obj (vlax-ename->vla-object img))
  (foreach p (append pts (list (car pts)))
    (setq lst (append lst (list (car p) (cadr p)))))
  (setq arr (vlax-make-safearray vlax-vbDouble (cons 0 (1- (length lst)))))
  (vlax-safearray-fill arr lst)
  (setq r (vl-catch-all-apply
            '(lambda ()
               (vla-ClipBoundary obj (vlax-make-variant arr))
               (vla-put-ClippingEnabled obj :vlax-true)
               (vla-get-ClippingEnabled obj)) nil))
  (and (not (vl-catch-all-error-p r)) (= r :vlax-true)))

;; Recorte con el comando (si ActiveX no está disponible)
(defun clipit:comando (img pts / ed os)
  (setq ed (entget img)
        os (getvar "OSMODE"))
  (setvar "OSMODE" 0)
  ;; si ya tenía un recorte, se borra primero: así el comando no pregunta
  ;; si se borra el contorno anterior (pregunta que no siempre aparece)
  (if (or (eq (cdr (assoc 280 ed)) 1) (eq (cdr (assoc 71 ed)) 2))
    (command "_.IMAGECLIP" img "_D"))
  (command "_.IMAGECLIP" img "_N" "_P")
  (foreach p pts (command (trans p 0 1)))
  (command "")
  (while (> (getvar "CMDACTIVE") 0) (command ""))
  (setvar "OSMODE" os)
  (eq (cdr (assoc 280 (entget img))) 1))

(defun c:CLIPIT (/ pol img pts)
  (if (and (setq pol (clipit:elegir "\nSelecciona la polilínea (contorno del recorte): " "LWPOLYLINE,POLYLINE"))
           (setq img (clipit:elegir "\nSelecciona la imagen a recortar: " "IMAGE")))
    (cond
      ((< (length (setq pts (clipit:puntos pol))) 3)
       (princ "\nLa polilínea necesita al menos 3 vértices distintos."))
      ((or (clipit:activex img pts) (clipit:comando img pts))
       (princ "\nImagen recortada."))
      (T (princ "\nNo se pudo recortar la imagen."))))
  (princ))

(princ)

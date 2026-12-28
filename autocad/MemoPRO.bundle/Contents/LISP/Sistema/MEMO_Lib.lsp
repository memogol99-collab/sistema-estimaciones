;;; MemoPRO 3.2.20 - archivo generado por construir_bundle.py
;;; Origen: @fuente/MEMO_Lib.lsp

;;; =====================================================================
;;;  MEMO_Lib.lsp  -  Biblioteca común del MemoPRO
;;;  Se carga al abrir cada dibujo (es pequeña). Todas las funciones
;;;  llevan el prefijo memo: para no chocar con ningún otro LISP.
;;;
;;;   Configuración : memo:cfg  memo:cfg-num  memo:cfg-set
;;;   Portapapeles  : memo:portapapeles
;;;   Tablas Excel  : memo:tsv-normalizar  memo:leer-datos-tabla  memo:pedir-texto
;;;   Ejecución     : memo:ejecutar  memo:envolver (Deshacer agrupado y ESC seguro)
;;;   Utilidades    : memo:split  memo:recortar  memo:contar-lineas
;;;                   memo:llamar  memo:opcion
;;; =====================================================================
(vl-load-com)

;; Constantes de ActiveX: AutoCAD las define con Visual LISP; si alguna
;; versión de ZWCAD no las tiene, se ponen aquí (sólo si faltan).
(if (null vlax-vbInteger) (setq vlax-vbInteger 2))
(if (null vlax-vbLong)    (setq vlax-vbLong 3))
(if (null vlax-vbDouble)  (setq vlax-vbDouble 5))
(if (null vlax-vbString)  (setq vlax-vbString 8))
(if (null vlax-vbObject)  (setq vlax-vbObject 9))
(if (null vlax-vbBoolean) (setq vlax-vbBoolean 11))
(if (null vlax-vbVariant) (setq vlax-vbVariant 12))

;;; ---------------------------------------------------------------------
;;; PROGRAMA: AutoCAD 2018+ o ZWCAD 2018+ (en inglés o en español)
;;; ---------------------------------------------------------------------
(defun memo:a-texto (x) (if (= (type x) 'STR) x ""))

(defun memo:programa (/ app)
  (if (not memo:*programa*)
    (progn
      (setq app (vl-catch-all-apply 'vlax-get-acad-object nil))
      (setq memo:*programa*
        (if (wcmatch
              (strcase
                (strcat (memo:a-texto (vl-catch-all-apply 'getvar '("PRODUCT"))) " "
                        (memo:a-texto (vl-catch-all-apply 'getvar '("PROGRAM"))) " "
                        (if (vl-catch-all-error-p app)
                          ""
                          (memo:a-texto (vl-catch-all-apply 'vla-get-FullName (list app))))))
              "*ZWCAD*,*ZWSOFT*")
          "ZWCAD"
          "AUTOCAD"))))
  memo:*programa*)

(defun memo:zwcad-p () (= (memo:programa) "ZWCAD"))

;;; ---------------------------------------------------------------------
;;; CONFIGURACIÓN
;;; Los valores por defecto (memo:*cfg-def*) los define MEMO_Cargador.lsp
;;; a partir de catalogo.py. Lo que el usuario cambia con MEMO_CONFIG se
;;; guarda en el registro de Windows (AutoCAD: setenv, en su perfil;
;;; ZWCAD: HKEY_CURRENT_USER\Software\MemoPRO), así que sobrevive a
;;; reinstalar o actualizar el sistema.
;;; ---------------------------------------------------------------------
(setq memo:*clave-reg* "HKEY_CURRENT_USER\\Software\\MemoPRO")

(defun memo:env-leer (k / v)
  (if (memo:zwcad-p)
    (progn
      (setq v (vl-catch-all-apply 'vl-registry-read (list memo:*clave-reg* k)))
      (if (= (type v) 'STR)
        v
        (progn
          (setq v (vl-catch-all-apply 'getenv (list k)))
          (if (= (type v) 'STR) v))))
    (getenv k)))

(defun memo:env-escribir (k v / r)
  (if (memo:zwcad-p)
    (progn
      (setq r (vl-catch-all-apply 'vl-registry-write (list memo:*clave-reg* k v)))
      (if (or (null r) (vl-catch-all-error-p r))
        (vl-catch-all-apply 'setenv (list k v)))
      v)
    (setenv k v)))

(defun memo:cfg (clave / v d)
  (setq v (memo:env-leer (strcat "MEMO_" clave)))
  (if (and v (/= v ""))
    v
    (if (setq d (assoc clave memo:*cfg-def*)) (cadr d) "")
  )
)

(defun memo:cfg-num (clave / v)
  (setq v (distof (memo:cfg clave) 2))
  (if v v 0.0)
)

(defun memo:cfg-set (clave valor)
  (memo:env-escribir (strcat "MEMO_" clave) valor)
)

;; Variable de entorno de Windows (APPDATA, TEMP...)
(defun memo:entorno (nombre / v wsh)
  (setq v (vl-catch-all-apply 'getenv (list nombre)))
  (if (or (/= (type v) 'STR) (= v ""))
    (progn
      (setq v (vl-catch-all-apply
                '(lambda ()
                   (setq wsh (vlax-create-object "WScript.Shell"))
                   (vlax-invoke wsh 'ExpandEnvironmentStrings (strcat "%" nombre "%"))) nil))
      (if (= (type wsh) 'VLA-OBJECT) (vl-catch-all-apply 'vlax-release-object (list wsh)))
      (if (or (/= (type v) 'STR) (= v (strcat "%" nombre "%"))) (setq v nil))))
  v)

;;; ---------------------------------------------------------------------
;;; UTILIDADES
;;; ---------------------------------------------------------------------
(defun memo:split (txt sep / pos res)
  (while (setq pos (vl-string-search sep txt))
    (setq res (cons (substr txt 1 pos) res)
          txt (substr txt (+ pos 1 (strlen sep))))
  )
  (reverse (cons txt res))
)

(defun memo:recortar (txt n)
  (if (> (strlen txt) n) (strcat (substr txt 1 (- n 3)) "...") txt)
)

(defun memo:contar-lineas (txt)
  (length (vl-remove "" (memo:split txt "\n")))
)

;; Reemplaza TODAS las apariciones (sin recursión: "\\" -> "\\\\" funciona)
(defun memo:reemplazar (txt viejo nuevo / pos res)
  (setq res "")
  (while (setq pos (vl-string-search viejo txt))
    (setq res (strcat res (substr txt 1 pos) nuevo)
          txt (substr txt (+ pos 1 (strlen viejo)))))
  (strcat res txt)
)

;; Número de un valor que puede venir como texto ("0.8") o número
;; Número de un dato que puede venir como número o como texto ("0.25")
(defun memo:num (x defecto / v)
  (cond ((numberp x) (float x))
        ((and (= (type x) 'STR) (setq v (distof x 2))) v)
        (T defecto)))

;;; ---------------------------------------------------------------------
;;; COMPATIBILIDAD AutoCAD / ZWCAD, inglés / español
;;; Los comandos cuyas preguntas cambian según el programa, el idioma o el
;;; estado del dibujo (-STYLE, TEXT, -HATCH, -INSERT) se reemplazan por
;;; estas funciones, que crean los objetos directamente.
;;; ---------------------------------------------------------------------

;; ¿El mensaje de *error* es una cancelación (ESC)? En inglés y en español
(defun memo:cancelado-p (msg)
  (or (null msg) (= msg "")
      (wcmatch (strcase msg)
               "*CANCEL*,*QUIT*,*EXIT*,*BREAK*,*ABORT*,*SALIR*,*QUITAR*,*INTERRUMP*,*ABANDON*,*ENDED*")))

;; La ficha Modelo se llama "Model", "Modelo"... según el idioma
(defun memo:nombre-modelo ()
  (vla-get-Name (vla-get-Layout (vla-get-ModelSpace (memo:doc)))))

(defun memo:nombre-modelo-p (nombre)
  (if (= (type nombre) 'STR)
    (member (strcase nombre) (list "MODEL" "MODELO" (strcase (memo:nombre-modelo))))))

;; Espacio donde se dibuja ahora (modelo o papel)
(defun memo:espacio-actual (/ doc)
  (setq doc (memo:doc))
  (if (and (= (getvar "TILEMODE") 0) (= (getvar "CVPORT") 1))
    (vla-get-PaperSpace doc)
    (vla-get-ModelSpace doc)))

;; Espacio (modelo, layout o bloque) donde está un objeto
(defun memo:espacio-de (ent / obj r)
  (setq obj (vlax-ename->vla-object ent)
        r (vl-catch-all-apply 'vla-ObjectIdToObject (list (vla-get-Document obj) (vla-get-OwnerID obj))))
  (if (vl-catch-all-error-p r)
    (setq r (vl-catch-all-apply 'vlax-ename->vla-object (list (cdr (assoc 330 (entget ent)))))))
  (if (or (null r) (vl-catch-all-error-p r)) (memo:espacio-actual) r))

;; "Arial" -> "arial.ttf";  "simplex" -> "simplex.shx"
(defun memo:archivo-fuente (f)
  (cond
    ((wcmatch (strcase f) "*.SHX,*.TTF,*.TTC,*.OTF") f)
    ((findfile (strcat f ".shx")) (strcat f ".shx"))
    (T (strcat (strcase f T) ".ttf"))))

;; Crea o actualiza un estilo de texto y lo deja como actual (igual que
;; -STYLE, pero sin sus preguntas, que cambian con SHX/TTF y en ZWCAD).
(defun memo:estilo-texto (nombre fuente altura ancho / ent d f)
  (setq f (memo:archivo-fuente fuente)
        altura (memo:num altura 0.0)
        ancho (memo:num ancho 1.0))
  (if (setq ent (tblobjname "STYLE" nombre))
    (progn
      (setq d (entget ent '("ACAD")))
      ;; la fuente TrueType anterior va en XDATA: se quita para que mande la nueva
      (if (assoc -3 d) (setq d (subst '(-3 ("ACAD")) (assoc -3 d) d)))
      (foreach par (list (cons 3 f) (cons 40 altura) (cons 41 ancho))
        (setq d (if (assoc (car par) d)
                  (subst par (assoc (car par) d) d)
                  (append d (list par)))))
      (entmod d))
    (entmake (list '(0 . "STYLE") '(100 . "AcDbSymbolTableRecord") '(100 . "AcDbTextStyleTableRecord")
                   (cons 2 nombre) '(70 . 0) (cons 40 altura) (cons 41 ancho) '(50 . 0.0) '(71 . 0)
                   (cons 42 (if (> altura 0.0) altura 0.2)) (cons 3 f) '(4 . ""))))
  (if (tblsearch "STYLE" nombre)
    (progn (vl-catch-all-apply 'setvar (list "TEXTSTYLE" nombre)) nombre)))

;; Texto de una línea sin el comando TEXT (si el estilo tiene altura fija
;; TEXT no pregunta la altura y los datos se recorren).
;;   pt: punto en el SCP actual   ang: radianes   just: "L" "C" "MC" "BR"...
(setq memo:*justif*
  '(("L" 0 0) ("C" 1 0) ("R" 2 0) ("M" 4 0)
    ("TL" 0 3) ("TC" 1 3) ("TR" 2 3) ("ML" 0 2) ("MC" 1 2) ("MR" 2 2)
    ("BL" 0 1) ("BC" 1 1) ("BR" 2 1)))

(defun memo:texto (pt altura ang txt just estilo / j est p x reg)
  (setq j (cond ((assoc (strcase (if just just "L")) memo:*justif*)) ('("L" 0 0)))
        est (if (and estilo (tblsearch "STYLE" estilo)) estilo (getvar "TEXTSTYLE"))
        reg (tblsearch "STYLE" est)
        pt (if (= (length pt) 2) (append pt '(0.0)) pt)
        p (trans pt 1 0)
        x (trans '(1.0 0.0 0.0) 1 0 T))
  (if (entmake
        (list '(0 . "TEXT") (cons 8 (getvar "CLAYER")) (cons 10 p) (cons 40 altura)
              (cons 1 txt) (cons 50 (+ ang (angle '(0.0 0.0) (list (car x) (cadr x)))))
              (cons 41 (cond ((cdr (assoc 41 reg))) (1.0)))
              (cons 51 (cond ((cdr (assoc 50 reg))) (0.0)))
              (cons 7 est) (cons 72 (cadr j)) (cons 11 p) (cons 73 (caddr j))))
    (entlast)))

;; Sombreado asociativo de un contorno cerrado sin -HATCH (cuyas preguntas
;; cambian: SOLID no pide escala ni ángulo). ang en GRADOS.
(defun memo:sombrear (ent patron escala ang capa / obj h arr r tipo)
  (setq obj (vlax-ename->vla-object ent)
        escala (memo:num escala 1.0)
        ang (memo:num ang 0.0))
  (foreach tipo '(1 0 2)        ; predefinido, de usuario, personalizado (.pat)
    (if (not h)
      (progn
        (setq r (vl-catch-all-apply
                  '(lambda ()
                     (setq h (vla-AddHatch (memo:espacio-de ent) tipo patron :vlax-true))
                     (if (/= (strcase patron) "SOLID")
                       (progn
                         (vla-put-PatternScale h escala)
                         (vla-put-PatternAngle h (* pi (/ ang 180.0)))))
                     (setq arr (vlax-make-safearray vlax-vbObject '(0 . 0)))
                     (vlax-safearray-put-element arr 0 obj)
                     (vla-AppendOuterLoop h arr)
                     (if capa (vla-put-Layer h capa))
                     (vla-Evaluate h)) nil))
        (if (vl-catch-all-error-p r)
          (progn (if h (vl-catch-all-apply 'vla-Delete (list h))) (setq h nil))))))
  (if h (vlax-vla-object->ename h)))

;; Inserta un bloque sin -INSERT (pregunta distinto si el bloque tiene
;; atributos o escala uniforme). pt en coordenadas universales, ang en
;; RADIANES. Queda en la capa actual (o en "capa" si se da).
(defun memo:insertar-bloque (nombre pt sx sy ang capa / r)
  (setq sx (memo:num sx 1.0)
        sy (memo:num sy sx)
        ang (memo:num ang 0.0)
        pt (if (= (length pt) 2) (append pt '(0.0)) pt))
  (setq r (vl-catch-all-apply 'vla-InsertBlock
            (list (memo:espacio-actual) (vlax-3d-point pt) nombre sx sy sx ang)))
  (if (vl-catch-all-error-p r)          ; bloque con escala uniforme
    (setq r (vl-catch-all-apply 'vla-InsertBlock
              (list (memo:espacio-actual) (vlax-3d-point pt) nombre sx sx sx ang))))
  (if (vl-catch-all-error-p r)
    (progn (princ (strcat "\nNo se pudo insertar el bloque " nombre ": "
                          (vl-catch-all-error-message r)))
           nil)
    (progn
      (if capa (vl-catch-all-apply 'vla-put-Layer (list r capa)))
      (vlax-vla-object->ename r))))

;; Milisegundos (MILLISECS no existe en todos los programas: se calcula
;; con DATE, que sí existe en todos)
(defun memo:millisecs (/ v)
  (setq v (vl-catch-all-apply 'getvar '("MILLISECS")))
  (if (numberp v) v (fix (* 86400000.0 (rem (getvar "DATE") 1.0)))))

;; Borra una vista guardada (si existe) antes de volver a crearla con
;; -VIEW: así el comando nunca se queda preguntando si se reemplaza.
(defun memo:borrar-vista (nombre / v)
  (if (and (= (type nombre) 'STR) (tblsearch "VIEW" nombre))
    (progn
      (setq v (vl-catch-all-apply 'vla-Item (list (vla-get-Views (memo:doc)) nombre)))
      (if (not (vl-catch-all-error-p v)) (vl-catch-all-apply 'vla-Delete (list v)))))
  nombre)

;; Igual que (apply 'command lista): command no se puede pasar a apply ni
;; a vl-catch-all-apply, pero sí recibe los datos de uno en uno.
(defun memo:comando-lista (lista)
  (foreach x lista (command x))
  nil)

;;; ---------------------------------------------------------------------
;;; CUADROS DE DIÁLOGO SENCILLOS (reemplazan a acet-ui-* de Express Tools,
;;; que no existen en ZWCAD ni en AutoCAD sin Express Tools)
;;; ---------------------------------------------------------------------
(defun memo:dcl-cad (s)
  (strcat "\"" (memo:reemplazar (memo:reemplazar (memo:a-texto s) "\\" "\\\\") "\"" "\\\"") "\""))

;; Escribe un DCL temporal; devuelve (id . ruta) o nil
(defun memo:dcl-abrir (lineas / ruta f id)
  (setq ruta (vl-filename-mktemp "memo" nil ".dcl"))
  (if (setq f (open ruta "w"))
    (progn
      (foreach l lineas (write-line l f))
      (close f)
      (setq id (load_dialog ruta))
      (if (and id (> id 0)) (cons id ruta) (progn (vl-file-delete ruta) nil)))))

(defun memo:dcl-cerrar (dcl)
  (if dcl (progn (unload_dialog (car dcl)) (vl-file-delete (cdr dcl)))))

;; Igual que acet-ui-message: flags de MessageBox (0 Aceptar, 1 Aceptar/
;; Cancelar, 3 Sí/No/Cancelar, 4 Sí/No). Devuelve 1 Aceptar, 2 Cancelar,
;; 6 Sí, 7 No.
(defun memo:ui-message (msg titulo flags / bot dcl r)
  (setq bot (logand (fix (memo:num flags 0.0)) 15))
  (cond
    ((= bot 0) (alert (memo:a-texto msg)) 1)
    ((setq dcl (memo:dcl-abrir
                 (append
                   (list (strcat "memo_msg : dialog { label = "
                                 (memo:dcl-cad (if (= (type titulo) 'STR) titulo "MemoPRO")) ";"))
                   (mapcar '(lambda (l) (strcat "  : text { label = " (memo:dcl-cad l) "; }"))
                           (memo:split (memo:a-texto msg) "\n"))
                   (list "  spacer_1;" "  : row { alignment = centered; fixed_width = true;")
                   (if (member bot '(3 4))
                     (list "    : button { key = \"b6\"; label = \"S\355\"; width = 10; is_default = true; }"
                           (strcat "    : button { key = \"b7\"; label = \"No\"; width = 10;"
                                   (if (= bot 4) " is_cancel = true;" "") " }"))
                     (list "    : button { key = \"b1\"; label = \"Aceptar\"; width = 10; is_default = true; }"))
                   (if (member bot '(1 3))
                     (list "    : button { key = \"b2\"; label = \"Cancelar\"; width = 10; is_cancel = true; }"))
                   (list "  }" "}"))))
     (if (new_dialog "memo_msg" (car dcl))
       (progn
         (foreach k '("b1" "b2" "b6" "b7")
           (action_tile k (strcat "(done_dialog " (substr k 2) ")")))
         (setq r (start_dialog))))
     (memo:dcl-cerrar dcl)
     (cond ((member r '(1 2 6 7)) r)
           ((= bot 4) 7)
           (T 2)))
    (T 2)))

;; Igual que acet-ui-txted: pide un texto en un cuadro. Devuelve el texto o nil
(defun memo:ui-txted (inicial titulo mensaje / dcl)
  (setq memo:*ui-txt* nil)
  (if (setq dcl (memo:dcl-abrir
                  (list (strcat "memo_txt : dialog { label = "
                                (memo:dcl-cad (if (= (type titulo) 'STR) titulo "MemoPRO")) ";")
                        (strcat "  : text { label = " (memo:dcl-cad mensaje) "; }")
                        "  : edit_box { key = \"txt\"; edit_width = 45; allow_accept = true; }"
                        "  ok_cancel;"
                        "}")))
    (progn
      (if (new_dialog "memo_txt" (car dcl))
        (progn
          (set_tile "txt" (memo:a-texto inicial))
          (action_tile "accept" "(setq memo:*ui-txt* (get_tile \"txt\")) (done_dialog 1)")
          (start_dialog)))
      (memo:dcl-cerrar dcl)))
  memo:*ui-txt*)

;; Igual que acet-ui-getfile (abrir): exts = "xls;xlsx;csv"
(defun memo:ui-getfile (titulo defecto exts)
  (getfiled (memo:a-texto titulo) (memo:a-texto defecto) (memo:a-texto exts) 0))

;; Ejecuta un comando MEMO (aunque todavía no esté cargado)
(defun memo:llamar (cmd)
  (eval (list (read (strcat "C:" cmd))))
)

;; Pregunta una opción con valor por defecto. kws = "Uno Dos Tres"
(defun memo:opcion (msg kws def / r)
  (initget kws)
  (setq r (getkword (strcat msg " [" (vl-string-translate " " "/" kws) "] <" def ">: ")))
  (if r r def)
)

;;; ---------------------------------------------------------------------
;;; PORTAPAPELES
;;; 1) Objeto COM "htmlfile" (rápido, sin ventanas).
;;; 2) Si no existe en el equipo: PowerShell Get-Clipboard (más lento).
;;; Devuelve el texto copiado o nil.
;;; ---------------------------------------------------------------------
(defun memo:portapapeles-html (/ html res)
  (setq res
    (vl-catch-all-apply
      '(lambda ()
         (setq html (vlax-create-object "htmlfile"))
         (vlax-invoke
           (vlax-get (vlax-get html 'ParentWindow) 'ClipboardData)
           'GetData "Text")
       ) nil
    )
  )
  (if html (vl-catch-all-apply 'vlax-release-object (list html)))
  (if (and (not (vl-catch-all-error-p res)) (= (type res) 'STR) (/= res ""))
    res
  )
)

(defun memo:portapapeles-ps (/ tmp wsh f lin txt)
  (setq tmp (vl-filename-mktemp "memo_pp" nil ".txt"))
  (vl-catch-all-apply
    '(lambda ()
       (setq wsh (vlax-create-object "WScript.Shell"))
       (vlax-invoke-method wsh 'Run
         (strcat "powershell -NoProfile -ExecutionPolicy Bypass -Command "
                 "\"Get-Clipboard -Raw | Set-Content -Encoding Default -LiteralPath '"
                 tmp "'\"")
         0 :vlax-true)
     ) nil
  )
  (if wsh (vl-catch-all-apply 'vlax-release-object (list wsh)))
  (if (and (findfile tmp) (setq f (open tmp "r")))
    (progn
      (while (setq lin (read-line f))
        (setq txt (if txt (strcat txt "\n" lin) lin))
      )
      (close f)
      (vl-file-delete tmp)
    )
  )
  (if (and txt (/= txt "")) txt)
)

(defun memo:portapapeles ()
  (cond ((memo:portapapeles-html)) ((memo:portapapeles-ps)))
)

;;; ---------------------------------------------------------------------
;;; TEXTO COPIADO DE EXCEL (columnas separadas por TAB)
;;; - Quita los retornos de carro (\r).
;;; - Las celdas con salto de línea interno vienen "entre comillas":
;;;   se unen en una sola línea y se quitan las comillas.
;;; - Elimina líneas vacías.
;;; Devuelve las filas separadas por \n (con \n final, igual que cuando
;;; se pegaban a mano), o nil si no hay datos.
;;; ---------------------------------------------------------------------
(defun memo:tsv-normalizar (txt / cs acc dentro c res)
  (setq cs (vl-string->list txt))
  (while cs
    (setq c (car cs) cs (cdr cs))
    (cond
      ((= c 13))                                        ; \r
      ((= c 34)                                         ; comilla
       (cond
         ((and dentro (= (car cs) 34))                  ; "" escapada
          (setq acc (cons 34 acc) cs (cdr cs)))
         (dentro (setq dentro nil))
         ((or (null acc) (member (car acc) '(9 10)))    ; inicio de celda
          (setq dentro T))
         (T (setq acc (cons c acc)))))
      ((and dentro (= c 10)) (setq acc (cons 32 acc)))  ; salto dentro de celda
      (T (setq acc (cons c acc)))
    )
  )
  (foreach lin (memo:split (vl-list->string (reverse acc)) "\n")
    (if (/= (vl-string-trim " \t" lin) "")
      (setq res (cons lin res))
    )
  )
  (if res
    (apply 'strcat (mapcar '(lambda (l) (strcat l "\n")) (reverse res)))
  )
)

;;; ---------------------------------------------------------------------
;;; DATOS PARA TABLAS (COP, ASI, CSSA y MTABLA)
;;; ncols = columnas que espera la tabla (5 COP, 7 ASI, 4 CSSA).
;;; Según TABLA_PORTAPAPELES:
;;;   SI        -> usa lo copiado directamente (sólo pregunta si el número
;;;                de columnas no coincide con lo que espera la tabla)
;;;   PREGUNTAR -> muestra lo copiado y pregunta antes de usarlo
;;;   NO        -> como antes: pegar con Ctrl+V y Enter 2 veces
;;; Si no hay nada copiado, también se pega a mano.
;;; ---------------------------------------------------------------------
(defun memo:leer-datos-tabla (ncols / modo txt n c resp entrada linea)
  (setq modo (strcase (memo:cfg "TABLA_PORTAPAPELES")))
  (if (/= modo "NO")
    (progn
      (setq txt (memo:portapapeles))
      (if txt (setq txt (memo:tsv-normalizar txt)))
    )
  )
  (if txt
    (progn
      (setq n (memo:contar-lineas txt)
            c (length (memo:split (car (memo:split txt "\n")) "\t")))
      (princ (strcat "\nDatos del portapapeles: " (itoa n) " fila(s), " (itoa c) " columna(s)."))
      (princ (strcat "\n  1a fila: " (memo:recortar (vl-string-translate "\t" "|" (car (memo:split txt "\n"))) 75)))
      (cond
        ((and ncols (/= c ncols))
         (princ (strcat "\n  ATENCIÓN: esta tabla espera " (itoa ncols) " columnas."))
         (if (= (memo:opcion "\n¿Usar de todas formas los datos del portapapeles?" "Si No" "No") "No")
           (setq txt nil)))
        ((and (= modo "PREGUNTAR") (not memo:*tabla-sin-preguntar*))
         (if (= (memo:opcion "\n¿Usar los datos del portapapeles?" "Si No" "Si") "No")
           (setq txt nil)))
      )
    )
  )
  (setq memo:*tabla-sin-preguntar* nil)
  (if (not txt)
    (progn
      (princ "\nPega los datos (Ctrl+V) y presiona Enter 2 veces:")
      (setq entrada "" linea (getstring T "\n>>> "))
      (while (and linea (/= linea ""))
        (setq entrada (strcat entrada linea "\n")
              linea (getstring T ">>> "))
      )
      (setq txt entrada)
    )
  )
  txt
)

;;; ---------------------------------------------------------------------
;;; TEXTO CON EL PORTAPAPELES COMO VALOR POR DEFECTO (CTX y otros)
;;; Si lo copiado es una sola línea corta, Enter la usa.
;;; ---------------------------------------------------------------------
(defun memo:pedir-texto (msg / clip r)
  (setq clip (memo:portapapeles))
  (if clip (setq clip (vl-string-trim " \t\r\n" clip)))
  (if (and clip (/= clip "") (<= (strlen clip) 250)
           (not (vl-string-search "\n" clip)) (not (vl-string-search "\t" clip)))
    (progn
      (setq r (getstring T (strcat msg " <" (memo:recortar clip 40) ">: ")))
      (if (= r "") clip r))
    (getstring T (strcat msg ": "))
  )
)

;;; ---------------------------------------------------------------------
;;; EJECUCIÓN SEGURA DE TODOS LOS COMANDOS MEMO
;;; Cuando se carga un archivo, cada comando se "envuelve" para que:
;;;  1) todo lo que hace quede en UN solo paso de Deshacer (U);
;;;  2) si se cancela con ESC o hay un error, se restauren las variables
;;;     (OSMODE, capa, estilo de texto, CMDECHO, REGENMODE, etc.).
;;; Si el comando termina bien, no se toca nada: queda como lo dejó.
;;; Se desactiva con MEMO_CONFIG -> DESHACER_AGRUPADO = NO.
;;; ---------------------------------------------------------------------
(setq memo:*vars-guardar*
  '("CMDECHO" "OSMODE" "CLAYER" "TEXTSTYLE" "SNAPMODE" "SNAPUNIT" "ORTHOMODE"
    "REGENMODE" "CECOLOR" "FILEDIA" "CMDDIA" "DIMZIN" "HIGHLIGHT" "UCSFOLLOW"
    "PDMODE" "PDSIZE" "HPNAME" "HPSCALE" "HPANG"))

(defun memo:doc () (vla-get-ActiveDocument (vlax-get-acad-object)))

(defun memo:guardar-vars ()
  (vl-remove nil
    (mapcar '(lambda (v / x)
               (setq x (vl-catch-all-apply 'getvar (list v)))
               (if (not (vl-catch-all-error-p x)) (cons v x)))
            memo:*vars-guardar*))
)

(defun memo:restaurar-vars (lst)
  (foreach par lst
    (if (not (equal (getvar (car par)) (cdr par)))
      (vl-catch-all-apply 'setvar (list (car par) (cdr par))))
  )
)

;; Llama a la versión original del comando
(defun memo:llamar-orig (cmd)
  (eval (list (read (strcat "MEMO:ORIG-" cmd))))
)

;; memo:dentro es una variable LOCAL de memo:ejecutar-externo: por el
;; alcance dinámico de AutoLISP, un comando llamado desde otro (MTABLA ->
;; COP, FH -> FUSIONHATCH) la ve en T y no abre un segundo grupo. Al
;; terminar o cancelar, AutoLISP la devuelve sola a nil.
(defun memo:ejecutar (cmd)
  (if memo:dentro
    (memo:llamar-orig cmd)
    (memo:ejecutar-externo cmd)
  )
)

(defun memo:ejecutar-externo (cmd / *error* memo:dentro vars doc res)
  (setq memo:dentro T
        doc (memo:doc)
        vars (memo:guardar-vars))
  ;; Si la vez anterior el comando terminó por su propio manejador de
  ;; errores, el grupo de Deshacer quedó abierto: cerrarlo ahora.
  (if memo:*marca-abierta*
    (vl-catch-all-apply 'vla-EndUndoMark (list doc)))
  (defun *error* (msg)
    (memo:restaurar-vars vars)
    (vl-catch-all-apply 'vla-EndUndoMark (list doc))
    (setq memo:*marca-abierta* nil)
    (if (not (memo:cancelado-p msg))
      (princ (strcat "\nError en " cmd ": " msg)))
    (princ)
  )
  (vl-catch-all-apply 'vla-StartUndoMark (list doc))
  (setq memo:*marca-abierta* T)
  (setq res (memo:llamar-orig cmd))
  (vl-catch-all-apply 'vla-EndUndoMark (list doc))
  (setq memo:*marca-abierta* nil)
  res
)

;; Envuelve los comandos de un archivo recién cargado (una sola vez)
(defun memo:envolver (cmds / sym)
  (if (/= (strcase (memo:cfg "DESHACER_AGRUPADO")) "NO")
    (foreach cmd cmds
      (setq sym (read (strcat "C:" cmd)))
      (if (and (eval sym)
               (not (member cmd memo:*envueltos*))
               (not (and memo:es-stub-p (memo:es-stub-p cmd))))
        (progn
          (set (read (strcat "MEMO:ORIG-" cmd)) (eval sym))
          (eval (list 'defun sym nil (list 'memo:ejecutar cmd)))
          (setq memo:*envueltos* (cons cmd memo:*envueltos*))
        )
      )
    )
  )
)
;;; ---------------------------------------------------------------------
;;; TEXTOS DE ÁREA Y TIPOS (compartido por EA y las herramientas de áreas)
;;;   memo:limpiar-mtext  memo:pos-igual  memo:buscar-numero
;;;   memo:tipo-de  memo:cargar-patrones  memo:nombre-tipo  memo:cfg-txt
;;; ---------------------------------------------------------------------

;; Quita los códigos de formato de un MTEXT: \H0.25x; \fArial|b0; {} \P ...
(defun memo:limpiar-mtext (txt / i n c c2 res)
  (setq i 1 n (strlen txt) res "")
  (while (<= i n)
    (setq c (substr txt i 1))
    (cond
      ((and (= c "\\") (< i n))
       (setq c2 (substr txt (1+ i) 1))
       (cond
         ((wcmatch c2 "[ACcFfHQTWpS]")        ; códigos con parámetro hasta ";"
          (while (and (<= i n) (/= (substr txt i 1) ";")) (setq i (1+ i))))
         ((member c2 '("P" "~")) (setq res (strcat res " ")) (setq i (1+ i)))
         ((member c2 '("\\" "{" "}")) (setq res (strcat res c2)) (setq i (1+ i)))
         (T (setq i (1+ i)))))                 ; \L \l \O \o \K \k
      ((member c '("{" "}")))
      (T (setq res (strcat res c))))
    (setq i (1+ i)))
  res)

;; Posición (1..n) del último "=" o ":" del texto, o nil
(defun memo:pos-igual (txt / i pos c)
  (setq i 1)
  (while (<= i (strlen txt))
    (setq c (substr txt i 1))
    (if (or (= c "=") (= c ":")) (setq pos i))
    (setq i (1+ i)))
  pos)

;; Primer número del texto a partir de la posición ini (1..n), saltando
;; códigos de MTEXT. Devuelve (inicio fin valor) o nil.
;;   "1234.56" -> 1234.56   "1,234.56" -> 1234.56 (coma de miles = 3 dígitos)
;;   "15,5"    -> 15.5      (coma decimal)
(defun memo:buscar-numero (txt ini / i n c ini_num fin str dec sig)
  (setq n (strlen txt) i ini)
  (while (and (<= i n) (not ini_num))
    (setq c (substr txt i 1))
    (cond
      ((and (= c "\\") (< i n) (wcmatch (substr txt (1+ i) 1) "[ACcFfHQTWpS]"))
       (while (and (<= i n) (/= (substr txt i 1) ";")) (setq i (1+ i))))
      ((and (= c "\\") (< i n)) (setq i (1+ i)))
      ((wcmatch c "#") (setq ini_num i)))
    (setq i (1+ i)))
  (if ini_num
    (progn
      (setq i ini_num str "" dec nil)
      (while (and (<= i n) (not fin))
        (setq c (substr txt i 1) sig (substr txt (1+ i) 1))
        (cond
          ((wcmatch c "#") (setq str (strcat str c)))
          ((and (= c ",") (not dec)
                (wcmatch (substr txt (1+ i) 3) "###")
                (not (wcmatch (substr txt (+ i 4) 1) "#")))
           nil)                                       ; coma de miles: se omite
          ((and (member c '("." ",")) (not dec) (wcmatch sig "#"))
           (setq str (strcat str ".") dec T))         ; punto o coma decimal
          (T (setq fin (1- i))))
        (if (not fin) (setq i (1+ i))))
      (if (not fin) (setq fin n))
      (list ini_num fin (atof str)))))

;; ---------------------------------------------------------------
;; TIPOS DE ÁREA (7.2)
;; Orden = prioridad: los más específicos primero (SUBBASE antes que
;; BASE). Cada tipo se reconoce en el TEXTO y en la CAPA del hatch con
;; el mismo patrón, configurable con MEMO_CONFIG (EA_TIPO_<TIPO>).
;; ---------------------------------------------------------------
(setq memo:*tipos-def* '(
  ("SUBBASE"    "*SUBBASE*,*SUB-BASE*,*SUB BASE*")
  ("SUBRASANTE" "*SUBRASANTE*,*SUB-RASANTE*")
  ("CARPETA"    "*CARPETA*")
  ("EXCAVACION" "*EXCAVACION*,*EXCAVACIÓN*")
  ("DESMONTE"   "*DESMONTE*")
  ("TERRAPLEN"  "*TERRAPLEN*,*TERRAPLÉN*")
  ("RELLENO"    "*RELLENO*")
  ("CORAZA"     "*CORAZA*")
  ("NUCLEO"     "*NUCLEO*,*NÚCLEO*")
  ("ARENA"      "*ARENA*")
  ("CORTE"      "*CORTE*")
  ("AFINE"      "*AFINE*")
  ("BASE"       "*BASE*")))
(setq memo:*tipos* (mapcar 'car memo:*tipos-def*))

;; Texto de MEMO_CONFIG (o el valor por defecto)
(defun memo:cfg-txt (clave defecto / v)
  (if (and memo:cfg (setq v (memo:cfg clave)) (/= v "")) v defecto))

;; Lee los patrones una vez por comando (getenv es lento en bucles)
(defun memo:cargar-patrones ()
  (setq memo:*patrones*
    (mapcar '(lambda (e) (list (car e) (strcase (memo:cfg-txt (strcat "EA_TIPO_" (car e)) (cadr e)))))
            memo:*tipos-def*)))

;; Tipo de un texto o de un nombre de capa, o nil
(defun memo:tipo-de (cadena / txt res)
  (if (not memo:*patrones*) (memo:cargar-patrones))
  (setq txt (strcase (memo:limpiar-mtext cadena)))
  (foreach e memo:*patrones*
    (if (and (not res) (wcmatch txt (cadr e))) (setq res (car e))))
  res)

;; Nombre para mostrar: "SUBBASE" -> "Subbase"
(defun memo:nombre-tipo (tipo)
  (strcat (substr tipo 1 1) (strcase (substr tipo 2) T)))

;; Número con decimales fijos, sin depender de DIMZIN
(defun memo:fmt-dec (v dec / dz txt)
  (setq dz (getvar "DIMZIN"))
  (setvar "DIMZIN" 0)
  (setq txt (rtos v 2 dec))
  (setvar "DIMZIN" dz)
  txt)

;; ---------------------------------------------------------------------
;; ESCRIBIR UN ÁREA EN UN TEXTO (HA, AH, EA, MAREA)
;; Según MEMO_CONFIG:
;;   AREA_ESCRITURA = NUMERO   -> cambia sólo el número y conserva el resto
;;                                ("AREA DE CORTE=12.50 M2" -> "...=13.10 M2");
;;                                si no hay número pero sí "=", lo agrega
;;                  = COMPLETO -> escribe Prefijo + área + Sufijo
;;   AREA_PREFIJO ("A="), AREA_SUFIJO ("m2"), AREA_MAYUSCULAS (SI/NO),
;;   AREA_PREF_TIPO (SI: prefijo "AREA DE <TIPO>=" si se conoce el tipo)
;; ---------------------------------------------------------------------
(defun memo:si-p (clave defecto)
  (= (strcase (memo:cfg-txt clave defecto)) "SI"))

(defun memo:decimales-area ()
  (fix (cond ((distof (memo:cfg-txt "AREA_DECIMALES" "2") 2)) (2))))

(defun memo:sufijo-area (/ s)
  (setq s (memo:cfg-txt "AREA_SUFIJO" "m2"))
  (if (= (strcase s) "NINGUNO") "" s))

(defun memo:texto-area (original valor tipo / pos completo txt)
  (setq pos (if original (memo:pos-igual original)))
  (cond
    ((and original (= (strcase (memo:cfg-txt "AREA_ESCRITURA" "NUMERO")) "NUMERO")
          (if pos (memo:numero-tras original (1+ pos)) (memo:buscar-numero original 1)))
     (memo:reemplazar-numero original valor))
    ((and original pos (= (strcase (memo:cfg-txt "AREA_ESCRITURA" "NUMERO")) "NUMERO"))
     ;; si después del "=" ya hay algo (p. ej. " M2") sólo se inserta el número
     (strcat (substr original 1 pos) valor
             (if (= (vl-string-trim " " (substr original (1+ pos))) "") (memo:sufijo-area) "")
             (substr original (1+ pos))))
    (T
     (setq txt (strcat (if (and tipo (memo:si-p "AREA_PREF_TIPO" "SI"))
                         (strcat "AREA DE " tipo "=")
                         (memo:cfg-txt "AREA_PREFIJO" "A="))
                       valor (memo:sufijo-area)))
     (if (memo:si-p "AREA_MAYUSCULAS" "NO") (strcase txt) txt))))

;; Número que empieza JUSTO en la posición ini (saltando espacios), o nil.
;; Evita tomar el "2" de "M2" cuando después del "=" no hay número.
(defun memo:numero-tras (txt ini / i r)
  (setq i ini)
  (while (and (<= i (strlen txt)) (= (substr txt i 1) " ")) (setq i (1+ i)))
  (if (and (setq r (memo:buscar-numero txt i)) (= (car r) i)) r))

;; Reemplaza el número que va después del último "=" o ":" (o el primero)
(defun memo:reemplazar-numero (txt nuevo / pos r)
  (setq pos (memo:pos-igual txt))
  (setq r (if pos (memo:numero-tras txt (1+ pos)) (memo:buscar-numero txt 1)))
  (if r
    (strcat (substr txt 1 (1- (car r))) nuevo (substr txt (1+ (cadr r))))
    txt))

;;; ---------------------------------------------------------------------
;;; Tabla de colores de MemoPRO (formato .HCF de HYPACK)
;;; La elige TCOLOR y la usan todos los comandos que colorean por
;;; elevación (COLZ, XYZ-Tools, MALLA-PUNTOS, CPEC, ECN).
;;; La tabla es de cada dibujo (cada uno tiene su rango de elevaciones y se
;;; puede trabajar con varios a la vez): se guarda en el dibujo, en el
;;; diccionario MEMO_TCOLOR, y viaja con el DWG:
;;;   RUTA  ruta del .HCF
;;;   HCF   copia de sus renglones (si el archivo ya no está, se usa ésta)
;;;   USAR  "Si": los comandos colorean con la tabla
;;;   Z     "Profundidad" (Z negativa = hondo, de fábrica) o "Cota"
;;; Un dibujo sin tabla propia usa la tabla por defecto, guardada en el
;;; registro (MEMO_CCN_HCF, MEMO_TABLA_USAR, MEMO_TABLA_Z: los mismos
;;; nombres de antes, así la tabla que ya se usaba queda por defecto).
;;; Elegir, cambiar el rango, Z o Usar en TCOLOR lo guarda en el dibujo;
;;; "Por defecto" la asigna para los dibujos sin tabla propia.
;;; .HCF: N, mínimo, máximo, intervalo y N renglones "valor color": el 1º
;;; es la banda de abajo (< valor), cada uno pinta desde el valor anterior
;;; hasta el suyo y el último (máximo + 0.01) es la de arriba. Color:
;;; COLORREF de Windows (rojo + verde*256 + azul*65536).
;;; ---------------------------------------------------------------------
(setq memo:*tc-cache* nil)

(defun memo:tc-dic (crear / d)
  (cond
    ((cdr (assoc -1 (dictsearch (namedobjdict) "MEMO_TCOLOR"))))
    ((and crear (setq d (entmakex '((0 . "DICTIONARY") (100 . "AcDbDictionary")))))
      (dictadd (namedobjdict) "MEMO_TCOLOR" d)
      d)))

;; Renglones (grupos 1) de una clave del dibujo, o nil
(defun memo:tc-lineas (k / d r)
  (if (setq d (memo:tc-dic nil))
    (foreach x (dictsearch d k) (if (= (car x) 1) (setq r (cons (cdr x) r)))))
  (reverse r))
;; ¿Este dibujo tiene su propia tabla?
(defun memo:tc-propia-p (/ r) (setq r (car (memo:tc-lineas "RUTA"))) (and r (/= r "")))
(setq memo:*tc-env* '(("RUTA" . "MEMO_CCN_HCF") ("USAR" . "MEMO_TABLA_USAR") ("Z" . "MEMO_TABLA_Z")))
;; Ajuste de la tabla: el del dibujo si tiene la suya, si no el de por defecto
(defun memo:tc-get (k)
  (if (memo:tc-propia-p) (car (memo:tc-lineas k)) (getenv (cdr (assoc k memo:*tc-env*)))))

;; Guarda en el dibujo una clave con un texto o una lista de textos
(defun memo:tc-put (k v / d x)
  (if (setq d (memo:tc-dic T))
    (progn
      (if (setq x (dictremove d k)) (entdel x))
      (dictadd d k (entmakex (append '((0 . "XRECORD") (100 . "AcDbXrecord"))
                                     (mapcar '(lambda (s) (cons 1 s)) (if (listp v) v (list v))))))
      v)))

(defun memo:tc-ruta () (cond ((memo:tc-get "RUTA")) ("")))
(defun memo:tc-profundidad-p () (/= (memo:tc-get "Z") "Cota"))
(defun memo:tc-usar () (cond ((memo:tc-get "USAR")) ("No")))
;; Antes de cambiar algo en un dibujo que usa la de por defecto, la copia
;; al dibujo: lo que se cambia queda en este dibujo, no en los demás
(defun memo:tc-hacer-propia (/ r u z)
  (if (and (not (memo:tc-propia-p)) (/= (memo:tc-ruta) ""))
    (progn
      (setq r (memo:tc-ruta) u (memo:tc-usar) z (memo:tc-profundidad-p))
      (memo:tc-put "RUTA" r)
      (memo:tc-put "HCF" (cond ((memo:tc-archivo r)) ("")))
      (memo:tc-put "USAR" u)
      (memo:tc-put "Z" (if z "Profundidad" "Cota"))
      (memo:tc-olvidar))))
;; Si no cambia nada, no se toca (el dibujo sigue con la de por defecto)
(defun memo:tc-poner-usar (si)
  (if (/= (memo:tc-usar) (if si "Si" "No"))
    (progn (memo:tc-hacer-propia) (memo:tc-put "USAR" (if si "Si" "No")))))
(defun memo:tc-poner-z (profundidad)
  (if (not (eq (memo:tc-profundidad-p) (and profundidad T)))
    (progn (memo:tc-hacer-propia) (memo:tc-put "Z" (if profundidad "Profundidad" "Cota")))))
;; Para proponer al elegir: la de ahora, si no la de por defecto
(defun memo:tc-ultima () (cond ((/= (memo:tc-ruta) "") (memo:tc-ruta)) ((getenv "MEMO_CCN_HCF")) ("")))

;; La tabla de este dibujo (con su Z y Usar) queda por defecto para los
;; dibujos sin tabla propia
(defun memo:tc-asignar-defecto ()
  (setenv "MEMO_CCN_HCF" (memo:tc-ruta))
  (setenv "MEMO_TABLA_USAR" (memo:tc-usar))
  (setenv "MEMO_TABLA_Z" (if (memo:tc-profundidad-p) "Profundidad" "Cota")))

;; Este dibujo deja su tabla y vuelve a la de por defecto
(defun memo:tc-quitar-propia (/ d)
  (if (setq d (memo:tc-dic nil))
    (foreach k '("RUTA" "HCF" "USAR" "Z")
      (setq k (dictremove d k))
      (if k (entdel k))))
  (memo:tc-olvidar))

;; Renglones de un archivo, o nil
(defun memo:tc-archivo (ruta / f s r)
  (if (and ruta (/= ruta "") (setq f (open ruta "r")))
    (progn
      (while (setq s (read-line f)) (setq r (cons s r)))
      (close f)
      (reverse r))))

;; Este dibujo usa la tabla ruta (ya revisada): la guarda con su copia y la usa
(defun memo:tc-poner (ruta)
  (memo:tc-hacer-propia)
  (memo:tc-put "RUTA" ruta)
  (memo:tc-put "HCF" (memo:tc-archivo ruta))
  (memo:tc-put "USAR" "Si")
  (memo:tc-olvidar))

;; Renglones de un .HCF -> ((valor (r g b)) ...), o un texto con el problema
(defun memo:tc-leer (renglones / n l p v c bandas ant)
  (setq l renglones n (distof (vl-string-trim " \t" (if (car l) (car l) "")) 2))
  (if (or (null n) (/= n (fix n)) (< n 3))
    "el primer renglón no es el número de bandas"
    (progn
      (setq l (cdr (cdddr l)))
      (repeat (fix n)
        (setq p (memo:split (vl-string-trim " \t" (memo:reemplazar (if (car l) (car l) "") "\t" " ")) " ")
              p (vl-remove "" p) l (cdr l)
              v (if (car p) (distof (car p) 2)) c (if (cadr p) (distof (cadr p) 2)))
        (if (and v c (= c (fix c)) (>= c 0) (< c 16777216) (or (null ant) (> v ant)))
          (setq bandas (cons (list v (list (rem (fix c) 256) (rem (/ (fix c) 256) 256) (rem (/ (fix c) 65536) 256))) bandas)
                ant v)
          (setq n 0)))
      (if (= n 0) "un renglón de color no es \"valor color\" o no va de menor a mayor" (reverse bandas)))))

(defun memo:tc-leer-archivo (ruta / l)
  (if (setq l (memo:tc-archivo ruta)) (memo:tc-leer l) "no se pudo abrir"))

;; Bandas de la tabla de este dibujo (se leen una vez por dibujo y ruta), o
;; nil. Si el .HCF ya no está, la copia guardada en el dibujo.
(defun memo:tc-bandas (/ r k)
  (setq k (list (getvar "DWGPREFIX") (getvar "DWGNAME") (memo:tc-ruta)))
  (if (not (equal (car memo:*tc-cache*) k))
    (setq r (if (= (caddr k) "") "" (memo:tc-leer-archivo (caddr k)))
          r (if (and (= (type r) 'STR) (memo:tc-lineas "HCF")) (memo:tc-leer (memo:tc-lineas "HCF")) r)
          memo:*tc-cache* (list k (if (listp r) r))))
  (cadr memo:*tc-cache*))

(defun memo:tc-olvidar () (setq memo:*tc-cache* nil))

;; ¿Los comandos colorean con la tabla?
(defun memo:tc-usar-p () (and (= (memo:tc-usar) "Si") (memo:tc-bandas)))

(defun memo:tc-nombre () (vl-filename-base (memo:tc-ruta)))

;; Número de banda (1 = la de abajo) de una Z, como en HYPACK
(defun memo:tc-banda (z / d b i n)
  (setq d (if (memo:tc-profundidad-p) (- z) z) b (memo:tc-bandas) n (length b) i 1)
  (if (< d (caar b))
    1
    (progn
      (setq b (cdr b) i 2)
      (while (and (< i n) (>= d (caar b))) (setq b (cdr b) i (1+ i)))
      i)))

;; Color (r g b) de una Z con la tabla
(defun memo:tc-rgb (z) (cadr (nth (1- (memo:tc-banda z)) (memo:tc-bandas))))
;; Lugar (1 = la Z más baja) de la banda de una Z en memo:tc-clases
(defun memo:tc-indice-z (z)
  (if (memo:tc-profundidad-p) (- (1+ (length (memo:tc-bandas))) (memo:tc-banda z)) (memo:tc-banda z)))

;; Pone el color verdadero rgb a una entidad (y a sus atributos)
(defun memo:tc-colorear (e rgb / d)
  (entmod (memo:tc-color-data (entget e) rgb))
  (if (= (cdr (assoc 66 (entget e))) 1)
    (progn
      (setq d (entnext e))
      (while (and d (= (cdr (assoc 0 (entget d))) "ATTRIB"))
        (entmod (memo:tc-color-data (entget d) rgb))
        (setq d (entnext d)))))
  (entupd e))

;; Quita el color verdadero (para volver a un color de índice o PorCapa)
(defun memo:tc-quitar-420 (e aci / o)
  (if (assoc 420 (entget e))
    (progn
      (setq o (vl-catch-all-apply 'vlax-ename->vla-object (list e)))
      (if (not (vl-catch-all-error-p o)) (vl-catch-all-apply 'vla-put-color (list o (if aci aci 256)))))))

;; Color verdadero (grupo 420: rojo*65536 + verde*256 + azul)
(defun memo:tc-420 (rgb) (+ (* 65536 (car rgb)) (* 256 (cadr rgb)) (caddr rgb)))

;; Datos de una entidad con ese color verdadero (quita 62 y 420 de antes)
(defun memo:tc-color-data (d rgb)
  (append (vl-remove-if '(lambda (x) (member (car x) '(62 420 430))) d)
          (list '(62 . 256) (cons 420 (memo:tc-420 rgb)))))

;; Clases en Z (nombre bajo alto rgb [UNDER/OVER]), de la Z menor a la mayor,
;; para comandos que trabajan con intervalos de cota: <prefijo>_BAJO (abierta
;; abajo), <prefijo>_01, _02... y <prefijo>_ALTO (abierta arriba). Con
;; Profundidad las bandas se voltean. Los límites se corren un pelo para que
;; una Z justo en el límite caiga en la misma banda que en HYPACK.
(defun memo:tc-clases (prefijo / b n i ant r e k)
  (setq b (memo:tc-bandas) n (length b) i 1 e 1e-9)
  (foreach x b
    (setq r (cons
      (if (memo:tc-profundidad-p)
        (cond ((= i 1) (list nil (- (car x)) 1e99 (cadr x) 'OVER))
              ((= i n) (list nil -1e99 (+ (- ant) e) (cadr x) 'UNDER))
              (T (list nil (+ (- (car x)) e) (+ (- ant) e) (cadr x))))
        (cond ((= i 1) (list nil -1e99 (car x) (cadr x) 'UNDER))
              ((= i n) (list nil (- ant e) 1e99 (cadr x) 'OVER))
              ((= i (1- n)) (list nil ant (- (car x) e) (cadr x)))
              (T (list nil ant (car x) (cadr x)))))
      r))
    (setq ant (car x) i (1+ i)))
  (if (not (memo:tc-profundidad-p)) (setq r (reverse r)))
  (setq k -1)
  (mapcar
    '(lambda (c)
       (setq k (1+ k))
       (cons (strcat prefijo "_" (cond ((= k 0) "BAJO") ((= k (1- n)) "ALTO") ((< k 10) (strcat "0" (itoa k))) (T (itoa k))))
             (cdr c)))
    r))

;; Los comandos con lista de colores (XYZ-Tools, COLZ) ponen la tabla al
;; abrir su cuadro sólo si se eligió o cambió desde la última vez, para no
;; deshacer lo que el usuario escogió en ese cuadro.
(setq memo:*tc-vistos* nil)
(defun memo:tc-estado () (list (getvar "DWGPREFIX") (getvar "DWGNAME") (memo:tc-ruta) (memo:tc-usar) (memo:tc-get "Z")))
(defun memo:tc-nuevo-p (quien / a)
  (setq a (assoc quien memo:*tc-vistos*))
  (if (equal (cdr a) (memo:tc-estado))
    nil
    (progn
      (setq memo:*tc-vistos* (cons (cons quien (memo:tc-estado)) (vl-remove a memo:*tc-vistos*)))
      (memo:tc-usar-p))))

;; --- Cambiar el rango con el mismo estilo de colores (TCOLOR, Rango) ---

;; Renglones del .HCF que van después de las bandas (las 5 zonas y los
;; colores personales de HYPACK), tal cual, o nil
(defun memo:tc-cola (ruta / f s r n i)
  (if (and ruta (setq f (open ruta "r")))
    (progn
      (while (setq s (read-line f)) (setq r (cons s r)))
      (close f)
      (setq r (reverse r) n (distof (vl-string-trim " \t" (if (car r) (car r) "")) 2))
      (if (and n (> (length r) (+ 4 (fix n))))
        (progn (setq i (+ 4 (fix n))) (repeat i (setq r (cdr r))) r)))))

;; Decimales para escribir el intervalo sin perderlo (2 a 4)
(defun memo:tc-decimales (paso / d)
  (setq d 2)
  (while (and (< d 4) (> (abs (- (* paso (expt 10.0 d)) (fix (+ 0.5 (* paso (expt 10.0 d)))))) 1e-6))
    (setq d (1+ d)))
  d)

;; Valores de las bandas de vmin a vmax cada paso, como HYPACK: vmin,
;; vmin+paso... vmax y vmax+0.01. El máximo se ajusta a un múltiplo del
;; intervalo. Devuelve (valores vmax) o un texto con el problema.
(defun memo:tc-valores (vmin vmax paso / k vals i v)
  (cond
    ((not (> paso 0)) "el intervalo debe ser mayor que cero")
    ((not (> vmax vmin)) "el máximo debe ser mayor que el mínimo")
    ((> (setq k (fix (+ 0.5 (/ (- vmax vmin) paso)))) 254) "serían más de 256 bandas; use un intervalo mayor")
    (T
      (if (< k 1) (setq k 1))
      (setq vmax (+ vmin (* k paso)) vals (list vmin) i 1)
      (repeat k
        ;; -1 + 5*0.2 da -0.0000000000000002: que sea 0
        (setq v (+ vmin (* i paso)) vals (cons (if (< (abs v) (* paso 1e-6)) 0.0 v) vals) i (1+ i)))
      (list (reverse (cons (+ vmax 0.01) vals)) vmax))))

;; Las bandas de la tabla con valores nuevos: los colores de la tabla se
;; reparten en las bandas nuevas (el mismo estilo, de la primera a la última)
(defun memo:tc-estirar (bandas valores / n m j u k f a b)
  (setq n (length bandas) m (length valores) j 0)
  (mapcar
    '(lambda (v)
       (setq u (if (> m 1) (/ (* j (1- n)) (float (1- m))) 0.0)
             k (min (fix u) (- n 2)) f (- u k)
             a (cadr (nth k bandas)) b (cadr (nth (1+ k) bandas)) j (1+ j))
       (list v (mapcar '(lambda (x y) (fix (+ 0.5 x (* f (- y x))))) a b)))
    valores))

;; Renglones de un .HCF (cola = zonas y colores personales; nil = las hace)
(defun memo:tc-texto (bandas vmin vmax paso cola / d n k zonas)
  (setq d (memo:tc-decimales paso) n (length bandas))
  (if (null cola)
    (progn
      (setq k 0)
      (repeat 5
        (setq zonas (cons (itoa (memo:tc-ref (cadr (nth (fix (+ 0.5 (* k (/ (1- n) 4.0)))) bandas)))) zonas) k (1+ k)))
      (setq cola (append '("0" "0") (reverse zonas)))
      (repeat 16 (setq cola (append cola '("16777215"))))))
  (append
    (list (itoa n) (rtos vmin 2 d) (rtos vmax 2 d) (rtos paso 2 d))
    (mapcar '(lambda (x) (strcat (rtos (car x) 2 d) " " (itoa (memo:tc-ref (cadr x))))) bandas)
    cola))

;; COLORREF de Windows (lo que guarda el .HCF): rojo + verde*256 + azul*65536
(defun memo:tc-ref (rgb) (+ (car rgb) (* 256 (cadr rgb)) (* 65536 (caddr rgb))))

;; Texto corto: "Default (37 bandas, profundidad)"
(defun memo:tc-resumen (/ b)
  (if (setq b (memo:tc-bandas))
    (strcat (memo:tc-nombre) " (" (itoa (length b)) " bandas de " (rtos (caar b) 2 2) " a "
            (rtos (car (nth (- (length b) 2) b)) 2 2) ", " (if (memo:tc-profundidad-p) "profundidad" "cota") ")"
            (if (memo:tc-propia-p) " - propia de este dibujo" " - la de por defecto"))
    "ninguna"))

(princ)

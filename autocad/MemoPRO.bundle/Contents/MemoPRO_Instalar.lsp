;;; =====================================================================
;;;  MemoPRO_Instalar.lsp  -  MemoPRO 3.2.0
;;;  Instalación dentro del programa, SIN el bundle de AutoCAD:
;;;   - ZWCAD 2018 o posterior (inglés o español);
;;;   - AutoCAD 2018 o posterior cuando no se puede usar el bundle.
;;;  Uso (UNA sola vez):
;;;   1. Ejecute INSTALAR.bat (copia los archivos a %APPDATA%\MemoPRO).
;;;   2. En ZWCAD (o AutoCAD) escriba APPLOAD y cargue
;;;      %APPDATA%\MemoPRO\MemoPRO_Instalar.lsp
;;;      (o arrastre este archivo a la ventana del dibujo).
;;;  Agrega la carpeta a las rutas de soporte (y, en AutoCAD, a las de
;;;  confianza), carga el menú y el sistema. Desde entonces MemoPRO se
;;;  carga solo al abrir cada dibujo (lo carga el menú, con su .mnl).
;;;  Se puede repetir sin problema (por ejemplo, después de actualizar).
;;; =====================================================================
(vl-load-com)

(defun memoi:zwcad-p (/ app nombre)
  (setq app (vl-catch-all-apply 'vlax-get-acad-object nil)
        nombre (if (vl-catch-all-error-p app) nil (vl-catch-all-apply 'vla-get-FullName (list app))))
  (wcmatch (strcase (strcat (vl-princ-to-string (getvar "PRODUCT")) " "
                            (vl-princ-to-string (getvar "PROGRAM")) " "
                            (if (= (type nombre) 'STR) nombre "")))
           "*ZWCAD*,*ZWSOFT*"))

;; Carpeta de MemoPRO: la copia de INSTALAR.bat, la que ya está en las
;; rutas de soporte o la que indique el usuario
(defun memoi:carpeta (/ d f)
  (cond
    ((and (setq d (getenv "APPDATA"))
          (findfile (strcat d "\\MemoPRO\\MEMO_Cargador.lsp")))
     (strcat d "\\MemoPRO"))
    ((setq f (findfile "MEMO_Cargador.lsp"))
     (vl-filename-directory f))
    ((setq f (getfiled "MemoPRO: indique dónde está MEMO_Cargador.lsp" "" "lsp" 0))
     (if (= (strcase (vl-filename-base f)) "MEMO_CARGADOR") (vl-filename-directory f)))))

;; Agrega carpetas al final de las rutas de soporte (sin repetirlas)
(defun memoi:rutas (dirs / r)
  (setq r (vl-catch-all-apply
    '(lambda (/ files sp nuevo)
       (setq files (vla-get-Files (vla-get-Preferences (vlax-get-acad-object)))
             sp (vla-get-SupportPath files)
             nuevo sp)
       (foreach d dirs
         (if (not (vl-string-search (strcat ";" (strcase d) ";") (strcat ";" (strcase nuevo) ";")))
           (setq nuevo (strcat nuevo (if (= nuevo "") "" ";") d))))
       (if (/= nuevo sp) (vla-put-SupportPath files nuevo))
       T)
    nil))
  (not (vl-catch-all-error-p r)))

;; AutoCAD: carpeta de confianza (sin avisos de seguridad al cargar)
(defun memoi:confianza (d / tp)
  (setq tp (getvar "TRUSTEDPATHS"))
  (if (and (= (type tp) 'STR)
           (not (vl-string-search (strcase (strcat d "\\...")) (strcase tp))))
    (vl-catch-all-apply 'setvar (list "TRUSTEDPATHS" (strcat tp (if (= tp "") "" ";") d "\\...")))))

(defun c:MEMOPRO_INSTALAR (/ zw d)
  (setq zw (memoi:zwcad-p))
  (princ (strcat "\n=== Instalación de MemoPRO 3.2.0 en " (if zw "ZWCAD" "AutoCAD") " ==="))
  (cond
    ((and (not zw) memo:cargado memo:raiz (wcmatch (strcase memo:raiz) "*APPLICATIONPLUGINS*"))
     (princ "\nMemoPRO ya está instalado en AutoCAD con INSTALAR.bat (bundle): no hace falta este instalador."))
    ((not (setq d (memoi:carpeta)))
     (princ "\nNo se encontró MemoPRO. Ejecute primero INSTALAR.bat (copia los archivos a %APPDATA%\\MemoPRO)."))
    (T
     (princ (strcat "\nCarpeta: " d))
     (if (memoi:rutas (list d (strcat d "\\Iconos") (strcat d "\\Plantillas")))
       (princ "\nRutas de soporte: listas.")
       (princ (strcat "\n*** No se pudieron agregar las rutas de soporte. Agréguelas a mano en"
                      "\n    OPCIONES > Archivos > Rutas de búsqueda de archivos de soporte:"
                      "\n    " d "\n    " d "\\Iconos\n    " d "\\Plantillas")))
     (if (not zw) (memoi:confianza d))
     (setq memo:cargado nil)
     (load (strcat d "\\MEMO_Cargador.lsp"))
     (if memo:cargado
       (progn
         (c:MEMO_MENU)
         (princ "\n\nListo. MemoPRO se cargará solo al abrir cada dibujo.")
         (princ "\nEscriba MEMOPRO para ver todos los comandos.")
         (princ "\nSi al abrir otro dibujo no aparece 'MemoPRO listo', agregue MEMO_Cargador.lsp")
         (princ "\nal Conjunto de inicio (APPLOAD > Conjunto de inicio > Contenido)."))
       (princ "\n*** No se pudo cargar MEMO_Cargador.lsp. ***"))))
  (princ))

(c:MEMOPRO_INSTALAR)

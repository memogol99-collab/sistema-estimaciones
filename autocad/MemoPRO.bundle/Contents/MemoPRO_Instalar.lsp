;;; =====================================================================
;;;  MemoPRO_Instalar.lsp  -  MemoPRO 3.2.11
;;;  Instala, revisa y repara MemoPRO desde dentro del programa:
;;;   - ZWCAD 2018 o posterior: instalación (una sola vez);
;;;   - AutoCAD 2018 o posterior: si el menú o los comandos no cargan.
;;;  Uso:
;;;   1. Ejecute INSTALAR.bat.
;;;   2. Escriba APPLOAD y cargue este archivo (está en %APPDATA%\MemoPRO
;;;      y en el bundle), o arrástrelo a la ventana del dibujo.
;;;  Muestra qué hay instalado y qué está cargado, agrega la carpeta a las
;;;  rutas de soporte (y, en AutoCAD, a las de confianza, para que no pida
;;;  permiso al cargar), carga los comandos y el menú.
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

;; Versión de una copia (MEMO_VERSION.txt)
(defun memoi:version (d / f v)
  (if (and (setq f (findfile (strcat d "\\MEMO_VERSION.txt"))) (setq f (open f "r")))
    (progn (setq v (read-line f)) (close f)))
  (if v v "?"))

;; Copias que deja INSTALAR.bat, de la preferida a la última.
;;  AutoCAD: el bundle en Program Files (ubicación de confianza), en
;;  ProgramData y en el perfil del usuario; después %APPDATA%\MemoPRO.
;;  ZWCAD: %APPDATA%\MemoPRO.
(defun memoi:copias (zw / res)
  (foreach d (append
               (if (not zw)
                 (mapcar '(lambda (e)
                            (if (getenv e)
                              (strcat (getenv e) "\\Autodesk\\ApplicationPlugins\\MemoPRO.bundle\\Contents")))
                         '("ProgramFiles" "ProgramData" "APPDATA")))
               (list (if (getenv "APPDATA") (strcat (getenv "APPDATA") "\\MemoPRO"))))
    (if (and d (findfile (strcat d "\\MEMO_Cargador.lsp")))
      (setq res (cons d res))))
  (reverse res))

;; Si no hay copias de INSTALAR.bat: la que esté en las rutas de soporte o
;; la que indique el usuario
(defun memoi:otra-carpeta (/ f)
  (cond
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

;; Diagnóstico: qué hay instalado y qué está cargado
(defun memoi:diagnostico (zw copias / g f v)
  (princ (strcat "\nPrograma: " (if zw "ZWCAD" "AutoCAD") " (versión interna "
                 (vl-princ-to-string (getvar "ACADVER")) ")"))
  (if (not zw)
    (progn
      (setq v (getvar "SECURELOAD"))
      (princ (strcat "\nSECURELOAD = " (vl-princ-to-string v)
                     (if (eq v 2) "  (sólo carga LISP de carpetas de confianza)" "")))
      (setq v (getvar "APPAUTOLOAD"))
      (princ (strcat "\nAPPAUTOLOAD = " (vl-princ-to-string v)
                     (if (and (numberp v) (= 0 (logand v 2)))
                       "  (AutoCAD no carga los bundles al iniciar: escriba APPAUTOLOAD y ponga 14)"
                       "")))))
  (princ "\nCopias de MemoPRO:")
  (if copias
    (foreach d copias (princ (strcat "\n   " (memoi:version d) "  " d)))
    (princ "\n   ninguna en las carpetas de INSTALAR.bat"))
  (setq g (if zw "MemoPRO_ZW" "MemoPRO")
        f (vl-catch-all-apply
            '(lambda () (vla-get-MenuFileName (vla-Item (vla-get-MenuGroups (vlax-get-acad-object)) g)))
            nil))
  (princ (strcat "\nMenú " g ": " (if (= (type f) 'STR) (strcat "cargado desde " f) "NO cargado")))
  (princ (strcat "\nComandos (MEMO_Cargador): "
                 (if memo:cargado
                   (strcat "cargados, versión " (vl-princ-to-string memo:version)
                           ", carpeta " (vl-princ-to-string memo:raiz))
                   "NO cargados"))))

(defun c:MEMOPRO_INSTALAR (/ zw copias d res)
  (setq zw (memoi:zwcad-p)
        copias (memoi:copias zw))
  (princ (strcat "\n=== MemoPRO 3.2.11: instalación y revisión en " (if zw "ZWCAD" "AutoCAD") " ==="))
  (memoi:diagnostico zw copias)
  (setq d (if copias (car copias) (memoi:otra-carpeta)))
  (if (not d)
    (princ "\n\nNo se encontró MemoPRO. Ejecute primero INSTALAR.bat.")
    (progn
      (princ (strcat "\n\nSe usa la copia de: " d))
      (if (memoi:rutas (list d (strcat d "\\Iconos") (strcat d "\\Plantillas")))
        (princ "\nRutas de soporte: listas.")
        (princ (strcat "\n*** No se pudieron agregar las rutas de soporte. Agréguelas a mano en"
                       "\n    OPCIONES > Archivos > Rutas de búsqueda de archivos de soporte:"
                       "\n    " d "\n    " d "\\Iconos\n    " d "\\Plantillas")))
      (if (not zw)
        (progn
          (foreach c (if copias copias (list d)) (memoi:confianza c))
          (princ "\nCarpetas de confianza: listas (AutoCAD ya no pide permiso para cargar MemoPRO).")))
      (if (or (not memo:cargado) (/= memo:version "3.2.11"))
        (progn
          (setq memo:cargado nil memo:*dir-cargador* d)
          (setq res (vl-catch-all-apply 'load (list (strcat d "\\MEMO_Cargador.lsp"))))
          (if (vl-catch-all-error-p res)
            (princ (strcat "\n*** Error al cargar MEMO_Cargador.lsp: " (vl-catch-all-error-message res))))))
      (if memo:cargado
        (progn
          (c:MEMO_MENU)
          (princ "\n\nListo. Escriba MEMOPRO para ver todos los comandos.")
          (if zw
            (progn
              (princ "\nMemoPRO se cargará solo al abrir cada dibujo (lo carga el menú).")
              (princ "\nSi al abrir otro dibujo no aparece 'MemoPRO listo', agregue MEMO_Cargador.lsp")
              (princ "\nal Conjunto de inicio (APPLOAD > Conjunto de inicio > Contenido)."))
            (princ "\nAl volver a abrir AutoCAD debe aparecer 'MemoPRO 3.2.11 listo en AutoCAD'.")))
        (princ "\n*** No se pudieron cargar los comandos. Presione F2 y envíe una captura de este texto. ***"))))
  (princ))

(c:MEMOPRO_INSTALAR)

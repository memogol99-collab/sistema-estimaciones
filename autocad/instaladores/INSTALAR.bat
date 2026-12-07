@echo off
setlocal
title MemoPRO - Instalador
echo ============================================================
echo   MemoPRO - Instalacion para AutoCAD y ZWCAD (2018 o posterior)
echo ============================================================
echo.
set "ORIGEN=%~dp0MemoPRO.bundle"
if not exist "%ORIGEN%\PackageContents.xml" (
  echo No se encontro la carpeta MemoPRO.bundle junto a este archivo.
  echo Descomprima TODO el ZIP antes de ejecutar INSTALAR.bat
  pause
  exit /b 1
)
set "QUEDAN="

rem --- AutoCAD y ZWCAD deben estar cerrados
:cerrados
set "ABIERTO="
tasklist /FI "IMAGENAME eq acad.exe" 2>nul | find /I "acad.exe" >nul && set "ABIERTO=AutoCAD"
tasklist /FI "IMAGENAME eq ZWCAD.exe" 2>nul | find /I "zwcad.exe" >nul && set "ABIERTO=ZWCAD"
if defined ABIERTO (
  echo %ABIERTO% esta abierto. Guarde sus dibujos, cierrelo y presione una tecla.
  pause >nul
  goto cerrados
)

rem --- La ventana de administrador (/sistema) solo trabaja en Program Files:
rem     el perfil del usuario ya lo preparo la primera ventana.
if /i "%~1"=="/sistema" goto admin

rem --- Perfil del usuario (no necesita administrador). Se hace ANTES de pedir
rem     permisos: la ventana de administrador puede ser de otra cuenta y no
rem     veria las copias viejas de este usuario.
echo Perfil de usuario: quitando copias anteriores...
for %%B in ("MemoPRO.bundle" "MEMO_SISTEMA.bundle") do call :borrar "%APPDATA%\Autodesk\ApplicationPlugins\%%~B"
call :borrar "%APPDATA%\MemoPRO"
if defined QUEDAN (
  echo.
  echo   No se pudo borrar una copia anterior ^(ver arriba^). Cierre las ventanas
  echo   que tengan abierta esa carpeta y vuelva a ejecutar INSTALAR.bat.
  pause
)
rem     copia para ZWCAD y para reparar AutoCAD (MemoPRO_Instalar.lsp)
xcopy "%ORIGEN%\Contents" "%APPDATA%\MemoPRO\" /E /I /Q /Y >nul
if not exist "%APPDATA%\MemoPRO\MEMO_Cargador.lsp" (
  echo   ERROR al copiar a %APPDATA%\MemoPRO
  pause
)
echo.

rem --- Permisos de administrador: AutoCAD solo carga sin preguntar los LISP
rem     que estan en Program Files. Si no los tiene, Windows los pide.
net session >nul 2>&1
if %errorlevel%==0 goto admin
if /i "%~1"=="/usuario" goto usuario
echo Pidiendo permisos de administrador (responda Si en la ventana de Windows)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Start-Process -FilePath '%~f0' -ArgumentList '/sistema' -Verb RunAs -ErrorAction Stop } catch { exit 1 }"
if not errorlevel 1 exit /b 0
echo No se dieron permisos de administrador.
:usuario
set "DESTINO=%APPDATA%\Autodesk\ApplicationPlugins"
echo Se instala en su perfil de usuario. Al abrir AutoCAD le pedira permiso
echo para cargar los LISP de MemoPRO: elija "Cargar siempre".
goto seguir
:admin
set "DESTINO=%ProgramFiles%\Autodesk\ApplicationPlugins"
echo Ejecutando como administrador: se instala en Program Files
echo ^(ubicacion de confianza: AutoCAD no mostrara avisos de seguridad^).
:seguir
echo.
echo Quitando copias anteriores de Program Files y ProgramData...
for %%D in ("%ProgramFiles%\Autodesk\ApplicationPlugins" "%ProgramData%\Autodesk\ApplicationPlugins") do (
  for %%B in ("MemoPRO.bundle" "MEMO_SISTEMA.bundle") do call :borrar "%%~D\%%~B"
)
if defined QUEDAN (
  echo.
  echo   Queda una copia anterior que no se pudo borrar ^(ver arriba^).
  echo   Vuelva a ejecutar INSTALAR.bat y responda Si cuando Windows pida permiso.
  echo.
)
if not exist "%DESTINO%" mkdir "%DESTINO%"
xcopy "%ORIGEN%" "%DESTINO%\MemoPRO.bundle\" /E /I /Q /Y >nul
if not exist "%DESTINO%\MemoPRO.bundle\Contents\MEMO_Cargador.lsp" (
  echo ERROR al copiar los archivos a %DESTINO%\MemoPRO.bundle
  pause
  exit /b 1
)
echo.
echo Instalado para AutoCAD en: %DESTINO%\MemoPRO.bundle
if exist "%APPDATA%\MemoPRO\MEMO_Cargador.lsp" echo Copia para ZWCAD en:       %APPDATA%\MemoPRO

rem --- Copias puestas a mano dentro de AutoCAD (carpeta Support): no se borran
rem     solas (junto a ellas puede haber LISP del usuario), pero se avisan:
rem     junto con la nueva pueden trabar el arranque.
set "AMANO="
for /d %%A in ("%ProgramFiles%\Autodesk\AutoCAD *") do (
  for /f "delims=" %%F in ('dir /s /b "%%~A\Support\MEMO_Cargador.lsp" 2^>nul') do call :amano "%%~dpF." "%%~F"
)
echo.
echo ---------------------------- AUTOCAD ----------------------------
echo   1. Abra AutoCAD: debe decir "MemoPRO ... listo en AutoCAD" y aparecen las
echo      fichas MemoPRO Estimaciones, MemoPRO Topografia y MemoPRO Dibujo.
echo   2. Si dice "ATENCION, hay copias anteriores": quite las carpetas que indica.
echo   3. Una sola vez: MEMO_QUITAR_ANTERIOR y quite los LISP viejos de APPLOAD ^> Conjunto de inicio.
echo   4. Si los comandos o el menu no cargan: escriba APPLOAD y cargue
echo      %%APPDATA%%\MemoPRO\MemoPRO_Instalar.lsp  ^(revisa y repara^).
echo.
echo ---------------------------- ZWCAD ------------------------------
echo   Solo la primera vez (las actualizaciones ya no lo necesitan):
echo   1. Abra ZWCAD y escriba APPLOAD
echo   2. Cargue el archivo:  %%APPDATA%%\MemoPRO\MemoPRO_Instalar.lsp
echo      ^(o arrastrelo a la ventana del dibujo^)
echo   3. Aparece el menu MemoPRO arriba. Escriba MEMOPRO para ver todos los comandos.
echo.
pause
exit /b 0

rem --- Borra una carpeta (tambien si tiene archivos de solo lectura) e informa
:borrar
if not exist "%~1" exit /b 0
attrib -r -s -h "%~1\*" /s /d >nul 2>&1
rmdir /s /q "%~1" 2>nul
if exist "%~1" (
  echo   NO se pudo borrar: %~1
  set "QUEDAN=1"
) else (
  echo   Borrada: %~1
)
exit /b 0

rem --- Informa una copia puesta a mano en Support (recibe su carpeta y su cargador)
:amano
set "CARPETA=%~f1"
rem bundle copiado a mano: se quita el .bundle completo, no solo Contents
for %%P in ("%CARPETA%") do if /i "%%~nxP"=="Contents" set "CARPETA=%%~dpP."
for %%P in ("%CARPETA%") do set "CARPETA=%%~fP"
rem suelto en Support: se quita el archivo, nunca la carpeta de AutoCAD
for %%P in ("%CARPETA%") do if /i "%%~nxP"=="Support" set "CARPETA=%~2"
if not defined AMANO (
  echo.
  echo ATENCION: hay copias viejas de MemoPRO o MEMO SISTEMA dentro de AutoCAD.
  echo Pueden dejarlo detenido en el logo al abrir. Con AutoCAD cerrado, saque
  echo esto de ahi ^(muevalo, por ejemplo, al Escritorio; no lo borre si guardo
  echo ahi LISP suyos^):
)
set "AMANO=1"
echo   %CARPETA%
exit /b 0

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

rem --- Permisos de administrador: AutoCAD solo carga sin preguntar los LISP
rem     que estan en Program Files. Si no los tiene, Windows los pide.
net session >nul 2>&1
if %errorlevel%==0 goto admin
if /i "%~1"=="/usuario" goto usuario
echo Pidiendo permisos de administrador (responda Si en la ventana de Windows)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Start-Process -FilePath '%~f0' -Verb RunAs -ErrorAction Stop } catch { exit 1 }"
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

echo Quitando copias anteriores (MemoPRO y MEMO_SISTEMA)...
set "QUEDAN="
for %%D in ("%APPDATA%\Autodesk\ApplicationPlugins" "%ProgramFiles%\Autodesk\ApplicationPlugins" "%ProgramData%\Autodesk\ApplicationPlugins") do (
  for %%B in ("MemoPRO.bundle" "MEMO_SISTEMA.bundle") do (
    if exist "%%~D\%%~B" (
      rmdir /s /q "%%~D\%%~B" 2>nul
      if exist "%%~D\%%~B" (
        echo   NO se pudo borrar: %%~D\%%~B
        set "QUEDAN=1"
      ) else (
        echo   Borrada: %%~D\%%~B
      )
    )
  )
)
if defined QUEDAN (
  echo.
  echo   Queda una copia anterior que requiere permisos de administrador.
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

rem --- Copia para ZWCAD (y para reparar AutoCAD): no necesita administrador
set "ZWDEST=%APPDATA%\MemoPRO"
if exist "%ZWDEST%" rmdir /s /q "%ZWDEST%" 2>nul
xcopy "%ORIGEN%\Contents" "%ZWDEST%\" /E /I /Q /Y >nul
if exist "%ZWDEST%\MEMO_Cargador.lsp" (
  echo Copia para ZWCAD en:       %ZWDEST%
) else (
  echo ERROR al copiar a %ZWDEST%
)
echo.
echo ---------------------------- AUTOCAD ----------------------------
echo   1. Abra AutoCAD: debe decir "MemoPRO ... listo en AutoCAD" y aparecen las
echo      fichas MemoPRO Estimaciones, MemoPRO Topografia y MemoPRO Dibujo.
echo   2. Una sola vez: MEMO_QUITAR_ANTERIOR y quite los LISP viejos de APPLOAD ^> Conjunto de inicio.
echo   3. Si los comandos o el menu no cargan: escriba APPLOAD y cargue
echo      %ZWDEST%\MemoPRO_Instalar.lsp  ^(revisa y repara^).
echo.
echo ---------------------------- ZWCAD ------------------------------
echo   Solo la primera vez (las actualizaciones ya no lo necesitan):
echo   1. Abra ZWCAD y escriba APPLOAD
echo   2. Cargue el archivo:  %ZWDEST%\MemoPRO_Instalar.lsp
echo      ^(o arrastrelo a la ventana del dibujo^)
echo   3. Aparece el menu MemoPRO arriba. Escriba MEMOPRO para ver todos los comandos.
echo.
pause

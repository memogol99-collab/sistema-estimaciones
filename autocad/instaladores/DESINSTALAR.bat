@echo off
setlocal
title GeoMar - Desinstalar
set "QUEDAN="
rem --- La ventana de administrador (/sistema) solo borra Program Files y ProgramData
if /i "%~1"=="/sistema" goto cerrados
echo En ZWCAD, ANTES de continuar: escriba MENUUNLOAD, elija GeoMar_ZW (y MemoPRO_ZW si sigue) y presione Descargar.
echo Despues cierre AutoCAD y ZWCAD.
pause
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
if /i "%~1"=="/sistema" goto sistema

rem --- Perfil del usuario (antes de pedir permisos: la ventana de
rem     administrador puede ser de otra cuenta)
for %%B in ("GeoMar.bundle" "MemoPRO.bundle" "MEMO_SISTEMA.bundle") do call :borrar "%APPDATA%\Autodesk\ApplicationPlugins\%%~B"
call :borrar "%APPDATA%\MemoPRO"
call :borrar "%APPDATA%\GeoMar"

rem --- Program Files y ProgramData: necesitan permisos de administrador
set "HAY="
for %%D in ("%ProgramFiles%\Autodesk\ApplicationPlugins" "%ProgramData%\Autodesk\ApplicationPlugins") do (
  for %%B in ("GeoMar.bundle" "MemoPRO.bundle" "MEMO_SISTEMA.bundle") do if exist "%%~D\%%~B" set "HAY=1"
)
if not defined HAY goto fin
net session >nul 2>&1
if %errorlevel%==0 goto sistema
echo Pidiendo permisos de administrador para borrar la copia de Program Files...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Start-Process -FilePath '%~f0' -ArgumentList '/sistema' -Verb RunAs -ErrorAction Stop } catch { exit 1 }"
if not errorlevel 1 exit /b 0
echo No se dieron permisos de administrador: la copia de Program Files sigue instalada.
goto fin
:sistema
for %%D in ("%ProgramFiles%\Autodesk\ApplicationPlugins" "%ProgramData%\Autodesk\ApplicationPlugins") do (
  for %%B in ("GeoMar.bundle" "MemoPRO.bundle" "MEMO_SISTEMA.bundle") do call :borrar "%%~D\%%~B"
)
:fin
echo Listo. Su configuracion ^(MEMO_CONFIG^) queda guardada por si vuelve a instalar.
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
  echo   Eliminado: %~1
)
exit /b 0

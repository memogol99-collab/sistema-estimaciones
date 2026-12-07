@echo off
setlocal
title MemoPRO - Desinstalar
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
:admin
echo En ZWCAD, ANTES de continuar: escriba MENUUNLOAD, elija MemoPRO_ZW y presione Descargar.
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
for %%D in ("%ProgramFiles%\Autodesk\ApplicationPlugins" "%APPDATA%\Autodesk\ApplicationPlugins" "%ProgramData%\Autodesk\ApplicationPlugins") do (
  for %%B in ("MemoPRO.bundle" "MEMO_SISTEMA.bundle") do (
    if exist "%%~D\%%~B" (
      rmdir /s /q "%%~D\%%~B" 2>nul
      if exist "%%~D\%%~B" (echo NO se pudo borrar: %%~D\%%~B) else (echo Eliminado: %%~D\%%~B)
    )
  )
)
if exist "%APPDATA%\MemoPRO" (
  rmdir /s /q "%APPDATA%\MemoPRO" && echo Eliminado: %APPDATA%\MemoPRO
)
echo Listo. Su configuracion ^(MEMO_CONFIG^) queda guardada por si vuelve a instalar.
pause

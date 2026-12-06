@echo off
setlocal
title MemoPRO - Desinstalar
echo En ZWCAD, ANTES de continuar: escriba MENUUNLOAD, elija MemoPRO_ZW y presione Descargar.
echo Despues cierre AutoCAD y ZWCAD.
pause
for %%D in ("%ProgramFiles%\Autodesk\ApplicationPlugins" "%APPDATA%\Autodesk\ApplicationPlugins" "%ProgramData%\Autodesk\ApplicationPlugins") do (
  for %%B in ("MemoPRO.bundle" "MEMO_SISTEMA.bundle") do (
    if exist "%%~D\%%~B" (
      rmdir /s /q "%%~D\%%~B" && echo Eliminado: %%~D\%%~B
    )
  )
)
if exist "%APPDATA%\MemoPRO" (
  rmdir /s /q "%APPDATA%\MemoPRO" && echo Eliminado: %APPDATA%\MemoPRO
)
echo Listo. Su configuracion ^(MEMO_CONFIG^) queda guardada por si vuelve a instalar.
pause

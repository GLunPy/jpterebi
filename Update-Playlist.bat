@echo off
chcp 65001 >nul
setlocal
title Japanese-IPTV - Actualizar listas
cd /d "%~dp0"

echo ============================================================
echo  Japanese-IPTV  -  Actualizador de listas
echo ============================================================
echo.

set PYCMD=
where python >nul 2>nul && set PYCMD=python
if not defined PYCMD (
  where py >nul 2>nul && set PYCMD=py -3
)
if not defined PYCMD (
  echo [ERROR] No se encontro Python 3 en el PATH.
  echo Instala Python 3 desde https://www.python.org/ y volve a intentar.
  echo.
  pause
  exit /b 1
)

echo Usando: %PYCMD%
echo.
%PYCMD% "%~dp0Update-Playlist.py" %*

echo.
echo ============================================================
echo  Listo. Abri Japan-Best.m3u con VLC.
echo ============================================================
pause
endlocal

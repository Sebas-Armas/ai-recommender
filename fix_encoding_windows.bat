@echo off
REM ===== SOLUCION DEFINITIVA ENCODING WINDOWS =====
echo Configurando encoding UTF-8 para Python...

REM SOLUCION 2: Variable de entorno permanente
setx PYTHONIOENCODING "utf-8"
setx PYTHONUTF8 "1"

REM SOLUCION 3: Configurar code page UTF-8
chcp 65001

echo.
echo ========================================
echo ENCODING CONFIGURADO PERMANENTEMENTE
echo ========================================
echo.
echo Variables establecidas:
echo   PYTHONIOENCODING=utf-8
echo   PYTHONUTF8=1
echo   Code Page=65001 (UTF-8)
echo.
echo IMPORTANTE: Reinicia PowerShell/CMD para que surta efecto
echo.
pause
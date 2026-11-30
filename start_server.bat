@echo off
title BG Eraser - Background Removal & Photo Retouching
color 1F

echo ==========================================
echo BG Eraser - Aplicacion Local de IA
echo ==========================================
echo.

echo 1. Verificando entorno...
python --version
echo.

echo 2. Verificando modulo withoutbg...
python -c "import withoutbg; print('withoutbg: OK')"
echo.

echo 3. Iniciando servidor Flask...
echo.
echo La aplicacion se levantara en: http://127.0.0.1:5000
echo.
echo Precione Ctrl+C para detener el servidor
echo.

python app.py

echo.
echo Servidor detenido.
pause
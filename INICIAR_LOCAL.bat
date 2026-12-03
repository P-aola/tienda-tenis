@echo off
setlocal
cd /d "%~dp0"
set DATABASE_MODE=local
set COOKIE_SECURE=false
if not exist ".venv\Scripts\python.exe" (
    echo Creando entorno virtual de Sneaker Store...
    py -m venv .venv
    if errorlevel 1 goto error
)
.venv\Scripts\python.exe -c "import flask, pymongo, dotenv, qrcode" >nul 2>&1
if errorlevel 1 (
    echo Instalando dependencias de Sneaker Store...
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 goto error
)
echo.
echo Iniciando Sneaker Store en modo local SQLite...
echo Admin: paolaloli / 9
echo Abre http://127.0.0.1:5000
.venv\Scripts\python.exe app.py
goto end
:error
echo.
echo No se pudo preparar el entorno. Revisa que Python este instalado y disponible como py.
pause
:end
endlocal

@echo off
cd /d %~dp0
py -3 -m venv .venv || goto :e
.venv\Scripts\python -m pip install -r requirements.txt || goto :e
echo Instalado.
pause
exit /b
:e
echo Falhou. Instale o Python 3.12+ de python.org.
pause

@echo off
cd /d %~dp0
.venv\Scripts\python tests.py || goto :e
.venv\Scripts\python tools\version_info.py || goto :e
.venv\Scripts\pyinstaller --noconfirm --onefile --windowed --name AstralRecorder --version-file version_info.txt --icon assets\icon.ico --add-data "assets;assets" main.py || goto :e
echo Pronto: dist\AstralRecorder.exe
pause
exit /b
:e
echo Falha na compilacao.
pause

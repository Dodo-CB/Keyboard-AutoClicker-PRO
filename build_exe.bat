@echo off
cd /d "%~dp0"
echo ========================================
echo   Auto-Clicker Pro EXE Builder
echo ========================================
echo.

echo [1/4] Installiere benoetigte Pakete...
py -m pip install -r requirements.txt pyinstaller pillow --quiet || goto :fehler

echo [2/4] Pruefe Icon...
if not exist icon.ico (
    echo Icon nicht gefunden, erstelle Standard-Icon...
    py create_icon.py || goto :fehler
) else (
    echo Eigenes Icon gefunden, ueberspringe Erstellung
)

echo [3/4] Erstelle EXE-Datei...
py -m PyInstaller --noconfirm --onefile --windowed --icon=icon.ico --add-data "ui;ui" --add-data "icon.ico;." --name "Keyboard-AutoClicker" keyboard_autoclicker.py || goto :fehler

echo [4/4] Aufraeumen...
if exist build rmdir /s /q build
if exist __pycache__ rmdir /s /q __pycache__

echo.
echo ========================================
echo   BUILD ERFOLGREICH!
echo ========================================
echo.
echo Die EXE-Datei findest du hier:
echo   dist\Keyboard-AutoClicker.exe
echo.
pause
exit /b 0

:fehler
echo.
echo BUILD FEHLGESCHLAGEN. Die Fehlermeldung steht oben.
echo.
pause
exit /b 1

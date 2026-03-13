@echo off
echo ========================================
echo   Keyboard Auto-Clicker EXE Builder
echo ========================================
echo.

echo [1/4] Installiere benoetigte Pakete...
py -m pip install pyinstaller pillow --quiet

echo [2/4] Pruefe Icon...
if not exist icon.ico (
    echo Icon nicht gefunden, erstelle Standard-Icon...
    py create_icon.py
) else (
    echo Eigenes Icon gefunden, ueberspringe Erstellung
)

echo [3/4] Erstelle EXE-Datei...
py -m PyInstaller --onefile --windowed --icon=icon.ico --name "Keyboard-AutoClicker" keyboard_autoclicker.py

echo [4/4] Aufraeumen...
rmdir /s /q build
rmdir /s /q __pycache__

echo.
echo ========================================
echo   BUILD ERFOLGREICH!
echo ========================================
echo.
echo Die EXE-Datei findest du hier:
echo   dist\Keyboard-AutoClicker.exe
echo.
pause

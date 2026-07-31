@echo off
echo ===================================================
echo Building AI-Chess-Assistant Windows Executable
echo ===================================================

python -m pip install pyinstaller
if %ERRORLEVEL% NEQ 0 (
    echo Failed to install PyInstaller.
    exit /b %ERRORLEVEL%
)

echo.
echo Running PyInstaller...
python -m PyInstaller build_exe.spec --noconfirm

if %ERRORLEVEL% NEQ 0 (
    echo Build failed!
    exit /b %ERRORLEVEL%
)

echo.
echo Packaging build folder into ZIP...
powershell -Command "Compress-Archive -Path 'dist/AI-Chess-Assistant/*' -DestinationPath 'AI-Chess-Assistant-v1.0-Windows.zip' -Force"

echo.
echo ===================================================
echo SUCCESS! Executable created at:
echo dist\AI-Chess-Assistant\AI-Chess-Assistant.exe
echo.
echo ZIP archive for GitHub Releases created at:
echo AI-Chess-Assistant-v1.0-Windows.zip
echo ===================================================

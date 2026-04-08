@echo off
cd /d "C:\Users\jangans\Programming\Aktien 2"

echo.
echo ====================================
echo  GitHub Upload
echo ====================================
echo.

REM Alte .git Daten loeschen (frischer Start)
echo Alte Git-Daten werden geloescht...
rmdir /s /q .git 2>nul

REM Neu starten
git init
git config user.email "user@example.com"
git config user.name "Developer"

echo Dateien werden hinzugefuegt...
git add .

echo Commit wird erstellt...
git commit -m "Initial commit: Aktienmarkt-Analyse System"

echo Branch wird erstellt...
git branch -M main

echo.
set /p username="GitHub Username: "
echo.
set /p token="GitHub Token: "
echo.

echo Repository wird verbunden...
git remote add origin https://github.com/%username%/Aktienmarkt_Analyse.git

echo Uploading zu GitHub (force)...
git push -u https://%token%@github.com/%username%/Aktienmarkt_Analyse.git main --force

echo.
echo FERTIG!
echo URL: https://github.com/%username%/Aktienmarkt_Analyse
echo.
pause

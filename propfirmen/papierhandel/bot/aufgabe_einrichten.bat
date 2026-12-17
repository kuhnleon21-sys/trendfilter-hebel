@echo off
REM Richtet die Windows-Aufgabe ein: "bot.py lauf" alle 5 Minuten, Montag bis Freitag.
REM Einmal per Doppelklick starten. Entfernen: aufgabe_entfernen.bat
cd /d "%~dp0"
set "PY="
for /f "delims=" %%p in ('where pythonw 2^>nul') do if not defined PY set "PY=%%p"
if not defined PY for /f "delims=" %%p in ('where python 2^>nul') do if not defined PY set "PY=%%p"
if not defined PY (
  echo Python wurde nicht gefunden. Bitte Python installieren und "Add python.exe to PATH" anhaken.
  pause
  exit /b 1
)
schtasks /Create /F /TN "Propchallenge91Bot" /SC WEEKLY /D MON,TUE,WED,THU,FRI /ST 00:00 /RI 5 /DU 23:55 /TR "\"%PY%\" \"%~dp0bot.py\" lauf"
echo.
echo Fertig. Die Aufgabe "Propchallenge91Bot" startet den Bot Mo-Fr alle 5 Minuten.
echo Protokoll: ..\journal\bot.log
pause

@echo off
rem  VisioCaisse - par Reda OUZIDANE
rem  La meme chose que VisioCaisse.exe, pour un ordinateur qui refuse les programmes non signes.
setlocal
title VisioCaisse
cd /d "%~dp0.."
if not exist "station\main.py" echo ARRET : il faut d'abord extraire tout le ZIP.& goto fin
set "ID="
for /f "usebackq delims=" %%L in ("composants\windows.txt") do if not defined ID set "ID=%%L"
set "MOTEUR=%LocalAppData%\VisioCaisse\moteur-%ID:~0,10%"
if exist "%MOTEUR%\pret.txt" goto pret
echo Premiere installation : quelques minutes, sans internet. Ne pas fermer cette fenetre.
if exist "%MOTEUR%" rmdir /s /q "%MOTEUR%"
if exist "%MOTEUR%.tmp" rmdir /s /q "%MOTEUR%.tmp"
mkdir "%MOTEUR%.tmp"
"%SystemRoot%\System32\tar.exe" -xf "composants\windows.zip" -C "%MOTEUR%.tmp"
if errorlevel 1 echo ARRET : place insuffisante sur le disque, ou fichier composants\windows.zip abime.& goto fin
"%MOTEUR%.tmp\python.exe" -X utf8 -c "import cv2, torch, openvino, fastapi"
if errorlevel 1 echo ARRET : un composant ne se charge pas. Windows N ou Server : ajouter Media Foundation, redemarrer, puis relancer.& goto fin
move "%MOTEUR%.tmp" "%MOTEUR%" >nul
echo pret> "%MOTEUR%\pret.txt"
:pret
set "PYTHONNOUSERSITE=1"
set "STATION_DOSSIER=%CD%\mes-donnees"
if not exist "mes-donnees" mkdir "mes-donnees"
if not exist "mes-donnees\config.json" copy "station\config.json" "mes-donnees\config.json" >nul
echo La station demarre. Garder cette fenetre ouverte : la fermer arrete la station.
cd station
"%MOTEUR%\python.exe" -X utf8 main.py
:fin
echo.
pause

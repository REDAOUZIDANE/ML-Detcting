@echo off
rem  VisioCaisse - par Reda OUZIDANE
rem  Double-cliquer sur ce fichier. La premiere fois, il installe tout, puis il ouvre la station.
rem  Avec le dossier "outils" a cote de lui, internet n'est pas necessaire. Sans ce dossier, il telecharge tout.
rem  Il pose aussi une icone VisioCaisse sur le bureau. Les fois suivantes, cliquer sur cette icone.
setlocal
title VisioCaisse
cd /d "%~dp0"
set PYTHONUTF8=1
set "VPY=env\Scripts\python.exe"
set "VERSION=3.14.3"
set "BIBLIO=import cv2, numpy, fastapi, uvicorn, pypylon, cv2_enumerate_cameras, openpyxl"
set "AUTRES=import zxingcpp, viva_genicam, openvino, segno, harvesters, cryptography"
set "VERSIONS=314 313 312"
set "SOURCE=--retries 1 --timeout 15"
set "SIGNE=$s = Get-AuthenticodeSignature -LiteralPath $env:FICHIER; if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch $env:AUTEUR) { exit 1 }"
set "LOT="
if exist "outils\python-%VERSION%-amd64.exe" set "LOT=oui"
if defined LOT set "VERSIONS=314"
if defined LOT set "SOURCE=--no-index --find-links outils"
set "BONNE=import sys; sys.exit(not ('%%d%%d' %% sys.version_info[:2] in '%VERSIONS%'.split() and sys.maxsize > 2**32))"

rem  VisioCaisse.exe a repris les photos et les comptes de ce dossier ? Alors ouvrir VisioCaisse.exe : un seul historique.
set "REPRISE="
set "SUITE="
for /f "tokens=2,*" %%A in ('reg query "HKCU\Software\VisioCaisse" /v reprise 2^>nul ^| find "REG_SZ"') do set "REPRISE=%%B"
for /f "tokens=2,*" %%A in ('reg query "HKCU\Software\VisioCaisse" /v donnees 2^>nul ^| find "REG_SZ"') do set "SUITE=%%~dpB"
if defined REPRISE if defined SUITE if /i "%REPRISE%"=="%CD%" if exist "%SUITE%VisioCaisse.exe" start "" "%SUITE%VisioCaisse.exe"& exit /b 0

if not exist main.py goto incomplet
"%VPY%" -c "%BIBLIO%" >nul 2>&1
if not errorlevel 1 goto outils_ia

echo Premiere installation : quelques minutes. Ne pas fermer cette fenetre.
if defined LOT echo Tout est dans le dossier "outils" : internet n'est pas necessaire.
echo.
echo 1/4  Python
if exist "%SystemRoot%\System32\msvcp140_1.dll" goto python
echo      Composants Microsoft Visual C++ : si Windows demande une autorisation, cliquer sur Oui.
set "AUTEUR=Microsoft Corporation"
set "FICHIER=%TEMP%\vc_redist.x64.exe"
if exist "outils\vc_redist.x64.exe" copy /y "outils\vc_redist.x64.exe" "%FICHIER%" >nul
if not exist "outils\vc_redist.x64.exe" curl.exe -f -L -s -S -o "%FICHIER%" "https://aka.ms/vs/17/release/vc_redist.x64.exe"
if errorlevel 1 goto internet
powershell -NoProfile -Command "%SIGNE%"
if errorlevel 1 goto signature
"%FICHIER%" /install /quiet /norestart
del "%FICHIER%" >nul 2>&1

:python
call :chercher
if defined PY goto python_pret
echo      Installation de Python %VERSION%...
set "AUTEUR=Python Software Foundation"
set "FICHIER=%TEMP%\python-%VERSION%-amd64.exe"
if defined LOT copy /y "outils\python-%VERSION%-amd64.exe" "%FICHIER%" >nul
if not defined LOT curl.exe -f -L -s -S -o "%FICHIER%" "https://www.python.org/ftp/python/%VERSION%/python-%VERSION%-amd64.exe"
if errorlevel 1 goto internet
powershell -NoProfile -Command "%SIGNE%"
if errorlevel 1 goto signature
"%FICHIER%" /quiet InstallAllUsers=0 Include_launcher=0 Include_test=0 PrependPath=0
del "%FICHIER%" >nul 2>&1
call :chercher
if not defined PY goto python_absent

:python_pret
echo      %PY%
echo 2/4  Preparation du dossier env
"%PY%" -m venv --clear env
if errorlevel 1 goto env_impossible
echo 3/4  Bibliotheques
"%VPY%" -m pip install --disable-pip-version-check -q %SOURCE% -r requirements.txt
if errorlevel 1 goto internet
"%VPY%" -c "%BIBLIO%"
if errorlevel 1 goto biblio

:outils_ia
"%VPY%" -c "from base import station_allumee; import sys; sys.exit(3 if station_allumee() else 0)" >nul 2>&1
if errorlevel 3 goto icone
"%VPY%" -c "%AUTRES%" >nul 2>&1
if not errorlevel 1 goto ia
echo      Nouvelles bibliotheques : badges, cameras industrielles, vitesse sans carte graphique...
"%VPY%" -m pip install --disable-pip-version-check -q %SOURCE% -r requirements.txt

:ia
"%VPY%" -c "import importlib.util as u, sys; sys.exit(not (u.find_spec('torch') and u.find_spec('torchvision')))" >nul 2>&1
if not errorlevel 1 goto carte
echo 4/4  Intelligence artificielle
"%VPY%" -m pip install --disable-pip-version-check -q %SOURCE% -r requirements-ia.txt
if errorlevel 1 echo      Pas installee. La station s'ouvre, mais l'IA ne cherchera pas les defauts : relancer avec internet.

:carte
rem  Avec une carte graphique NVIDIA, l'IA va plus vite. Avec le dossier "outils", c'est au choix : CARTE-GRAPHIQUE.bat.
if defined LOT if not defined CARTE goto icone
where nvidia-smi >nul 2>&1
if errorlevel 1 goto icone
"%VPY%" -c "from importlib.metadata import version as v; import sys; sys.exit('+cu' not in v('torch'))" >nul 2>&1
if not errorlevel 1 goto icone
echo Carte graphique NVIDIA trouvee, ce n'est pas obligatoire : ses outils pour l'IA ^(environ 2,2 Go, une seule fois, 5 a 30 minutes^). Ne pas fermer cette fenetre.
"%VPY%" -m pip install --disable-pip-version-check --retries 1 --timeout 15 -r requirements-nvidia.txt 2>"%TEMP%\visiocaisse-carte.txt"
if errorlevel 1 echo      Pas installes. La station marche quand meme, plus lentement : relancer avec internet. Details : %TEMP%\visiocaisse-carte.txt

:icone
if defined SANS_ICONE goto demarrer
powershell -NoProfile -Command "$l = Join-Path ([Environment]::GetFolderPath('Desktop')) 'VisioCaisse.lnk'; $s = (New-Object -ComObject WScript.Shell).CreateShortcut($l); $b = Join-Path (Get-Location) 'DEMARRER.bat'; if ($s.TargetPath -ne $b) { $s.TargetPath = $b; $s.WorkingDirectory = (Get-Location).Path; $s.IconLocation = Join-Path (Get-Location) 'static\visiocaisse.ico'; $s.Save(); '     Icone VisioCaisse posee sur le bureau.' }" 2>nul
echo.

:demarrer
"%VPY%" -c "import sys, webbrowser; from base import CONFIG, station_allumee; o = station_allumee(); o and webbrowser.open('http://localhost:%%d/' %% CONFIG['port']); sys.exit(3 if o else 0)"
if errorlevel 3 goto deja
echo La station demarre. Garder cette fenetre ouverte : la fermer arrete la station.
echo.
"%VPY%" main.py %*
echo.
echo La station est arretee.
pause
exit /b 0

:chercher
set "PY="
for %%V in (%VERSIONS%) do for %%P in ("%LocalAppData%\Programs\Python\Python%%V\python.exe" "%ProgramFiles%\Python%%V\python.exe") do if not defined PY if exist %%P set "PY=%%~P"
if defined PY goto :eof
for /f "delims=" %%P in ('where python 2^>nul') do if not defined PY call :essayer "%%P"
goto :eof

:essayer
"%~1" -c "%BONNE%" >nul 2>&1
if not errorlevel 1 set "PY=%~1"
goto :eof

:deja
echo La station tourne deja. La page s'ouvre dans le navigateur.
exit /b 0

:incomplet
echo ARRET : main.py est absent. Copier tout le dossier de la station, pas seulement ce fichier.
goto fin
:internet
if defined LOT echo ARRET : une bibliotheque manque dans le dossier "outils". Extraire de nouveau tout le ZIP, puis relancer ce fichier.
if not defined LOT echo ARRET : telechargement impossible. Verifier internet, puis relancer ce fichier.
goto fin
:signature
echo ARRET : %FICHIER% n'est pas signe par %AUTEUR%. Il n'a pas ete installe.
del "%FICHIER%" >nul 2>&1
goto fin
:python_absent
echo ARRET : Python ne s'est pas installe. L'installer a la main depuis https://www.python.org/downloads/ puis relancer ce fichier.
goto fin
:env_impossible
echo ARRET : dossier env impossible a creer. Fermer la station si elle tourne, et verifier le droit d'ecrire dans ce dossier.
goto fin
:biblio
echo ARRET : une bibliotheque ne se charge pas (message ci-dessus).
echo Sur Windows Server, ouvrir PowerShell en administrateur, taper :
echo    Install-WindowsFeature Server-Media-Foundation
echo puis redemarrer l'ordinateur et relancer ce fichier.
:fin
echo.
pause
exit /b 1

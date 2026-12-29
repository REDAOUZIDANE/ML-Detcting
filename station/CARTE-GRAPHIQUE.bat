@echo off
rem  AU CHOIX : seulement pour un ordinateur avec une carte graphique NVIDIA et internet.
rem  Telecharge ses outils (environ 2,2 Go, une seule fois), puis ouvre la station. L'IA repond plus vite.
rem  Fermer d'abord la station si elle tourne.
set CARTE=1
call "%~dp0DEMARRER.bat" %*

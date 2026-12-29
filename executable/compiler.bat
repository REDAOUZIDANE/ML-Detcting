@echo off
rem  Fabrique VisioCaisse.exe avec le compilateur C# deja present dans Windows. Rien a installer.
cd /d "%~dp0"
set "R=/r:System.dll /r:System.Core.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.Management.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll"
"%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /out:VisioCaisse.exe /win32icon:..\station\static\visiocaisse.ico /win32manifest:VisioCaisse.manifest /resource:voiture.jpg,voiture.jpg %R% VisioCaisse.cs
if errorlevel 1 pause

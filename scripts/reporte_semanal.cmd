@echo off
rem Informe semanal (Programador de tareas de Windows, lunes 08:00). Sin navegador: si el token falla deja canales\reportes\ALERTA.json
cd /d "C:\Users\howar\Desktop\APPS\MIS APPS\vidstudio-ai"
set PYTHONIOENCODING=utf-8
if not exist canales\reportes mkdir canales\reportes
echo ==== %DATE% %TIME% >> canales\reportes\cron.log
"C:\Python313\python.exe" reporte.py --no-interactivo >> canales\reportes\cron.log 2>&1

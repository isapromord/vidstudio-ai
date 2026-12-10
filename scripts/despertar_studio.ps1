# Lo lanza la tarea de Windows "VidStudio-despertar-studio" (despierta el PC si está suspendido):
#   diario 18:30 -> tarea de Claude "studio-pasos-manuales-mente-observadora" (18:39)
#   lunes y jueves 09:00 -> piloto automático de Claude (09:09). El informe de las 08:00 (VidStudio-reporte) también despierta.
# Abre la app de Claude si no está abierta y mantiene el PC despierto 45 min.
Add-Type -Namespace W -Name P -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);'
[W.P]::SetThreadExecutionState([uint32]2147483649) | Out-Null   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
if (-not (Get-Process -Name Claude -ErrorAction SilentlyContinue | Where-Object { $_.Path -like '*WindowsApps*' })) {
    Start-Process "shell:AppsFolder\Claude_pzs8sxrjxfjjc!Claude"
}
Start-Sleep -Seconds 2700
[W.P]::SetThreadExecutionState([uint32]2147483648) | Out-Null   # ES_CONTINUOUS: vuelve al comportamiento normal

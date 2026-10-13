param(
    [string]$RuntimeSource = (Join-Path (Split-Path $PSScriptRoot -Parent) '..\tools\runtime_validation\bin')
)
$ErrorActionPreference = 'Stop'
$workspace = Split-Path $PSScriptRoot -Parent
$destination = Join-Path $workspace 'mvp\addons\spine_runtime\windows'
$sourceDll = Join-Path $RuntimeSource 'windows\libspine_godot.windows.template_release.x86_64.dll'
if (-not (Test-Path -LiteralPath $sourceDll)) {
    throw "Spine 4.2 Godot GDExtension DLL not found: $sourceDll. Pass -RuntimeSource with the folder containing windows\libspine_godot.windows.template_release.x86_64.dll."
}
New-Item -ItemType Directory -Force -Path $destination | Out-Null
Copy-Item -LiteralPath $sourceDll -Destination (Join-Path $destination 'libspine_godot.windows.template_release.x86_64.dll')
Write-Output "Installed local Spine runtime in $destination"

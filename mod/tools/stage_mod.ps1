param(
    [switch]$Install,
    [string]$RepoRoot = (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent),
    [string]$Godot = 'E:\Projects\STS NSFW\tools\godot-spine-4.2-4.5.1\editor\Godot_v4.5.1-stable_win64.exe',
    [string]$BuilderProject = 'E:\Projects\STS NSFW\tools\pck_builder',
    [string]$LiveDir = 'E:\SteamLibrary\steamapps\common\Slay the Spire 2\mods\JieXushengMechaKnight'
)

$ErrorActionPreference = 'Stop'
$mod = Join-Path $RepoRoot 'mod'
$mvp = Join-Path $RepoRoot 'mvp'
$stage = Join-Path $RepoRoot 'build\mod_pck'
$release = Join-Path $RepoRoot 'release\JieXushengMechaKnight'
$outputPck = Join-Path $release 'JieXushengMechaKnight.pck'

function Invoke-Godot([string]$Label, [string]$ProjectPath, [string[]]$GodotArgs) {
    Write-Host "[$Label]"
    $quoted = @('--headless', '--path', $ProjectPath) + $GodotArgs | ForEach-Object {
        if ($_ -match '[\s]') { "`"$_`"" } else { $_ }
    }
    $process = Start-Process -FilePath $Godot -ArgumentList ($quoted -join ' ') `
        -Wait -PassThru -NoNewWindow
    if ($process.ExitCode -ne 0) { throw "$Label failed with exit code $($process.ExitCode)" }
}

if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
New-Item -ItemType Directory -Path $stage | Out-Null
New-Item -ItemType Directory -Path $release -Force | Out-Null

function Get-RemapPath([string]$importFile) {
    $match = Select-String -LiteralPath $importFile -Pattern '^path="(res://.+)"$' | Select-Object -First 1
    if (-not $match) { throw "No remap path in $importFile" }
    return $match.Matches[0].Groups[1].Value
}

function Copy-ResPath([string]$RepoPath, [string]$ResPath, [string]$DestPath) {
    $rel = $ResPath.Substring('res://'.Length).Replace('/', [IO.Path]::DirectorySeparatorChar)
    $source = Join-Path $RepoPath $rel
    if (-not (Test-Path -LiteralPath $source)) { throw "Missing staged source: $source" }
    New-Item -ItemType Directory -Path (Split-Path -Parent $DestPath) -Force | Out-Null
    Copy-Item -LiteralPath $source -Destination $DestPath -Force
}

$importDir = Join-Path $mvp 'animations\monsters\mecha_knight'
$atlasRemap = Get-RemapPath (Join-Path $importDir 'mecha_knight.atlas.import')
$skelRemap = Get-RemapPath (Join-Path $importDir 'mecha_knight.spine-json.import')
$stageMonster = Join-Path $stage 'animations\monsters\mecha_knight'
New-Item -ItemType Directory -Path $stageMonster -Force | Out-Null
Copy-ResPath $mvp $atlasRemap (Join-Path $stageMonster 'xusheng.spatlas')
Copy-ResPath $mvp $skelRemap (Join-Path $stageMonster 'xusheng.spjson')
Copy-Item -LiteralPath (Join-Path $mod 'override\animations\monsters\mecha_knight\mecha_knight_skel_data.tres') `
    -Destination $stageMonster -Force
# The Spine runtime resolves atlas page textures relative to the atlas
# source path, so the source PNGs must ship at their import-time res:// paths.
foreach ($png in @('parts_sheet.png', 'drink_b.png', 'chain.png')) {
    $pngRemap = Get-RemapPath (Join-Path $importDir "$png.import")
    $ctexDest = Join-Path (Join-Path $stage '.godot\imported') ([IO.Path]::GetFileName($pngRemap))
    Copy-ResPath $mvp $pngRemap $ctexDest
    Copy-Item -LiteralPath (Join-Path $importDir $png) `
        -Destination (Join-Path $stageMonster $png) -Force
    # The .import stub is what lets the engine remap the source PNG path
    # to the imported .ctex inside the packed mod (same as the base game pack).
    Copy-Item -LiteralPath (Join-Path $importDir "$png.import") `
        -Destination (Join-Path $stageMonster "$png.import") -Force
}
$stageScene = Join-Path $stage 'scenes\creature_visuals'
New-Item -ItemType Directory -Path $stageScene -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $mod 'override\scenes\creature_visuals\mecha_knight.tscn') `
    -Destination $stageScene
Copy-Item -LiteralPath (Join-Path $mod 'JieXushengMechaKnight.json') -Destination $release -Force

Invoke-Godot 'Build PCK' $BuilderProject @('--script', 'res://build_pack.gd', '--', $stage, $outputPck)
Invoke-Godot 'Validate PCK' $mvp @('--script', (Join-Path $mod 'tools\validate_mod_pck.gd'), '--', $outputPck)

if ($Install) {
    if (Get-Process -Name 'SlayTheSpire2' -ErrorAction SilentlyContinue) {
        throw 'Slay the Spire 2 is running. Close it before installing.'
    }
    New-Item -ItemType Directory -Path $LiveDir -Force | Out-Null
    Copy-Item -LiteralPath $outputPck -Destination (Join-Path $LiveDir 'JieXushengMechaKnight.pck') -Force
    Copy-Item -LiteralPath (Join-Path $release 'JieXushengMechaKnight.json') `
        -Destination (Join-Path $LiveDir 'JieXushengMechaKnight.json') -Force
    $a = (Get-FileHash -LiteralPath $outputPck -Algorithm SHA256).Hash
    $b = (Get-FileHash -LiteralPath (Join-Path $LiveDir 'JieXushengMechaKnight.pck') -Algorithm SHA256).Hash
    if ($a -ne $b) { throw 'Installed PCK hash mismatch' }
    Write-Host "MOD_INSTALLED sha256=$b"
}
Write-Host "MOD_STAGE_OK install=$Install pck=$outputPck"

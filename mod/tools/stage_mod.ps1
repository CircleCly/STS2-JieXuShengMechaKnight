param(
    [switch]$Install,
    [switch]$Import,
    [string]$RepoRoot = (Split-Path (Split-Path $PSScriptRoot -Parent) -Parent),
    [string]$Godot = 'E:\Projects\STS NSFW\tools\godot-spine-4.2-4.5.1\editor\Godot_v4.5.1-stable_win64.exe',
    [string]$BuilderProject = '',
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

Write-Host "[Refresh mod skeleton]"
$buildMod = Start-Process -FilePath 'python' -ArgumentList ('"' + (Join-Path $RepoRoot 'scripts\build_mod_skeleton.py') + '"') `
    -Wait -PassThru -NoNewWindow
if ($buildMod.ExitCode -ne 0) { throw "build_mod_skeleton.py failed" }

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
$modSource = Join-Path $RepoRoot 'build\mod_source\animations\monsters\mecha_knight'
$sourceReport = Get-Content -LiteralPath (Join-Path $modSource 'mod_skeleton_report.json') -Raw | ConvertFrom-Json
$sourcePngs = @($sourceReport.pages)
$spineFiles = @('mecha_knight.spine-json', 'mecha_knight.atlas')
if ($Import) {
    New-Item -ItemType Directory -Path $importDir -Force | Out-Null
    foreach ($png in $sourcePngs) {
        Copy-Item -LiteralPath (Join-Path $modSource $png) -Destination (Join-Path $importDir $png) -Force
    }
    $voiceDir = Join-Path $importDir 'voice'
    New-Item -ItemType Directory -Path $voiceDir -Force | Out-Null
    foreach ($pair in @(@('dash_attack.mp3', 'dash_attack.mp3'), @('heavy_attack.mp3', 'heavy_attack.mp3'), @('die.mp3', 'die.mp3'), @('chain_male.mp3', 'chain_male.mp3'), @('wine_male.mp3', 'wine_male.mp3'))) {
        Copy-Item -LiteralPath (Join-Path $RepoRoot ".local\xusheng_audio\$($pair[0])") -Destination (Join-Path $voiceDir $pair[1]) -Force
    }
    $uiDir = Join-Path $importDir 'ui'
    New-Item -ItemType Directory -Path $uiDir -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $mvp 'assets\ui\speech_bubble3.png') -Destination (Join-Path $uiDir 'speech_bubble3.png') -Force
    $gdext = Join-Path $mvp 'addons\spine_runtime\spine_godot_extension.gdextension'
    $gdextText = [IO.File]::ReadAllText($gdext)
    [IO.File]::WriteAllText($gdext, $gdextText.Replace('windows/libspine_godot.windows.template_release.x86_64.dll', 'windows/libspine_godot.windows.editor.x86_64.dll'), [Text.UTF8Encoding]::new($false))
    try {
        # Spine needs the imported textures before it imports a new atlas.
        Invoke-Godot 'Import textures and audio' $mvp @('--import', '--quit')
        foreach ($file in $spineFiles) {
            Copy-Item -LiteralPath (Join-Path $modSource $file) -Destination (Join-Path $importDir $file) -Force
        }
        Invoke-Godot 'Import Spine source' $mvp @('--import', '--quit')
    } finally {
        [IO.File]::WriteAllText($gdext, $gdextText, [Text.UTF8Encoding]::new($false))
    }
}
foreach ($file in ($spineFiles + $sourcePngs)) {
    $generatedFile = Join-Path $modSource $file
    $importFile = Join-Path $importDir $file
    if (-not (Test-Path -LiteralPath $importFile) -or
        (Get-FileHash -LiteralPath $generatedFile).Hash -ne (Get-FileHash -LiteralPath $importFile).Hash) {
        throw "Missing or stale Spine source in the import project: $file. Run stage_mod.ps1 -Import."
    }
}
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
foreach ($pngInfo in $sourcePngs) {
    $png = $pngInfo
    $pngRemap = Get-RemapPath (Join-Path $importDir "$png.import")
    $ctexDest = Join-Path (Join-Path $stage '.godot\imported') ([IO.Path]::GetFileName($pngRemap))
    Copy-ResPath $mvp $pngRemap $ctexDest
    Copy-Item -LiteralPath (Join-Path $importDir $png) `
        -Destination (Join-Path $stageMonster $png) -Force
    # The .import stub maps the source PNG to its imported .ctex in the pack.
    Copy-Item -LiteralPath (Join-Path $importDir "$png.import") `
        -Destination (Join-Path $stageMonster "$png.import") -Force
}
$stageScene = Join-Path $stage 'scenes\creature_visuals'
New-Item -ItemType Directory -Path $stageScene -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $mod 'override\scenes\creature_visuals\mecha_knight.tscn') `
    -Destination $stageScene
Copy-Item -LiteralPath (Join-Path $mod 'override\animations\monsters\mecha_knight\xusheng_voice.gd') `
    -Destination $stageMonster -Force
Copy-Item -LiteralPath (Join-Path $mod 'override\animations\monsters\mecha_knight\xusheng_charge.gd') `
    -Destination $stageMonster -Force
Copy-Item -LiteralPath (Join-Path $mod 'override\animations\monsters\mecha_knight\xusheng_speech.gd') `
    -Destination $stageMonster -Force
Copy-Item -LiteralPath (Join-Path $mod 'override\animations\monsters\mecha_knight\speech_bubble_fly_in.gd') `
    -Destination $stageMonster -Force
$stageUi = Join-Path $stageMonster 'ui'
New-Item -ItemType Directory -Path $stageUi -Force | Out-Null
Copy-Item -LiteralPath (Join-Path $mod 'override\animations\monsters\mecha_knight\ui\speech_bubble_hsv.gdshader') `
    -Destination $stageUi -Force
$uiPngRemap = Get-RemapPath (Join-Path $importDir 'ui\speech_bubble3.png.import')
$uiCtexDest = Join-Path (Join-Path $stage '.godot\imported') ([IO.Path]::GetFileName($uiPngRemap))
Copy-ResPath $mvp $uiPngRemap $uiCtexDest
Copy-Item -LiteralPath (Join-Path $importDir 'ui\speech_bubble3.png') `
    -Destination (Join-Path $stageUi 'speech_bubble3.png') -Force
Copy-Item -LiteralPath (Join-Path $importDir 'ui\speech_bubble3.png.import') `
    -Destination (Join-Path $stageUi 'speech_bubble3.png.import') -Force
$stageVoice = Join-Path $stageMonster 'voice'
New-Item -ItemType Directory -Path $stageVoice -Force | Out-Null
foreach ($mp3 in @('dash_attack.mp3', 'heavy_attack.mp3', 'die.mp3', 'chain_male.mp3', 'wine_male.mp3')) {
    $mp3Remap = Get-RemapPath (Join-Path $importDir "voice\$mp3.import")
    $sampleDest = Join-Path (Join-Path $stage '.godot\imported') ([IO.Path]::GetFileName($mp3Remap))
    Copy-ResPath $mvp $mp3Remap $sampleDest
    Copy-Item -LiteralPath (Join-Path $importDir "voice\$mp3") `
        -Destination (Join-Path $stageVoice $mp3) -Force
    Copy-Item -LiteralPath (Join-Path $importDir "voice\$mp3.import") `
        -Destination (Join-Path $stageVoice "$mp3.import") -Force
}
Copy-Item -LiteralPath (Join-Path $mod 'JieXushengMechaKnight.json') -Destination $release -Force

Write-Host "[Build mod DLL]"
$dllArgs = @('build', (Join-Path $RepoRoot 'JieXushengMechaKnight.Mod\JieXushengMechaKnight.Mod.csproj'), '-c', 'Release', '--disable-build-servers', '--nologo', '-v', 'q') | ForEach-Object {
    if ($_ -match '[\s]') { "`"$_`"" } else { $_ }
}
$buildDll = Start-Process -FilePath 'dotnet' -ArgumentList ($dllArgs -join ' ') `
    -Wait -PassThru -NoNewWindow
if ($buildDll.ExitCode -ne 0) { throw "Mod DLL build failed" }
$dllSource = Join-Path $RepoRoot 'JieXushengMechaKnight.Mod\bin\Release\net9.0\JieXushengMechaKnight.dll'
if (-not (Test-Path -LiteralPath $dllSource)) { throw "Mod DLL not found: $dllSource" }
Copy-Item -LiteralPath $dllSource -Destination $release -Force

if ($BuilderProject) {
    Invoke-Godot 'Build PCK' $BuilderProject @('--script', 'res://build_pack.gd', '--', $stage, $outputPck)
} else {
    Invoke-Godot 'Build PCK' $mvp @('--script', (Join-Path $mod 'tools\build_mod_pck.gd'), '--', $stage, $outputPck)
}
Invoke-Godot 'Validate PCK' $mvp @('--script', (Join-Path $mod 'tools\validate_mod_pck.gd'), '--', $outputPck)

if ($Install) {
    if (Get-Process -Name 'SlayTheSpire2' -ErrorAction SilentlyContinue) {
        throw 'Slay the Spire 2 is running. Close it before installing.'
    }
    New-Item -ItemType Directory -Path $LiveDir -Force | Out-Null
    Copy-Item -LiteralPath $outputPck -Destination (Join-Path $LiveDir 'JieXushengMechaKnight.pck') -Force
    Copy-Item -LiteralPath (Join-Path $release 'JieXushengMechaKnight.json') `
        -Destination (Join-Path $LiveDir 'JieXushengMechaKnight.json') -Force
    Copy-Item -LiteralPath (Join-Path $release 'JieXushengMechaKnight.dll') `
        -Destination (Join-Path $LiveDir 'JieXushengMechaKnight.dll') -Force
    $a = (Get-FileHash -LiteralPath $outputPck -Algorithm SHA256).Hash
    $b = (Get-FileHash -LiteralPath (Join-Path $LiveDir 'JieXushengMechaKnight.pck') -Algorithm SHA256).Hash
    if ($a -ne $b) { throw 'Installed PCK hash mismatch' }
    $da = (Get-FileHash -LiteralPath (Join-Path $release 'JieXushengMechaKnight.dll') -Algorithm SHA256).Hash
    $db = (Get-FileHash -LiteralPath (Join-Path $LiveDir 'JieXushengMechaKnight.dll') -Algorithm SHA256).Hash
    if ($da -ne $db) { throw 'Installed DLL hash mismatch' }
    Write-Host "MOD_INSTALLED sha256=$b"
}
Write-Host "MOD_STAGE_OK install=$Install pck=$outputPck"

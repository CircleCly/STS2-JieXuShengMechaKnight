param(
    [string]$GamePck = 'E:\Games\Slay the Spire 2\Slay the Spire 2\SlayTheSpire2.pck',
    [string]$GdreExe = 'E:\Projects\STS NSFW\tools\gdre\gdre_tools.exe',
    [string]$Output = (Join-Path $PSScriptRoot '..\.local\mecha_knight_extract')
)

$ErrorActionPreference = 'Stop'
$resolvedOutput = [System.IO.Path]::GetFullPath($Output)

if (-not (Test-Path -LiteralPath $GamePck -PathType Leaf)) {
    throw "Game PCK not found: $GamePck. Pass -GamePck with the installed game's SlayTheSpire2.pck path."
}
if (-not (Test-Path -LiteralPath $GdreExe -PathType Leaf)) {
    throw "GDRE Tools not found: $GdreExe. Pass -GdreExe with the path to gdre_tools.exe."
}
if (-not (Test-Path -LiteralPath $resolvedOutput -PathType Container)) {
    New-Item -ItemType Directory -Path $resolvedOutput -Force | Out-Null
}

$includes = @(
    'res://**/mecha_knight*'
)

$arguments = @(
    '--headless',
    "--extract=`"$GamePck`"",
    "--output=`"$resolvedOutput`""
)
foreach ($pattern in $includes) {
    $arguments += "--include=`"$pattern`""
}

$stdoutLog = Join-Path $resolvedOutput 'gdre_stdout.log'
$stderrLog = Join-Path $resolvedOutput 'gdre_stderr.log'
$argumentLine = $arguments -join ' '
$process = Start-Process -FilePath $GdreExe -ArgumentList $argumentLine -Wait -PassThru -NoNewWindow `
    -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog
if ($process.ExitCode -ne 0) {
    Get-Content -LiteralPath $stdoutLog -Tail 30 -ErrorAction SilentlyContinue
    Get-Content -LiteralPath $stderrLog -Tail 30 -ErrorAction SilentlyContinue
    throw "GDRE extraction failed with exit code $($process.ExitCode). See logs in $resolvedOutput"
}
Write-Host "Extracted mecha knight resources to $resolvedOutput"
Get-Content -LiteralPath $stdoutLog -Tail 8

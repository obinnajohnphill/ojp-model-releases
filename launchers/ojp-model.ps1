# OJP Model launcher for Windows PowerShell.
# Works from an extracted release package root or an installed layout.
$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$installed = Join-Path $scriptDir "..\app\scripts\ojp_cli.py"
$bundledParent = Join-Path $scriptDir "..\scripts\ojp_cli.py"
$bundledSelf = Join-Path $scriptDir "scripts\ojp_cli.py"

if (Test-Path -LiteralPath $installed) {
    $cli = (Resolve-Path -LiteralPath $installed).Path
    if (-not $env:OJP_HOME) {
        $env:OJP_HOME = (Resolve-Path -LiteralPath (Join-Path $scriptDir "..")).Path
    }
} elseif (Test-Path -LiteralPath $bundledParent) {
    $cli = (Resolve-Path -LiteralPath $bundledParent).Path
} elseif (Test-Path -LiteralPath $bundledSelf) {
    $cli = (Resolve-Path -LiteralPath $bundledSelf).Path
} else {
    Write-Error "ojp-model: cannot locate scripts\ojp_cli.py"
    exit 127
}

$env:PYTHONUTF8 = "1"

if ($env:OJP_PYTHON) {
    & $env:OJP_PYTHON $cli @args
    exit $LASTEXITCODE
}
$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) {
    & py -3 $cli @args
    exit $LASTEXITCODE
}
$python = Get-Command python -ErrorAction SilentlyContinue
if ($python) {
    & python $cli @args
    exit $LASTEXITCODE
}
Write-Error "ojp-model: Python 3.10+ was not found; set OJP_PYTHON to a Python 3 executable"
exit 127

param(
    [Parameter(Mandatory = $true)]
    [string]$TargetFolder,

    [string]$SearchQuery = "banana",

    [string]$InspectTarget = ""
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $TargetFolder)) {
    throw "Target folder does not exist: $TargetFolder"
}

$resolvedTarget = (Resolve-Path -LiteralPath $TargetFolder).Path
$resolvedInspect = if ($InspectTarget) {
    if (-not (Test-Path -LiteralPath $InspectTarget)) {
        throw "Inspect target does not exist: $InspectTarget"
    }
    (Resolve-Path -LiteralPath $InspectTarget).Path
} else {
    $resolvedTarget
}

$steps = @(
    @("init"),
    @("ingest", $resolvedTarget),
    @("status"),
    @("search", $SearchQuery),
    @("inspect", $resolvedInspect),
    @("doctor"),
    @("verify")
)

foreach ($step in $steps) {
    $commandText = "python -m memtool " + ($step -join " ")
    Write-Host ""
    Write-Host "==> $commandText"
    & python -m memtool @step
    if ($LASTEXITCODE -ne 0) {
        throw "Smoke step failed: $commandText"
    }
}

Write-Host ""
Write-Host "Smoke check complete."

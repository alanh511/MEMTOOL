param(
    [Parameter(Mandatory = $true)]
    [string]$TargetFolder,

    [string]$SearchQuery = "banana",
    [string[]]$ExtraSearchQueries = @(),

    [string]$InspectTarget = "",

    [switch]$ArchiveMode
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

$queries = @($SearchQuery) + $ExtraSearchQueries | Where-Object { $_ -and $_.Trim() }

function Invoke-MemtoolStep {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    $commandText = "python -m memtool " + ($Arguments -join " ")
    Write-Host ""
    Write-Host "==> $commandText"
    & python -m memtool @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Smoke step failed: $commandText"
    }
}

$steps = @(
    @("init"),
    @("ingest", $resolvedTarget),
    @("status")
)

foreach ($step in $steps) {
    Invoke-MemtoolStep -Arguments $step
}

if ($ArchiveMode) {
    Invoke-MemtoolStep -Arguments @("doctor")
}

foreach ($query in $queries) {
    Invoke-MemtoolStep -Arguments @("search", $query)
}

Invoke-MemtoolStep -Arguments @("inspect", $resolvedInspect)

if (-not $ArchiveMode) {
    Invoke-MemtoolStep -Arguments @("doctor")
}

Invoke-MemtoolStep -Arguments @("verify")

Write-Host ""
if ($ArchiveMode) {
    Write-Host "Archive smoke check complete."
} else {
    Write-Host "Smoke check complete."
}

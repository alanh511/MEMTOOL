param(
    [Parameter(Mandatory = $true)]
    [string]$InputPath,

    [Parameter(Mandatory = $true)]
    [string]$OutputPath,

    [ValidateSet("markdown", "text")]
    [string]$Format = "markdown",

    [string]$Title = "Chat Export",

    [string]$DateLine = ""
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $InputPath)) {
    throw "Input path does not exist: $InputPath"
}

$resolvedInput = (Resolve-Path -LiteralPath $InputPath).Path
$rawText = Get-Content -LiteralPath $resolvedInput -Raw -Encoding UTF8
$normalizedText = $rawText -replace "`r`n", "`n" -replace "`r", "`n"

$timestampRolePattern = '^\s*\[?(?<timestamp>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?)\]?\s*[-|]\s*(?<role>[^:|\-\[\]]+?)\s*(?:[:\-|])\s*(?<content>.+)$'
$roleTimestampPattern = '^\s*(?<role>[A-Za-z][A-Za-z0-9 _-]{1,30})\s*\((?<timestamp>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?)\)\s*[:\-|]\s*(?<content>.+)$'

$renderedLines = New-Object System.Collections.Generic.List[string]
$previousBlank = $false

foreach ($line in ($normalizedText -split "`n")) {
    $trimmed = $line.TrimEnd()

    if (-not $trimmed.Trim()) {
        if (-not $previousBlank -and $renderedLines.Count -gt 0) {
            $renderedLines.Add("")
        }
        $previousBlank = $true
        continue
    }

    $rewritten = $null
    if ($trimmed -match $timestampRolePattern) {
        $role = $Matches["role"].Trim()
        $role = $role.Substring(0,1).ToUpper() + $role.Substring(1)
        $rewritten = @(
            ("[{0}] {1}:" -f $Matches["timestamp"], $role)
            $Matches["content"].Trim()
        )
    } elseif ($trimmed -match $roleTimestampPattern) {
        $role = $Matches["role"].Trim()
        $role = $role.Substring(0,1).ToUpper() + $role.Substring(1)
        $rewritten = @(
            ("[{0}] {1}:" -f $Matches["timestamp"], $role)
            $Matches["content"].Trim()
        )
    } else {
        $rewritten = @($trimmed.Trim())
    }

    foreach ($entry in $rewritten) {
        $renderedLines.Add($entry)
    }
    $previousBlank = $false
}

$cleaned = ($renderedLines -join "`n").Trim()

if (-not $cleaned) {
    throw "Input transcript is empty after normalization: $resolvedInput"
}

$outputDir = Split-Path -Parent $OutputPath
if ($outputDir -and -not (Test-Path -LiteralPath $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir | Out-Null
}

$lines = if ($Format -eq "markdown") {
    $wrapped = @("# Chat Export: $Title")
    if ($DateLine) {
        $wrapped += ""
        $wrapped += "Date: $DateLine"
    }
    $wrapped += ""
    $wrapped += $cleaned
    $wrapped += ""
    $wrapped
} else {
    @($cleaned, "")
}

$content = ($lines -join "`n")
Set-Content -LiteralPath $OutputPath -Value $content -Encoding UTF8

Write-Host "Normalized chat transcript:"
Write-Host "  Input:   $resolvedInput"
Write-Host "  Output:  $OutputPath"
Write-Host "  Format:  $Format"

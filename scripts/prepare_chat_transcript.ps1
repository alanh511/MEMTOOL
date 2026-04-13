param(
    [Parameter(Mandatory = $true)]
    [string]$InputPath,

    [Parameter(Mandatory = $true)]
    [string]$OutputPath,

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
$normalizedText = $normalizedText.Trim()

if (-not $normalizedText) {
    throw "Input transcript is empty after normalization: $resolvedInput"
}

$outputDir = Split-Path -Parent $OutputPath
if ($outputDir -and -not (Test-Path -LiteralPath $outputDir)) {
    New-Item -ItemType Directory -Path $outputDir | Out-Null
}

$lines = @("# Chat Export: $Title")
if ($DateLine) {
    $lines += ""
    $lines += "Date: $DateLine"
}
$lines += ""
$lines += $normalizedText
$lines += ""

$content = ($lines -join "`n")
Set-Content -LiteralPath $OutputPath -Value $content -Encoding UTF8

Write-Host "Prepared chat transcript:"
Write-Host "  Input:  $resolvedInput"
Write-Host "  Output: $OutputPath"
Write-Host "  Title:  $Title"

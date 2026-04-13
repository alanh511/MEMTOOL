param(
    [Parameter(Mandatory = $true)]
    [string]$InputPath,

    [Parameter(Mandatory = $true)]
    [string]$OutputDirectory,

    [string]$BaseName = "conversation",

    [string]$TitlePrefix = "Conversation",

    [string]$SeparatorPattern = '^\s*(?:={3,}|-{3,})\s*$',

    [ValidateSet("markdown", "text")]
    [string]$Format = "markdown"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $InputPath)) {
    throw "Input path does not exist: $InputPath"
}

$resolvedInput = (Resolve-Path -LiteralPath $InputPath).Path
$rawText = Get-Content -LiteralPath $resolvedInput -Raw -Encoding UTF8
$normalizedText = $rawText -replace "`r`n", "`n" -replace "`r", "`n"

$blocks = New-Object System.Collections.Generic.List[string]
$current = New-Object System.Collections.Generic.List[string]

foreach ($line in ($normalizedText -split "`n")) {
    if ($line -match $SeparatorPattern) {
        $candidate = (($current -join "`n").Trim())
        if ($candidate) {
            $blocks.Add($candidate)
        }
        $current = New-Object System.Collections.Generic.List[string]
        continue
    }
    $current.Add($line.TrimEnd())
}

$candidate = (($current -join "`n").Trim())
if ($candidate) {
    $blocks.Add($candidate)
}

if ($blocks.Count -eq 0) {
    throw "No conversation blocks were found in: $resolvedInput"
}

if (-not (Test-Path -LiteralPath $OutputDirectory)) {
    New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
}

for ($index = 0; $index -lt $blocks.Count; $index++) {
    $number = "{0:D2}" -f ($index + 1)
    $extension = if ($Format -eq "markdown") { "md" } else { "txt" }
    $outputPath = Join-Path $OutputDirectory "$BaseName-$number.$extension"

    $content = if ($Format -eq "markdown") {
        @(
            "# Chat Export: $TitlePrefix $($index + 1)"
            ""
            $blocks[$index].Trim()
            ""
        ) -join "`n"
    } else {
        @(
            $blocks[$index].Trim()
            ""
        ) -join "`n"
    }

    Set-Content -LiteralPath $outputPath -Value $content -Encoding UTF8
    Write-Host "Wrote $outputPath"
}

Write-Host "Split conversation blocks: $($blocks.Count)"

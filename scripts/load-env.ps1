# Load KEY=value lines from .env into this terminal's environment.
# Run it DOT-SOURCED from the project root:  . .\scripts\load-env.ps1
# Skips blank lines and # comments, strips optional surrounding quotes, never prints values.
$loaded = @()
Get-Content "$PSScriptRoot\..\.env" | ForEach-Object {
    $line = $_.Trim()
    if ($line -eq '' -or $line.StartsWith('#')) { return }
    $n, $v = $line -split '=', 2
    $n = $n.Trim()
    $v = $v.Trim().Trim('"').Trim("'")
    Set-Item "env:$n" $v
    $loaded += $n
}
Write-Host "Loaded: $($loaded -join ', ')"

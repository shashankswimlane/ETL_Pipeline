# activate.ps1
# Loads local environment variables for the Floci project.

$envFile = "$PSScriptRoot\.env"

if (-not (Test-Path $envFile)) {
    Write-Error "❌ .env file not found. Please create one in this folder."
    exit 1
}

Write-Host "🔄 Loading Floci environment variables..." -ForegroundColor Cyan

Get-Content $envFile | ForEach-Object {
    # Ignore empty lines and comments
    if ($_ -match '^\s*([^#][^=]+)=(.*)\s*$') {
        $name = $matches[1].Trim()
        $value = $matches[2].Trim()
        Set-Item -Path "env:$name" -Value $value
        Write-Host "  ✓ Set $name" -ForegroundColor Gray
    }
}

Write-Host "✅ Environment activated." -ForegroundColor Green
Write-Host "💡 Floci is running at $env:AWS_ENDPOINT_URL" -ForegroundColor Yellow

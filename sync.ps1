# sync.ps1 for epanet-mcp
param (
    [string]$m = "chore(sync): automated repository synchronization",
    [switch]$PullOnly,
    [switch]$WhatIf
)

$ErrorActionPreference = "Stop"

Write-Host "=== EPA NET MCP Bridge Sync ===" -ForegroundColor Cyan

if ($PullOnly) {
    Write-Host "Executing git pull --rebase --autostash..." -ForegroundColor Yellow
    git pull --rebase --autostash
    exit 0
}

$status = git status --porcelain
if (-not $status) {
    Write-Host "Working tree clean. Pulling latest upstream changes..." -ForegroundColor Green
    git pull --rebase --autostash
    exit 0
}

Write-Host "Changes detected:" -ForegroundColor Yellow
git status --short

if ($WhatIf) {
    Write-Host "[WhatIf] Changes would be committed with message: $m" -ForegroundColor Magenta
    exit 0
}

git add -A
git commit -m $m
git push origin (git branch --show-current)
Write-Host "Sync successfully completed." -ForegroundColor Green

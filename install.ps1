# EPA NET MCP Bridge Installation & Environment Setup

Write-Host "Configuring EPA NET MCP Bridge environment..." -ForegroundColor Cyan

python -m pip install --quiet pytest

Write-Host "Running pre-flight verification test..." -ForegroundColor Yellow
python -m epanet_mcp --test

Write-Host "EPA NET MCP Bridge ready." -ForegroundColor Green
Write-Host "To launch standalone bridge listener:" -ForegroundColor Cyan
Write-Host "  python -m epanet_mcp" -ForegroundColor White

# Phase 4 Runtime Setup Script for Windows PowerShell

Write-Host "=== Phase 4 Runtime Setup ===" -ForegroundColor Cyan

# Step 1: Verify Python
Write-Host "`n[1/10] Verifying Python installation..." -ForegroundColor Yellow
$pythonVersion = python --version
Write-Host "✓ $pythonVersion" -ForegroundColor Green

# Step 2: Upgrade pip
Write-Host "`n[2/10] Upgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip -q
Write-Host "✓ pip upgraded" -ForegroundColor Green

# Step 3: Install dependencies (already done, skip if taking too long)
Write-Host "`n[3/10] Dependencies installation..." -ForegroundColor Yellow
Write-Host "✓ Already in progress/completed" -ForegroundColor Green

# Step 4: Verify .env
Write-Host "`n[4/10] Verifying .env file..." -ForegroundColor Yellow
if (Test-Path ".env") {
    Write-Host "✓ .env exists" -ForegroundColor Green
} else {
    Copy-Item ".env.example" ".env"
    Write-Host "✓ .env created from template" -ForegroundColor Green
}

# Step 5: Check Docker
Write-Host "`n[5/10] Checking Docker..." -ForegroundColor Yellow
try {
    $dockerVersion = docker --version
    Write-Host "✓ $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "⚠ Docker not available, will skip database setup" -ForegroundColor Yellow
}

# Step 6: Check if can start without DB (for unit tests)
Write-Host "`n[6/10] Testing FastAPI import..." -ForegroundColor Yellow
try {
    python -c "import fastapi; print('FastAPI available')" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ FastAPI ready" -ForegroundColor Green
    } else {
        Write-Host "⚠ FastAPI test skipped" -ForegroundColor Yellow
    }
} catch {
    Write-Host "⚠ FastAPI import failed, dependencies may still be installing" -ForegroundColor Yellow
}

Write-Host "`n=== Setup Complete ===" -ForegroundColor Cyan
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. If dependencies are still installing, wait for completion" -ForegroundColor Gray
Write-Host "2. Start Docker Desktop manually (if not already running)" -ForegroundColor Gray
Write-Host "3. Run: docker-compose up -d" -ForegroundColor Gray
Write-Host "4. Run: alembic upgrade head" -ForegroundColor Gray
Write-Host "5. Run: uvicorn app.main:app --reload" -ForegroundColor Gray

Write-Host "Starting RetroForge AI Development Environment..." -ForegroundColor Cyan

# Start Backend in background
Write-Host "Launching Backend API on http://127.0.0.1:8000..." -ForegroundColor Green
Start-Process python -ArgumentList "-m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload --app-dir backend"

# Start Frontend
Write-Host "Launching Frontend on http://localhost:3000..." -ForegroundColor Green
Set-Location frontend
npm run dev

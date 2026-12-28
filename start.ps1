# StockSense AI One-Click Launcher (strictly inside d:\Stock_researcher)
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:HF_HOME = "$Root\.cache\huggingface"
$env:MPLCONFIGDIR = "$Root\.cache\matplotlib"
$env:TEMP = "$Root\.tmp"
$env:TMP = "$Root\.tmp"

Write-Host "Starting StockSense AI Backend (FastAPI on http://127.0.0.1:8000)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\backend'; & '.\.venv\Scripts\uvicorn.exe' app.main:app --host 127.0.0.1 --port 8000 --reload"

Write-Host "Starting StockSense AI Frontend (Vite on http://localhost:5173)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\frontend'; npm run dev"

Write-Host "Both services launched! Open http://localhost:5173 in your browser." -ForegroundColor Yellow

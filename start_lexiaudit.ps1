# Script PowerShell pour démarrer simultanément l'API FastAPI et Streamlit
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "   🚀 DÉMARRAGE AUTOMATIQUE DE LEXIAUDIT MAROC (FASTAPI + STREAMLIT)  " -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan

Write-Host "`n[1/2] Lancement du serveur Backend FastAPI sur le port 8000..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot'; uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload"

Write-Host "[2/2] Initialisation du moteur RAG (4 secondes)..." -ForegroundColor Yellow
Start-Sleep -Seconds 4

Write-Host "`n✅ Backend opérationnel ! Lancement du Dashboard Streamlit..." -ForegroundColor Green
streamlit run ui/app.py

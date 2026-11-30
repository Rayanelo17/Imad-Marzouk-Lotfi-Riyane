@echo off
chcp 65001 >nul
echo ======================================================================
echo   🚀 DÉMARRAGE AUTOMATIQUE DE LEXIAUDIT MAROC (FASTAPI + STREAMLIT)
echo ======================================================================
echo.

echo [1/2] Lancement de l'API FastAPI Backend sur http://127.0.0.1:8000...
start "LexiAudit API Backend (Port 8000)" cmd /k "uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload"

echo [2/2] Initialisation... Veuillez patienter 4 secondes...
timeout /t 4 /nobreak >nul

echo.
echo ✅ API lancée avec succès !
echo [3/3] Lancement de l'Interface Streamlit sur http://localhost:8501...
streamlit run ui/app.py

# NyayaSetu: starts the three programs in three windows. Run from the unzipped project folder.
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
# The website (backend + frontend) is either next to final_build or inside legal_helper-main\ (as in the GitHub download).
$web = if (Test-Path "$root\backend") { $root } elseif (Test-Path "$root\legal_helper-main\backend") { "$root\legal_helper-main" } else { $root }
$m = "cd '$root\final_build\src'; `$env:LLM_BACKEND='openai'; `$env:VECTOR_BACKEND='chroma'; `$env:ORCHESTRATOR='langchain'; ..\venv\Scripts\python.exe -m uvicorn api:app --port 8001"
$b = "cd '$web\backend'; `$env:ML_SERVICE_TIMEOUT='600'; .\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000"
$f = "cd '$web\frontend'; npm run dev"
Start-Process powershell -ArgumentList "-NoExit","-Command",$m
Write-Host "Model service starting. Wait until its window says 'Pipeline ready' (first start: several minutes, models download)."
Read-Host "Press Enter once it says Pipeline ready"
Start-Process powershell -ArgumentList "-NoExit","-Command",$b
Start-Process powershell -ArgumentList "-NoExit","-Command",$f
Start-Sleep 8
Write-Host "Open http://localhost:5173  (demo login: demo@legalinfo.in / Demo@12345)"
Write-Host "Self-check:  cd final_build\src ; ..\venv\Scripts\python.exe integration_check.py"
Start-Process "http://localhost:5173"

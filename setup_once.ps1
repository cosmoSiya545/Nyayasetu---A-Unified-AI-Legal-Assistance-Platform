# NyayaSetu: one-time setup on a new Windows laptop (no GPU needed). Run from the unzipped project folder:
#   powershell -ExecutionPolicy Bypass -File setup_once.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
# The website (backend + frontend) is either next to final_build or inside legal_helper-main\ (as in the GitHub download).
$web = if (Test-Path "$root\backend") { $root } elseif (Test-Path "$root\legal_helper-main\backend") { "$root\legal_helper-main" } else { $root }
function Need($cmd, $hint) { if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) { Write-Host "MISSING: $cmd. $hint" -ForegroundColor Red; $script:missing = $true } }
# $ErrorActionPreference does not stop on a failing pip/npm/ollama, so check their exit codes.
function Check($what) { if ($LASTEXITCODE -ne 0) { Write-Host "FAILED: $what (exit code $LASTEXITCODE). Fix the error above and run this again." -ForegroundColor Red; exit 1 } }
Need python "Install Python 3.11 or 3.12 from python.org (tick 'Add to PATH')."
Need node   "Install Node.js 18+ from nodejs.org."
Need ollama "Install Ollama from https://ollama.com/download"
if ($script:missing) { Write-Host "Install the missing items, reopen PowerShell, run this again."; exit 1 }
$ramGB = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB)
Write-Host "RAM: $ramGB GB (16 recommended, 8 minimum)"; if ($ramGB -lt 8) { Write-Host "Too little RAM for Mistral." -ForegroundColor Red; exit 1 }
[Environment]::SetEnvironmentVariable("OLLAMA_CONTEXT_LENGTH", "6144", "User")   # room for 4 retrieved sources

Write-Host "`n[1/4] Model service packages (several GB, 10-20 minutes)..."
Set-Location "$root\final_build"
python -m venv venv; Check "python -m venv (final_build)"
.\venv\Scripts\python.exe -m pip install --upgrade pip; Check "pip upgrade"
$mreq = if (Test-Path requirements_model.txt) { "requirements_model.txt" } else { "requirements.txt" }
.\venv\Scripts\python.exe -m pip install -r $mreq; Check "pip install -r $mreq"

Write-Host "`n[2/4] Website backend packages..."
Set-Location "$web\backend"
python -m venv venv; Check "python -m venv (backend)"
$req = if (Test-Path requirements.txt) { "requirements.txt" } else { "requirements_freeze.txt" }
.\venv\Scripts\python.exe -m pip install -r $req; Check "pip install -r $req (backend)"
.\venv\Scripts\python.exe seed.py; Check "seed.py (demo user and curated content; safe to run again)"

Write-Host "`n[3/4] Frontend packages..."
Set-Location "$web\frontend"
npm install; Check "npm install"
# VITE_ASK_TIMEOUT_MS: the page waits up to 11 minutes for a CPU answer (backend waits 600 s).
"VITE_SHOW_DEMO=true", "VITE_ASK_TIMEOUT_MS=660000" | Out-File -Encoding ascii .env

Write-Host "`n[4/4] Mistral-7B model for Ollama (about 4.4 GB)..."
ollama pull mistral:7b-instruct-v0.2-q4_K_M; Check "ollama pull"
Write-Host "`nIMPORTANT: quit Ollama (right-click its tray icon > Quit) and start it again, so it uses OLLAMA_CONTEXT_LENGTH=6144." -ForegroundColor Yellow
Write-Host "Setup finished. Next: powershell -ExecutionPolicy Bypass -File start_all.ps1" -ForegroundColor Green

# NyayaSetu runbook (final integrated version, 2 Dec 2026)

Three programs run together: **model service** (port 8001), **website backend** (8000), **frontend** (5173).
Two ways to run the language model: **GPU** (Mistral 4-bit on an NVIDIA GPU, in-process) or **CPU** (Mistral through Ollama, any laptop).

## 0. Before you start
| | GPU laptop (owner) | Any other laptop (CPU) |
|---|---|---|
| RAM | 16 GB | 16 GB recommended, 8 GB minimum |
| Disk free | 25 GB | 20 GB |
| Needs | NVIDIA GPU, CUDA torch | Ollama, 4+ CPU cores |
| Non-direct question | about 5 to 15 s | about 1 to 3 minutes |
| Direct answer | instant | instant |

## 1. One-time setup
- **GPU laptop (already set up).** Copy the update files into `final_build\src` and the website files into the site (see INTEGRATION_STEPS.md).
- **Any other laptop.** Put the project folder (with `final_build\models`) on the laptop, then in the project root:
  `powershell -ExecutionPolicy Bypass -File setup_once.ps1`
  It installs everything and pulls the Mistral model for Ollama (30 to 60 minutes of downloads).

## 2. Start
- **GPU laptop**, three windows:
  ```powershell
  # 1 model service
  cd final_build\src; ..\venv\Scripts\Activate.ps1
  $env:VECTOR_BACKEND="chroma"; $env:ORCHESTRATOR="langchain"
  ..\venv\Scripts\python.exe -m uvicorn api:app --port 8001      # wait for: Pipeline ready
  # 2 backend
  cd backend; .\venv\Scripts\Activate.ps1; $env:ML_SERVICE_TIMEOUT="120"
  python -m uvicorn app.main:app --port 8000
  # 3 frontend
  cd frontend; npm run dev
  ```
- **Other laptop:** `powershell -ExecutionPolicy Bypass -File start_all.ps1`
  The model-service window must show `Language model: mistral... via http://localhost:11434/v1` and `Pipeline ready`.
Open http://localhost:5173. Demo login: demo@legalinfo.in / Demo@12345 (shown when `frontend\.env` has `VITE_SHOW_DEMO=true`).

## 3. Quick test (5 minutes): "does it run the same?"
In `final_build\src`, with the model service running:
```powershell
..\venv\Scripts\python.exe integration_check.py      # are all 3 services up and connected? all lines must say OK
..\venv\Scripts\python.exe smoke_test.py             # 8 questions; PASS/FAIL + seconds; writes smoke_results.csv
..\venv\Scripts\python.exe smoke_test.py --no-llm    # same without the slow language-model question
```
Expected: every line PASS; direct questions well under 5 s; the cricket question refused in about a second.
The last question ("Can my employer fire me without notice?") uses the language model: answered or refused is both fine, but the log in
the model-service window must show `Generating legal answer` and then the verification result. If it does, the model is running.

### Comparing the second laptop with the GPU laptop
Copy `smoke_results.csv` from each machine into one folder (rename `gpu.csv`, `cpu.csv`), then:
```powershell
..\venv\Scripts\python.exe compare_runs.py gpu.csv cpu.csv
```
Direct answers must say SAME (identical text, domain and sources). A model-written answer may say WORDING (same outcome and sources,
different text): that is expected on a different quantisation. DIFFERENT means a real difference: send both CSVs.
The same comparison works for the longer test (`fresh_results.csv`).

## 4. Full tests (for the report)
```powershell
..\venv\Scripts\python.exe test_routes_offline.py     # no models needed; expect 46/46
..\venv\Scripts\python.exe run_testset.py             # 54-question bank; expect 54/54 (not independent)
..\venv\Scripts\python.exe run_fresh_test.py          # 31 new questions; the reviewer fills the last column of fresh_results.csv
```
Then the 9-point click-through in INTEGRATION_STEPS.md (section E), including the document modernizer with `sample_rent_agreement.txt`.
Quote the lawyer-checked number for the fresh set, say who wrote the questions, and report CPU and GPU runs as separate rows.

## 5. Settings
| Variable | Meaning |
|---|---|
| `VECTOR_BACKEND=chroma` | ChromaDB instead of FAISS |
| `ORCHESTRATOR=langchain` | run the stages as a LangChain chain |
| `LLM_BACKEND=openai` | Mistral through Ollama / an OpenAI-compatible API (CPU laptops). Unset = in-process GPU |
| `LLM_API_BASE`, `LLM_API_MODEL`, `LLM_API_KEY` | endpoint, model tag, key (defaults: Ollama, `mistral:7b-instruct-v0.2-q4_K_M`, none) |
| `FAST_REFUSE=0` | do not refuse out-of-scope questions early |
| `VERIFIER=whole` | old single-premise check instead of the windowed one |
| `GRAPH_BACKEND=neo4j` (+ Neo4j variables) | use Neo4j instead of NetworkX. Never commit the password |
| `MODERNIZE_BATCH`, `MODERNIZE_MODE`, `MODERNIZE_CACHE=0` | document rewrite batch size, mode, cache switch |
| `ML_SERVICE_TIMEOUT` (backend) | seconds the website waits for the model service: 120 on GPU, 600 on CPU |
| `VITE_ASK_TIMEOUT_MS` (frontend `.env`) | how long the page waits for an answer: default 150000 (GPU); 660000 on CPU (set by setup_once.ps1) |

## 6. Troubleshooting
| Symptom | Fix |
|---|---|
| `integration_check.py` says NOT REACHABLE for 8001 | model service not running or still loading; read its window |
| Log: `Language-model server not reachable` | Ollama is not running (start the app) or `LLM_BACKEND` points at the wrong address |
| Log: `Model ... not listed by the server` | `ollama pull mistral:7b-instruct-v0.2-q4_K_M` (or set `LLM_API_MODEL` to what `ollama list` shows) |
| Non-direct answers are refused although the topic is covered | read `Draft answer that was NOT accepted:` in the service window and send it |
| Website says "Cannot reach the server" | backend (8000) not running, or open exactly http://localhost:5173 |
| Answers very slow on CPU | normal for non-direct questions; close other programs; use 16 GB RAM; direct answers stay instant |
| `No module named ...` | wrong venv: model service uses `final_build\venv`, backend uses `backend\venv` |
| Port already in use | close the old window, or `Get-NetTCPConnection -LocalPort 8001 | Select OwningProcess` then `Stop-Process -Id <id>` |
| FAISS blocked by Windows | Windows Security > App & browser control > Smart App Control > Off |
| Model service silently stops while loading (GPU) | low RAM; close browser tabs and restart it before the website |

## 7. What is verified and what is not
Verified on the owner's GPU laptop (1 to 2 Dec): 46/46 offline routes, 54/54 question bank, Hindi 6/6, classifier trained (CV 84.0%, held-out 46/48), Chroma and LangChain start, Neo4j Aura graph loaded (237 nodes, 461 relationships), website chat, follow-up, domain badges, modernizer in batches.
Informal lawyer review: the answer sheet and website screenshots were found accurate (2 Dec).
Written but not yet run on real hardware: the CPU/Ollama backend, setup_once.ps1, start_all.ps1, smoke_test.py, compare_runs.py, run_fresh_test.py, the early refusal of out-of-scope questions, the modernizer word-replacement fallback, reading the graph from Neo4j.
Not implemented: Urdu; Hindi typed in English letters. Not tested: concurrent users, mobile layout, accuracy of the answer check on wrong answers.

## 8. Appendix: one-time builds and evaluation scripts (already done on the owner's laptop; the `models\` folder carries the results)
```powershell
cd final_build\src
..\venv\Scripts\python.exe build_chroma.py              # builds models\chroma_db from the FAISS index
..\venv\Scripts\python.exe legal_graph.py build         # builds models\legal_graph.gml
..\venv\Scripts\python.exe train_domain_classifier.py   # models\domain_classifier.pkl + domain_classifier_report.txt
..\venv\Scripts\python.exe compare_backends.py          # FAISS vs ChromaDB (5.00/5 and 11/11)
..\venv\Scripts\python.exe evaluate_heldout.py          # held-out set (5/12 on the first run)
..\venv\Scripts\python.exe evaluate_extended.py
..\venv\Scripts\python.exe evaluate_bertscore.py        # P 0.877, R 0.815, F1 0.844 over 26 questions
..\venv\Scripts\python.exe neo4j_graph.py load          # loads the graph into Neo4j (needs the Neo4j variables); result: 237 nodes, 461 relationships
```
The Mistral weights for the GPU path live in `C:\Users\<you>\.cache\huggingface` (about 14.5 GB; `check_llm.py` / `download_llm.py` resume a partial download).

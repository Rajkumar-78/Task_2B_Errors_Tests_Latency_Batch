# Task 2B - Errors, Tests, Latency and Batch Search

Run in PowerShell:
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:API_KEY="week6-demo-key"
py -m uvicorn app.main:app --reload
```
Docs: http://127.0.0.1:8000/docs. Protected endpoints use `X-API-Key: week6-demo-key`.

Includes POST `/search`, POST `/documents`, DELETE `/documents/{source}`, GET `/health`, GET `/documents`, and bonus POST `/search/batch`. Upload PDF/DOCX/TXT. Errors: 400 empty/unreadable file, 415 unsupported type, 503 embedding/storage failure, 401 missing key, 404 unknown document.

## Six API tests
Run: `py -m pytest -q`

## Measure 20 searches
Keep the API running, open a second PowerShell in this folder:
```powershell
$env:API_KEY="week6-demo-key"
py -m app.latency
```
Record the actual p50 and p95 values printed. Values depend on your computer, model warm-up and document count; no sample latency is presented as a real measurement.

## Submission table
| Endpoint | Status codes | Tested |
|---|---|---|
| GET /health | 200 | Y |
| GET /documents | 200, 401 | Y |
| POST /search | 200, 401, 422 | Y |
| POST /documents | 200, 400, 401, 415, 503 | Y |
| DELETE /documents/{source} | 200, 401, 404 | Y |
| POST /search/batch | 200, 401, 422 | Y |

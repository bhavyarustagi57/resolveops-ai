# Local QA interface guide

The Phase 3 interface is a functional React/TypeScript test console for synthetic procurement
data. It is intentionally simpler than the Phase 4 product dashboard.

## Start or restart

From the repository root in PowerShell:

```powershell
docker compose up -d --wait
.\.venv\Scripts\alembic.exe upgrade head
Start-Process .\.venv\Scripts\python.exe -WindowStyle Hidden -ArgumentList '-m','uvicorn','app.main:app','--app-dir','backend','--host','127.0.0.1','--port','8001','--workers','1'
Set-Location frontend
npm ci --ignore-scripts
npm run dev
```

Open `http://localhost:5173`. Backend health is `http://127.0.0.1:8001/health`. Vite proxies
`/api` and `/health` to the backend, preserving the HttpOnly session cookie through one browser
origin.

## Workflow

1. Choose RO-01 through RO-08 in the exception queue.
2. Review the real invoice, purchase order, receipt, and masked supplier fields.
3. Select **Start investigation**. The timeline shows persisted model and MCP boundaries as they
   arrive. The metrics row updates after the run is finalized.
4. Select **Stop investigation** to request backend cancellation. Wait for `CANCELLED`; closing the
   page alone does not stop work.
5. Review validated findings. If an eligible action exists, inspect its amount, evidence version,
   expiry, and exact description.
6. Approve or reject. Approved actions require a separate **Execute approved action** click.
7. Confirm the changed case/invoice and persistent human/system audit entries.

The interface includes explicit idle, loading, live, reconnecting, error, cancelled, rejected,
awaiting-approval, approved, and completed states. Retry creates a new identified attempt and does
not repeat a completed action.

## Fresh isolated sessions

Use a private/incognito browser window, a different browser profile, or clear only the localhost
site cookies and reload. The frontend calls `POST /api/v1/sessions` and receives a new isolated
copy of the eight scenarios. No database reset is needed. Do not run destructive reset commands
for ordinary QA.

The independent checklist is [Phase 3 manual QA](qa/PHASE_03_MANUAL_QA.md). Leave its result
fields untouched until the candidate performs each test.

# AI Tenant Isolation Tester

A local teaching lab for a question that passing tests alone cannot answer. Would a test fail if a tenant could see another tenant's document? Two FastAPI demos share one implementation and differ in their Pytest suites. All data is fictional.

![Real dashboard run](screens/overview.png)

## Quick start with Docker Compose

Use Docker Desktop in Linux container mode with Compose v2. Work from the extracted project root on a dedicated development machine. Read SECURITY.md before granting the trusted dashboard Docker access.

```powershell
docker compose build runner
docker compose up -d --build dashboard
```

Open http://127.0.0.1:8000 and choose New analysis. Run Weak first and Strong second. Choose Reports for downloads. Stop with `docker compose down`. The reports volume persists. First build downloads public packages and images.

## Windows PowerShell with local controller

Use this alternative when Python 3.12, Node 22.12+ and Docker Desktop are installed. Run only one controller on port 8000. No activation or execution policy change is needed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt pytest ruff
docker build -t tenant-lab:1 demo
Push-Location ui
npm.cmd ci
.\node_modules\.bin\tsc.cmd
.\node_modules\.bin\vite.cmd build
Pop-Location
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

In a second PowerShell window use the same folder. For Compose-only installations the optional CLI needs Python and httpx from requirements.txt.

```powershell
.\.venv\Scripts\python.exe cli.py weak
.\.venv\Scripts\python.exe cli.py strong --minimum 100
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
```

CLI exit 0 indicates a valid run meeting the optional threshold, 1 indicates a missed threshold and 2 indicates no score. Connection errors also return nonzero.

## Architecture

```mermaid
flowchart LR
    UI[React + TypeScript + Vite] --> API[FastAPI]
    CLI[Python CLI] --> API
    API --> Jobs[Single worker]
    API --> ZIP[ZIP inventory only]
    ZIP --> AST[Python AST]
    Jobs --> AST
    Jobs --> Variant[Fixed synthetic variant]
    Variant --> Runner[Disposable Docker run]
    Runner --> DB[PostgreSQL via Unix socket]
    Runner --> Tests[SQLAlchemy and Pytest]
    Jobs --> Generator[Template or constrained model plan]
    Generator --> Runner
    Jobs --> Reports[Local reports and downloads]
```

## Interpretation and limits

Score = 100 × killed / (killed + survived). Exclude invalid, timed-out and inconclusive outcomes. An empty denominator yields null. Each demo currently has one variant, so results are 0% or 100% when evaluable. This measures selected test coverage and cannot establish application security.

Static ZIP inventory recognizes function-local select calls with where or filter arguments like `Model.tenant_id == tenant`, including multiple arguments and simple chains. It never imports uploaded projects, executes their tests or rewrites them. The only executable target is the synthetic fixture. Docker runs as postgres without networking or host mounts, using temporary storage. Docker is not an absolute security boundary.

See [architecture and API](ARCHITECTURE.md), [security](SECURITY.md), [limitations](LIMITATIONS.md), [demo](DEMO_GUIDE.md), [defense](DEFENSE.md) and [changes](CHANGELOG.md).

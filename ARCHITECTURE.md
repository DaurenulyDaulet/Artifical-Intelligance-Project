# Architecture and API

FastAPI serves the Vite production bundle and a REST API. Run a single server process. A lock protects the in-memory job map and atomic JSON replacements in data/. The queue admits four outstanding demo jobs. One worker runs stages sequentially. Restart converts pending and running records into failures. Cancellation is cooperative at stage boundaries and during Docker waits.

| Method | Route | Purpose |
|---|---|---|
| GET | /api/health, /api/demos | API and provider configuration, demo IDs |
| POST | /api/jobs | JSON with project weak or strong, timeout 5–120 seconds per run, cpu 0.5–2, memory 320–1024 MB, generate boolean, mode template or llm. Returns 202 and id |
| GET | /api/jobs | Latest 100 records |
| GET | /api/jobs/{id} | State, progress events and available evidence |
| POST | /api/jobs/{id}/cancel | Request cancellation |
| GET | /api/jobs/{id}/results | Completed report |
| GET | /api/jobs/{id}/download/{kind} | json, html, or py after validation |
| POST | /api/upload | Raw application/zip bytes. Synchronous inventory, returns 201 and id |

Interactive schema at /docs. Unknown records return 404, unavailable results 409, invalid settings 422, full queue 429. Health reflects API readiness only.

core/source.py parses AST without imports. core/pipeline.py creates a fresh in-memory version of the bundled query and records its digest and diff. core/runner.py passes only fixed filenames and content through stdin. demo/start.sh initializes an ephemeral cluster and invokes Pytest. A baseline must pass. Exit 1 counts as detection only with a single failed test and the dedicated assertion marker. An unexpected exception is inconclusive. A surviving variant triggers one optional generation attempt and two new runs.

## Optional model

Set LAB_ENDPOINT to a trusted full HTTPS chat completions URL, LAB_MODEL to a model identifier and optionally LAB_KEY in the controller environment. Compose reads .env. For native runs set process environment variables before starting the server. HTTP is allowed only for loopback providers. Choose LLM-assisted template explicitly in the form. Only a fixed fictional prompt leaves the controller. The response must contain one or two known fixture triples. No generated Python from the provider is evaluated. Failure is recorded without substituting a fictional response. Default template mode makes no provider request.

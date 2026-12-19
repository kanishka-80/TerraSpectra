# TerraSpectra - Week 4 Day 6 Deployment Guide

## 1. Deployment Architecture

Selected architecture for local demonstration:

- Windows development environment.
- Python 3.12.10.
- Isolated Python virtual environment.
- FastAPI application served by Uvicorn.
- Single application worker.
- Backend listening on 127.0.0.1.
- Default backend port: 8000.
- Frontend development port: 5173.
- Synchronous mock inference.
- Bounded, process-local completed job registry.

This architecture supports local development and demonstration.
It does not establish production deployment readiness.
Formal team approval of the final deployment architecture remains pending.

Docker was not selected for this milestone because Docker is
not installed in the verification environment.

## 2. Environment Setup

From a fresh repository checkout, run:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r backend/requirements.txt
    python -m pip check

Use Python 3.12.10 to reproduce the verified environment.

All 29 pinned backend requirements were successfully installed
into a newly created temporary virtual environment.

## 3. Demonstration Configuration

The dedicated local demonstration profile is:

    backend/demo.env.example

The profile explicitly enables mock inference, disables debug mode
and permits only the approved local frontend origins.

The demonstration runner replaces known application configuration
environment variables inside its own process and starts from an
isolated temporary working directory.

It does not overwrite the existing repository .env file.

No trained checkpoint or bounded model execution settings are
configured for this mock demonstration.

## 4. Start Backend

From the repository root:

    python backend/scripts/run_demo.py

Keep this terminal running.

Backend URLs:

- API: http://127.0.0.1:8000
- Health: http://127.0.0.1:8000/health
- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc
- Readiness: http://127.0.0.1:8000/api/v1/system/status

For a different available backend port:

    python backend/scripts/run_demo.py --port 8001

Update the frontend API base URL if the backend port changes.

Press Ctrl+C to stop the foreground server.

## 5. Reproducible Automated Demonstration

Run:

    python backend/scripts/run_demo.py --verify

This starts a temporary loopback HTTP server on an available
port and automatically performs the demonstration checks.

The temporary server shuts down after verification.

To produce a machine-readable verification report:

    python backend/scripts/run_demo.py --verify --report docs/backend/week4_day6_demo_verification.json

Expected result:

    Checks passed: 31
    DAY 6 DEMO VERIFICATION PASSED

## 6. Frontend Demonstration

Use the separately maintained frontend worktree or an approved
integrated repository checkout.

In the frontend directory:

    $env:VITE_API_BASE_URL = "http://127.0.0.1:8000"
    npm run dev -- --host 127.0.0.1 --port 5173 --strictPort

Ensure frontend dependencies are installed using the frontend
team's documented setup procedure.

Open http://127.0.0.1:5173 in a browser.

Suggested demonstration sequence:

1. Open TerraSpectra.
2. Navigate to the Workspace or analysis interface.
3. Verify backend connectivity.
4. Select a supported dataset and analysis region.
5. Run analysis.
6. Verify that the API identifies the result as simulated.
7. Inspect the analysis request in browser Developer Tools.
8. Retrieve the returned job using the job status endpoint.

Frontend browser integration was verified previously in Week 4.
Day 6 verifies the backend HTTP demonstration workflow; it does
not establish a new frontend visual acceptance result.

## 7. Manual API Demonstration

From a separate PowerShell terminal:

    Invoke-RestMethod http://127.0.0.1:8000/health

    Invoke-RestMethod http://127.0.0.1:8000/api/v1/system/status

Create a mock analysis:

    $body = @{
        dataset_id = "AVIRIS_CHENNAI_RICE_01"
        sensor_name = "AVIRIS-NG"
        bounding_box = @(80.2,13.08,80.215,13.095)
        crs = "EPSG:4326"
        max_tiles = 3
        include_uncertainty = $true
        async_execution = $false
    } | ConvertTo-Json

    $analysis = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/analyze" -ContentType "application/json" -Body $body

    $analysis | ConvertTo-Json -Depth 15

Retrieve the completed job:

    Invoke-RestMethod "http://127.0.0.1:8000/api/v1/jobs/$($analysis.job_id)" | ConvertTo-Json -Depth 15

Expected behavior:

- Analysis HTTP 200.
- Prediction type MOCK_ONLY.
- Mock provenance preserved.
- No fabricated scientific metrics or geographic features.
- Completed job status with progress 1.0.
- Original analysis response preserved.

## 8. Troubleshooting

| Issue | Resolution |
| --- | --- |
| Python command unavailable | Verify Python 3.12 installation and activate the virtual environment. |
| Module import failure | Install backend/requirements.txt and run pip check. |
| Port 8000 already occupied | Identify the owning process or use another available backend port. |
| Backend connection refused | Ensure the foreground server remains running. |
| CORS rejected | Use the explicitly approved local frontend origins. |
| HTTP 422 | Correct request fields or bounding box ordering. |
| HTTP 404 for a job | Verify the identifier and whether the process-local job is still retained. |
| HTTP 409 | Allow an identical active analysis to complete before retrying. |
| HTTP 413 | Reduce the request size to the documented limit. |
| HTTP 503 for model execution | Verify the approved model and data integration prerequisites. |
| SSL certificate validity error | Check system date, time zone and synchronization before retrying installation. |
| Mock results contain no features | Expected behavior until verified trained model inference is available. |

Do not disable TLS certificate verification to resolve installation errors.

## 9. Demonstration Limitations

- Mock mode does not produce actual scientific predictions.
- Trained model execution remains blocked.
- Approved dataset and preprocessing artifacts remain unavailable.
- Jobs are retained within one application process.
- Restarting the backend clears retained jobs.
- Persistent storage and asynchronous processing are not implemented.
- Docker, cloud hosting and multi-worker operation are not verified.
- Public production deployment is outside this local demo profile.
- Authentication, network exposure and production deployment
  controls require a separate approved deployment design.
- Existing frontend visual issues remain subject to frontend review.

## 10. Related Documentation

- [Verification results](week4_day6_demo_verification.json)
- [Day 6 deployment report](week4_day6_deployment_report.md)
- [API contract](week4_api_contract.md)
- [Day 5 performance report](week4_day5_performance_report.md)
- [Open issues](week4_open_issues.md)

# TerraSpectra - Week 4 Day 6 Deployment Report

## 1. Objective

Prepare a safe and reproducible local demonstration environment
without falsely advertising trained model capabilities.

## 2. Implementation

Created the following deployment artifacts:

- backend/demo.env.example
- backend/scripts/run_demo.py
- docs/backend/week4_day6_demo_verification.json
- docs/backend/week4_day6_deployment_guide.md

The demonstration runner supports foreground startup and
automated HTTP verification using an isolated local profile.

## 3. Deployment Decision

| Component | Selected configuration |
| --- | --- |
| Operating environment | Windows |
| Python | 3.12.10 |
| Application server | Uvicorn |
| Worker count | 1 |
| Network binding | 127.0.0.1 |
| Default backend port | 8000 |
| Frontend port | 5173 |
| Inference | Mock only |
| Docker | Not selected |
| Cloud deployment | Not verified |

The selected configuration is for local demonstration.
Production deployment and final team architecture approval
remain outside the verified scope.

## 4. Clean Environment Verification

A fresh temporary Python virtual environment was created.

- 29 pinned requirements installed successfully.
- Dependency consistency check passed.
- Application startup verified.
- Full regression suite executed in the fresh environment.
- Temporary environment removed after verification.

The initial package installation encountered an SSL certificate
validity error. The retry succeeded after system time correction,
without disabling certificate verification.

## 5. Automated Verification Results

| Verification | Result |
| --- | --- |
| Existing environment demo | 31/31 passed |
| Clean environment demo | 31/31 passed |
| Full backend regression | 517 passed, 1 warning |
| Dependency consistency | Passed |
| Temporary environment cleanup | Passed |

The remaining warning relates to the existing Starlette
TestClient deprecation warning.

## 6. Live Demonstration Checks

- PASS: Development profile with debug disabled
- PASS: Mock-only configuration isolated
- PASS: Clean local server startup
- PASS: Health HTTP 200
- PASS: Application healthy
- PASS: Readiness HTTP 200
- PASS: Startup completed
- PASS: Mock adapter active
- PASS: Real inference not falsely advertised
- PASS: Mock analysis available
- PASS: OpenAPI available
- PASS: Demo endpoint contract available
- PASS: Swagger UI available
- PASS: Analysis HTTP 200
- PASS: Mock prediction provenance
- PASS: No fabricated features
- PASS: No fabricated metrics
- PASS: Request ID available
- PASS: Frontend origin explicitly allowed
- PASS: Job retrieval HTTP 200
- PASS: Completed job identity and progress
- PASS: Original response preserved
- PASS: Invalid bounding box rejected
- PASS: Unsupported asynchronous execution rejected
- PASS: Unknown job safely rejected
- PASS: Allowed CORS preflight: http://localhost:5173
- PASS: Allowed CORS preflight: http://127.0.0.1:5173
- PASS: Unauthorized CORS origin rejected
- PASS: Legacy predictions operational
- PASS: Backend healthy after demonstration
- PASS: Temporary demo server stopped

## 7. Security and Resource Scope

The demonstration profile enables mock inference, disables debug,
permits explicit local browser origins and binds only to loopback.

Existing HTTP request limits, response limits, analysis admission
controls and bounded job retention remain in effect.

Model execution limits are not configured for the mock demonstration.

## 8. Known Limitations

Actual trained model inference, approved data integration,
persistent job storage, asynchronous execution, Docker image
verification and production deployment remain outside the
verified local demonstration scope.

## 9. Final Acceptance

Week 4 Day 6 local deployment and demonstration preparation
requirements are completed.

Docker configuration is not applicable to the selected local
deployment architecture.

Repository publication remains subject to successful commit
and push verification.

## 10. Related Documents

- [Deployment guide](week4_day6_deployment_guide.md)
- [Machine-readable verification](week4_day6_demo_verification.json)
- [Integration checklist](week4_integration_checklist.md)
- [Open issues](week4_open_issues.md)

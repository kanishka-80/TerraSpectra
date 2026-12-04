# TerraSpectra — Week 4 Engineering Notes & Integration Log

**Engineer:** Ritik (Frontend & GIS Engineering)  
**Schedule:** 2–8 December 2026  
**Branch:** `Ritik`  
**Contract Reference:** `frontend/docs/api_contract.md` (v2.1.0), `frontend/docs/model_output_contract.md` (v2.0.0)

---

## Day 1 — Wednesday, 2 December 2026

### Focus: Week 4 Integration Freeze Candidate & Cross-Team Audit
- Updated `frontend/docs/api_contract.md` to v2.1.0 (Week 4 Integration Freeze Candidate) with Section 8 tracking pending live confirmations from `origin/Kanishka`, `origin/Harsh`, and `origin/khushi`.
- Authored `frontend/docs/final_integration_checklist.md` auditing `frontend/.env`, endpoint contracts, cross-team checklist items, and the end-to-end demo user journey.
- **Commit:** `docs(frontend): record final integration contract and checklist` (`707c82dc`).

---

## Day 2 — Friday, 4 December 2026

### Focus: Live-Smoke Readiness Hardening, Error-State Fixes & Contract Sync

#### 1. Frontend & Service Hardening Completed
- **No Stale/Sample Features on Error, Empty, or Live Idle States (`frontend/src/pages/Dashboard.jsx`):**
  - Fixed `activeFeatures` fallback so `SAMPLE_FEATURES` only appears in Mock Mode idle preview—never on `isError`, `isEmpty`, or Live Mode idle before analysis runs.
  - Replaced the hardcoded `"89.2%"` fallback score with a dynamically computed sample mean in Mock Mode idle and `"--"` when empty/error/live idle.
  - Added `[errorCode]` and `(Request ID: ...)` formatting to `MapView` error banners for live FastAPI debugging.
  - Added non-blocking live backend probe warning banner (`.dashboard-status-warning`) with a `Recheck Backend` action and `pill-warn` state when `model_ready === false`.
  - Updated workspace eyebrow to `HYPERSPECTRAL WORKSPACE • WEEK 4` and `Settings.jsx` build label to `2.1.0 · Week 4 Integration`.
- **System Status Error Tracking (`frontend/src/hooks/usePrediction.js`):**
  - Added `systemStatusError` state captured by `checkBackendStatus()` so failed `/api/v1/system/status` probes in Live Mode are surfaced rather than silently swallowed.
- **Smoke-Check Helper & Guardrails (`frontend/src/services/predictionService.js`):**
  - Added `runBackendSmokeCheck()` probing `GET /health` and `GET /api/v1/system/status` and returning a structured readiness report (`ok`, `isMock`, `healthOk`, `statusOk`, `modelReady`, `activeAdapter`, `executionDevice`, `error`).
  - Added positive-integer validation for `max_tiles` in `submitAnalysis()`.
- **Unit Tests Added:**
  - `frontend/src/services/__tests__/predictionService.test.js`: Added tests for `runBackendSmokeCheck()` (mock mode, `model_ready: false`, and unreachable backend) and `INVALID_MAX_TILES` validation.
  - `frontend/src/services/__tests__/apiClient.test.js`: Added tests for `handleResponse()` parsing structured `ErrorResponse` (`MODEL_NOT_READY` + `X-Request-ID`) and FastAPI HTTP 422 `VALIDATION_ERROR` arrays.
- **Documentation Sync:**
  - Updated `frontend/docs/final_integration_checklist.md` (removed outdated notes about already-removed `/api/v1/status` and `/api/v1/predictions` fallbacks, recorded Day 2 hardening).
  - Updated `frontend/README.md` directory tree and contract version (`v2.1.0`).

#### 2. Blocked / Pending External Dependencies
- **Live Backend Smoke Check:** `frontend/.env` (`VITE_API_BASE_URL=`) remains in Mock Mode pending Kanishka's live FastAPI URL, CORS confirmation (`http://localhost:5173`), final route/legacy `/predict` scope confirmation, and `ErrorResponse` verification.
- **ML & GIS Finalization:** Pending final confirmations from Harsh (`origin/Harsh`) and Khushi (`origin/khushi`) on model metadata, `score_type`, `uncertainty`, and approved demo scene IDs.
- **Local Test/Lint/Build Execution:** Pending execution in user terminal (`cd frontend && npm test && npm run lint && npm run build`) because `run_command` in the agent environment could not execute `powershell`.

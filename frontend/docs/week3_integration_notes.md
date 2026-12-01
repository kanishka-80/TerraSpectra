# TerraSpectra — Week 3 Integration & Testing Report

**Author:** Ritik (Frontend & GIS Engineering)  
**Date:** 30 November 2026 (Week 3 Day 6)  
**Test Runner:** Node.js native test runner (`node:test`, `node:assert/strict`)  
**Verification Status:** Pending local execution (`npm test`, `npm run lint`, `npm run build`)

---

## 1. Week 3 Integration Scope

Week 3 Day 6 hardens the end-to-end connection between the backend API contract (`api_contract.md` v2.0.0), the ML output contract (`model_output_contract.md` v2.0.0), the response adapter, spatial filtering, and the Dashboard UI:

1. **Asynchronous Job Lifecycle:** `POST /api/v1/analyze` → `GET /api/v1/jobs/{job_id}` polling (`queued` → `running` → `completed` | `failed`) via `pollJobUntilComplete` and `usePrediction.runAnalysis`.
2. **System Readiness Surfacing:** `GET /api/v1/system/status` (`model_ready`, `active_adapter`, `model_metadata.device`) surfaced in `Dashboard.jsx`.
3. **Week 3 Mock Parity:** `generateMockAnalysisResponse()` emits contract-compliant `data.features`, `score_type: "softmax_score"`, `mean_score`, and `is_mock: true` alongside backward-compatible `mean_confidence`.

---

## 2. Automated Test Additions (Day 6)

| Suite File | Coverage Added | Key Assertions |
| :--- | :--- | :--- |
| `src/services/__tests__/predictionService.test.js` | Endpoints, Week 3 mock schema, `getJobStatus`, `pollJobUntilComplete` | Verifies `/api/v1/jobs`, `model_ready`, `features` + `score_type`, `queued -> running -> completed` progress callbacks, `INVALID_JOB_ID`, and `JOB_POLL_TIMEOUT`. |
| `src/pages/__tests__/integrationHardening.test.js` | End-to-end Week 3 pipeline & edge cases | Verifies async job → `adaptPredictionResponse` → `applyPredictionFilters` → `calculateFeatureBounds`; failed jobs (`MODEL_NOT_READY`); mixed spatial/non-spatial/unknown-class payloads; `raw_logit` + `null` uncertainty formatting; `EPSG:4326` coordinate bounds. |

---

## 3. Edge Cases & Failure Modes Covered

| Scenario | Handling | Verified In |
| :--- | :--- | :--- |
| **Async Job Queued / Running** | `usePrediction` polls `/api/v1/jobs/{job_id}` and updates `jobStatus` & `jobProgress` (`0..1`) | `predictionService.js`, `usePrediction.js`, `Dashboard.jsx` |
| **Async Job Timeout** | Polling exits after `maxAttempts` with `ApiError(..., 408, "JOB_POLL_TIMEOUT")` | `predictionService.test.js` |
| **Async Job Failed (`MODEL_NOT_READY`)** | Adapter maps terminal `failed` envelope to `status: "error"` with preserved `errorCode` | `integrationHardening.test.js` |
| **Non-Spatial / Tabular Features** | `filterSpatialFeatures` excludes `geometry: null` from Deck.gl while keeping details inspectable | `integrationHardening.test.js` |
| **Unknown Class & Raw Logit Score** | Unknown class mapped safely (`isUnknown: true`), raw logit rendered without `%` scaling, `null` uncertainty rendered as `"Not estimated"` | `integrationHardening.test.js` |
| **Mock vs. Real Provenance** | `is_mock: true` / `active_adapter === "mock"` triggers Demo Mode; real payloads resolve to `"Live Model Output"` | `Dashboard.jsx`, `integrationHardening.test.js` |

---

## 4. Local Verification Commands

Run from `d:\TerraSpectra\frontend`:

```powershell
npm test
npm run lint
npm run build
```

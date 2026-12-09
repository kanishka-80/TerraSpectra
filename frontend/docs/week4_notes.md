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
- **Commit:** `feat(frontend): harden Week 4 Day 2 readiness, error handling, and smoke checks` (`1381f672`).

---

## Day 3 — Saturday, 5 December 2026

### Focus: Raster Artifact Layer (`BitmapLayer`), `LayerControls` Toggle & Live Backend Configuration

#### 1. Tasks Completed
- **Live Backend Connection Configured (`frontend/.env`):**
  - Updated `VITE_API_BASE_URL=http://localhost:8000` to connect the Vite dev server and REST client to Kanishka's local FastAPI backend.
- **Georeferenced Raster Artifact Layer (`frontend/src/map/layers/layerFactory.js`):**
  - Added `resolveRasterUrl(rawUrl, baseUrl)` to resolve relative backend artifact paths (e.g. `/api/v1/results/{job_id}/raster`) against `BASE_URL` while guarding Mock Mode from issuing 404 image requests.
  - Added `buildRasterArtifactLayer(id, rasterUrl, bounds, opts)` returning a Deck.gl `BitmapLayer` with strict `EPSG:4326` `isValidBoundingBox` validation.
- **Adapter Bounds Preservation (`frontend/src/adapters/predictionAdapter.js`):**
  - Updated `adaptPredictionResponse()` and `createEmptyViewModel()` to preserve valid `metadata.bounds` / `metadata.bounding_box` for aligning raster artifacts with patch vectors.
- **Map & Controls Integration (`frontend/src/components/LayerControls.jsx`, `frontend/src/map/MapView.jsx`, `frontend/src/pages/Dashboard.jsx`, `frontend/src/App.css`):**
  - Added a `Raster Overlay` toggle row (`hasRaster` availability state, `raster-icon`, disabled state when no raster artifact is present) in `LayerControls.jsx`.
  - Wired `rasterArtifact` (`{ url, bounds }`) from `Dashboard.jsx` (using `viewModel.artifacts.rasterDownloadUrl` for live non-mock outputs and `metadata.bounds` with `calculateFeatureBounds` fallback) into `MapView.jsx`.
  - Rendered `BitmapLayer` beneath vector layers and added a graceful non-blocking `rasterError` warning banner if the backend raster endpoint fails to load an image texture.
- **Unit Tests Added:**
  - `frontend/src/map/__tests__/layerFactory.test.js`: Added tests for `resolveRasterUrl()` and `buildRasterArtifactLayer()`.
  - `frontend/src/adapters/__tests__/predictionAdapter.test.js`: Added test verifying `metadata.bounds` preservation from `bounding_box`.

#### 2. Verification & Remaining Cross-Team Checks
- **Local Test/Lint/Build Execution:** Pending execution in user terminal (`cd frontend && npm test && npm run lint && npm run build`).
- **Live Backend & Raster Endpoint Check:** Start FastAPI at `http://localhost:8000`, run `npm run dev` in `frontend/`, and verify `/health`, `/api/v1/system/status`, `/api/v1/analyze`, `/api/v1/jobs/{job_id}`, and whether `/api/v1/results/{job_id}/raster` serves a browser-renderable image (PNG/WebP) with CORS headers for `http://localhost:5173`.
- **Commit:** `feat(frontend): add BitmapLayer raster overlay and configure localhost backend` (`a997bd89`).

---

## Day 4 — Sunday, 6 December 2026

### Focus: Multi-Temporal Time-Series Slider (`acquisition_date` Pass Scrubber)

#### 1. Tasks Completed
- **Headless Timeline Aggregation & Stepping (`frontend/src/hooks/usePredictionFilters.js`):**
  - Added `summarizeTimelineDates(features)` to bucket spatial/tabular features chronologically by `acquisition_date` with per-pass `total`, `healthy`, `stressed`, and `nodata` counts.
  - Added `stepTimelineDate(timelineDates, currentDate, delta)` for cycling forward/backward across `"all"` and individual passes.
  - Exposed `timelineDates` directly from `usePredictionFilters(features)`.
- **Multi-Temporal Time-Series Slider (`frontend/src/components/TimeSeriesSlider.jsx`):**
  - Built an interactive temporal pass scrubber with range input, `Previous`/`Next` step buttons, `Play`/`Pause` auto-advance (`1500ms` interval), clickable pass chips with alert indicators, and live patch/alert counts.
  - Automatically hides when `<= 1` acquisition date is present and syncs directly with `dateFilter` / `PredictionFilters`.
- **Map & Styling Integration (`frontend/src/map/MapView.jsx`, `frontend/src/App.css`):**
  - Wrapped `.terra-map-canvas` and `<TimeSeriesSlider />` in `.terra-map-main` so the scrubber sits cleanly below the Deck.gl canvas without obscuring overlays.
- **Unit Tests Added:**
  - `frontend/src/map/__tests__/predictionFilters.test.js`: Added tests for `summarizeTimelineDates()` and `stepTimelineDate()`.

#### 2. Verification & Remaining Checks
- **Local Test/Lint/Build Execution:** `npm test` (114/115 passed before `BitmapLayer` test fix), `npm run build` succeeded in `954ms`. Fixed `BitmapLayer` async-prop test assertion and `MapView.jsx` `useEffect` lint warning in follow-up commit.
- **Commits:** `feat(frontend): add multi-temporal time-series pass slider` (`1427b361`), `fix(frontend): resolve BitmapLayer test assertion and MapView lint warning` (`167f584f`).

---

## Day 5 — Monday, 7 December 2026

### Focus: Vision Transformer (ViT) Spatial Attention Overlay

#### 1. Tasks Completed
- **Adapter Support for ViT Attention Outputs (`frontend/src/adapters/predictionAdapter.js`):**
  - Preserved optional `artifacts.attentionMapUrl` (`attention_map_url` / `vit_attention_url`) and per-feature `attentionScore` (`attention_score` / `vit_attention` / `attention` in `[0, 1]`), defaulting strictly to `null` when omitted.
- **Deck.gl ViT Attention Layer (`frontend/src/map/layers/layerFactory.js`):**
  - Added `getFeatureAttention()`, `colorForAttention()`, and `buildVitAttentionLayer()` to render per-patch ViT attention weights on a warm-amber-to-violet intensity ramp when emitted.
  - Reused `buildRasterArtifactLayer()` to render optional georeferenced `attention_map_url` bitmap overlays (`vit-attention-bitmap-layer`).
- **Controls, Map & Details Integration (`frontend/src/components/LayerControls.jsx`, `frontend/src/map/MapView.jsx`, `frontend/src/pages/Dashboard.jsx`, `frontend/src/components/DetailsPanel.jsx`, `frontend/src/App.css`):**
  - Added `ViT Attention` toggle (`hasAttention` availability check, disabled when no attention output is emitted) to `LayerControls.jsx`.
  - Wired `attentionArtifact` and per-feature `vit-attention-vector-layer` into `MapView.jsx` and `Dashboard.jsx` with live non-mock guards and error-banner fallback.
  - Surfaced `ViT Attention` percentage in `DetailsPanel.jsx` whenever `selectedFeature.attentionScore` is present.
- **Unit Tests Added:**
  - `frontend/src/map/__tests__/layerFactory.test.js`: Added tests for `getFeatureAttention()`, `colorForAttention()`, and `buildVitAttentionLayer()`.
  - `frontend/src/adapters/__tests__/predictionAdapter.test.js`: Added test verifying `attention_map_url` and `attention_score` mapping.

#### 2. Verification & Remaining Checks
- **Local Test/Lint/Build Execution:** Pending execution in user terminal (`cd frontend && npm test && npm run lint && npm run build`).
- **Live Backend Smoke Check:** Still pending live run against `http://localhost:8000` with Kanishka's FastAPI server active.
- **Commit:** `feat(frontend): add toggleable ViT spatial attention overlay` (`de816f9f`).

---

## Day 6 — Tuesday, 8 December 2026

### Focus: Week 4 Final Handoff, Bundle Code-Splitting & End-to-End Integration Suite

#### 1. Tasks Completed
- **Vite 8 / Rolldown Chunk Splitting & Lazy Page Loading (`frontend/vite.config.js`, `frontend/src/App.jsx`, `frontend/src/App.css`):**
  - Configured `build.rolldownOptions.output.codeSplitting.groups` to isolate `deckgl-vendor`, `maplibre-vendor`, and `react-vendor` chunks.
  - Converted `Dashboard`, `MapView`, `DiseaseAnalysis`, `ScanHistory`, and `SettingsPage` imports in `App.jsx` to `React.lazy()` + `<Suspense>` with `.page-loading-fallback`.
- **Week 4 End-to-End Integration Test Suite (`frontend/src/pages/__tests__/week4Integration.test.js`):**
  - Added end-to-end integration test chaining `runBackendSmokeCheck()`, `adaptPredictionResponse()`, `resolveRasterUrl()`, `buildRasterArtifactLayer()` (`BitmapLayer`), `summarizeTimelineDates()`, `stepTimelineDate()`, `applyPredictionFilters()`, `buildVitAttentionLayer()`, `formatModelScore()`, and `getProvenanceInfo()`.
- **Final Documentation & Handoff (`frontend/docs/week4_handoff.md`, `frontend/docs/final_integration_checklist.md`, `frontend/README.md`):**
  - Authored `frontend/docs/week4_handoff.md` summarizing all Week 4 deliverables (Days 1–6), backend/ML/GIS integration contracts, and verification instructions.
  - Updated `frontend/docs/final_integration_checklist.md` and `frontend/README.md` for Week 4 final delivery.

#### 2. Verification & Live Handoff Status
- **Local Verification:** On `4e28fdc8`: `oxlint` (0 warnings, 0 errors across 35 files), `vite build` (`1.38s` with clean split chunks), and `npm test` (120/121 before `USE_MOCK` assertion fix in `63d78714`; final re-run pending after audit fixes).
- **Commits:** `docs(frontend): complete Week 4 handoff, code splitting, and E2E tests` (`4e28fdc8`), `test(frontend): align Week 4 integration smoke-check assertion with USE_MOCK` (`63d78714`).

---

## Final Frontend Audit & Polish — Wednesday, 9 December 2026

### Focus: End-to-End Frontend Audit & Remaining UI/Hook Polish
- **Document Title (`frontend/index.html`):** Updated default `<title>frontend</title>` to `TerraSpectra — Hyperspectral Crop Stress Intelligence`.
- **Encoding & Copy Fix (`frontend/src/App.jsx`):** Fixed `Ã—` mojibake to `×` in video resolution labels and upscaling alerts.
- **Selection & Details Resilience (`frontend/src/hooks/useSelectedFeature.js`, `frontend/src/map/MapView.jsx`, `frontend/src/components/DetailsPanel.jsx`, `frontend/src/App.css`):**
  - Avoided redundant re-adaptation in `useSelectedFeature()` when a feature is already normalized, and checked `stableId` cleanly.
  - Guarded `MapView.jsx` against stale cross-scene selection (`activeSelectedFeature`) when switching datasets or resetting analysis while keeping `isSelectedHidden` active for map filter changes.
  - Added full-row grid span (`.metric-box-full`) for the optional `ViT Spatial Attention` card in `DetailsPanel.jsx`.
- **Live Integration Status:** Codebase is ready for live cross-team sign-off (`http://localhost:8000` in `frontend/.env`, checkboxes tracked in `frontend/docs/final_integration_checklist.md`).

# TerraSpectra — Week 4 Final Integration Checklist

**Owner:** Ritvik (Frontend & GIS Engineering)  
**Branch:** `Ritik`  
**Schedule:** Week 4 (2–8 December 2026) — Day 5 ViT Attention Overlay & Live Integration Readiness (Pending Live Smoke Execution)  
**Contract Reference:** `frontend/docs/api_contract.md` (v2.1.0), `frontend/docs/model_output_contract.md` (v2.0.0)

---

## 1. Environment & Build Baseline Audit (Updated Day 3)

| Item | Current State in `Ritik` Branch | Status | Notes |
| :--- | :--- | :--- | :--- |
| **Frontend Base URL (`frontend/.env`)** | `VITE_API_BASE_URL=http://localhost:8000` | Configured (Live) | Connected to local FastAPI target; clear value to revert to Mock Mode. |
| **Frontend Package Scripts (`frontend/package.json`)** | `dev`, `build`, `lint` (`oxlint`), `test` (`node --test src/**/__tests__/*.test.js`), `preview` | Verified | Local execution pending in user terminal (`powershell` unavailable in agent tool `%PATH%`). |
| **Backend / ML / Data Branches** | `origin/Kanishka`, `origin/Harsh`, `origin/khushi` exist on remote | Pending Sync | Not checked out locally in `Ritik` branch; Harsh & Khushi finalizing ML/data over Days 1–2. |

---

## 2. API Endpoints & Response Contract Audit

| Endpoint | Frontend Implementation (`predictionService.js`) | Contract Alignment | Action Needed (Week 4) |
| :--- | :--- | :--- | :--- |
| `GET /health` | `checkHealth()` & `runBackendSmokeCheck()` → `ENDPOINTS.HEALTH` | Aligned | Verify against live FastAPI server once Kanishka provides URL. |
| `GET /api/v1/system/status` | `checkSystemStatus()` & `runBackendSmokeCheck()` → `ENDPOINTS.SYSTEM_STATUS` (legacy `/api/v1/status` fallback already removed) | Aligned (Pending Live) | Confirm `model_ready`, `active_adapter`, `model_metadata` with Kanishka; `Dashboard.jsx` now surfaces live probe failures with `Recheck Backend`. |
| `POST /api/v1/analyze` | `submitAnalysis()` → `ENDPOINTS.ANALYZE` (legacy `/api/v1/predictions` fallback already removed; validates `bounding_box` & `max_tiles`) | Aligned (Pending Live) | Confirm `AnalysisRequestSchema` (`dataset_id`, `sensor_name`, `bounding_box`, `include_uncertainty`, `max_tiles`) with Kanishka on live server. |
| `GET /api/v1/jobs/{job_id}` | `getJobStatus()` & `pollJobUntilComplete()` → `ENDPOINTS.JOBS` | Aligned | Verify live `queued` → `running` → `completed`/`failed` transitions and polling limits with Kanishka (Day 2). |
| `POST /predict` | `predictDisease()` → `ENDPOINTS.PREDICT_SCAN` | Legacy Leaf Scanner | Confirm with Kanishka whether `/predict` remains active for `Crop Scanner` or is out of Week 4 hyperspectral scope. |

---

## 3. Cross-Team Alignment Checklist

### A. Backend (Kanishka — `Kanishka` branch)
- [ ] Confirm exact live FastAPI base URL and CORS `allow_origins` for local Vite dev (`http://localhost:5173`) and preview/prod origin.
- [ ] Confirm final route set (`/health`, `/api/v1/system/status`, `/api/v1/analyze`, `/api/v1/jobs/{job_id}`) and whether `/api/v1/status` or `/api/v1/predictions` should be removed.
- [ ] Confirm `GET /api/v1/system/status` JSON keys (`status`, `version`, `model_ready`, `active_adapter`, `model_metadata`).
- [ ] Confirm `max_tiles` guardrail (currently `50` in `Dashboard.jsx`) and recommended polling interval / timeout (`DEFAULT_TIMEOUT_MS = 15000`, `intervalMs = 1000`, `maxAttempts = 30`).
- [ ] Confirm `ErrorResponse` JSON structure (`status: "error"`, `error_code`, `message`, `details`) and optional correlation ID header (`X-Request-ID` / `X-Correlation-ID`).
- [ ] Confirm `data.artifacts.raster_download_url` serves a browser-renderable image (PNG/WebP) with CORS `Access-Control-Allow-Origin` for `BitmapLayer`.

### B. ML Pipeline (Harsh — `Harsh` branch, 2-day ML finalization)
- [ ] Confirm final model architecture name, `model_version`, and `checkpoint` identifier emitted by the adapter.
- [ ] Confirm final `classes.yaml` labels (currently `healthy`, `stressed`, `unclassified_nodata`).
- [ ] Confirm final `score_type` (`softmax_score`, `calibrated_confidence`, or `raw_logit`) and whether per-class `scores` object is included per feature.
- [ ] Confirm whether `uncertainty` is populated (`float`) or `null` in the final Week 4 checkpoint.

### C. Data / GIS Pipeline (Khushi — `khushi` branch, 2-day ML/data finalization)
- [ ] Confirm approved demo `dataset_id` / `scene_id` identifiers (currently presets in `Dashboard.jsx`: `AVIRIS_CHENNAI_RICE_01`, `AVIRIS_CHENNAI_RICE_02`, `SAMPLE_DEMO_TILES`).
- [ ] Confirm GeoJSON feature geometry types (`Polygon`, `MultiPolygon`, `Point`, `MultiPoint`) and strict `EPSG:4326` `[longitude, latitude]` coordinate order.
- [ ] Confirm tile metadata fields (`scene_id`, `tile_id`, `sensor`, `acquisition_date`, `crs`, `spatial_resolution_m`, `patch_dimensions` / `dimensions`, `bounds`).

---

## 4. Approved Final Demo User Journey (Day 1 Baseline)

1. **Open Prediction Dashboard (`Map View` → `Dashboard.jsx`):**
   - App probes `GET /api/v1/system/status` on mount, displays readiness device badge (`CUDA` / `CPU` / `MOCK`) and mode pill (`Live API` vs `Demo Mode`).
2. **Select Approved Scene & Run Inference:**
   - User selects an approved `dataset_id` preset and clicks `Run Analysis` (`POST /api/v1/analyze` with `max_tiles: 50`).
   - If backend queues a job, `Dashboard.jsx` polls `GET /api/v1/jobs/{job_id}` and renders the live progress bar (`Queued...` → `Running (XX%)...`).
3. **Inspect Map & Spatial Filters (`MapView.jsx`):**
   - Verify `PROVISIONAL DEMO` banner is shown whenever `isMock` / `active_adapter === "mock"`, and hidden only for verified live model inference.
   - Toggle `Raster Overlay`, `ViT Attention`, `Prediction Polygons`, `Stress Alerts`, and `Tile Grid Outlines` in `LayerControls.jsx`.
   - Filter by `Scene`, `Class`, `Acquisition Date`, keyword search, or `Stress Alerts Only` in `PredictionFilters.jsx`; scrub multi-date passes in `TimeSeriesSlider.jsx`; verify `MapLegend.jsx` counts update live.
4. **Select Feature & Verify Honest Semantics (`DetailsPanel.jsx` & `ModelMetadata.jsx`):**
   - Click a tile/point to inspect class label, explicit score label (`Softmax Score` / `Calibrated Confidence` / `Raw Model Score`), `± uncertainty%` (or `"Not estimated"`), multi-class breakdown, and model/CRS provenance.
   - Verify no unsupported disease diagnosis claims appear on generic vegetation stress alerts.
5. **Failure & Edge-Case Resilience (Hardened Day 2):**
   - `Dashboard.jsx` clears sample/stale features (`[]`) on `isError`, `isEmpty`, and live idle states, formats `[errorCode]` + `X-Request-ID`, and surfaces live `/api/v1/system/status` probe errors with a `Recheck Backend` button.
   - Live smoke verification against unreachable server, HTTP 422/500, and `MODEL_NOT_READY` pending Kanishka's live FastAPI URL.

### Approved Demonstration Scenes & Fixtures (Pending Khushi/Harsh Confirmation)
- **Live / Approved Scene IDs (Target):** `AVIRIS_CHENNAI_RICE_01`, `AVIRIS_CHENNAI_RICE_02` (to be confirmed with Khushi).
- **Local Fallback Fixture Set:** `SAMPLE_DEMO_TILES` (`SAMPLE_FEATURES` in `frontend/src/map/layers/predictionLayer.js`, stamped `_isMock: true`).

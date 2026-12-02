# TerraSpectra — Week 3 Frontend & GIS Integration Handoff Report

**Author:** Ritvik (Frontend / GIS Engineering Lead)  
**Date:** 1 December 2026 (Week 3 Final Delivery)  
**Target Audience:** Kanishka (Backend Lead), Harsh (ML Lead), Khushi (Data Lead)  
**Repository Branch:** `Ritik`

---

## 1. Executive Summary

During Week 3 (25 November – 1 December 2026), Frontend and GIS Engineering transitioned the dashboard from Week 2's foundational GIS scaffold to a model-aware prediction exploration workspace aligned with [model_output_contract.md](model_output_contract.md) and [api_contract.md](api_contract.md) (v2.0.0).

Key Week 3 outcomes:
- Decoupled backend/ML response ingestion via `predictionAdapter.js` with resilient handling for async jobs, unknown classes, missing metadata, and non-spatial records.
- Added multi-geometry Deck.gl rendering (`Polygon`, `MultiPolygon`, `Point`, `MultiPoint`) and real-time spatial/attribute filtering (`PredictionFilters.jsx`, `usePredictionFilters.js`).
- Enforced strict score semantics (`Softmax Score`, `Calibrated Confidence`, `Raw Model Score`), uncertainty labeling, and live-vs-mock provenance badges (`formatPrediction.js`, `ModelMetadata.jsx`, `DetailsPanel.jsx`).
- Built the unified `Dashboard.jsx` exploration workflow with preset datasets, `checkSystemStatus` readiness surfacing, and `GET /api/v1/jobs/{job_id}` async polling (`usePrediction.js`, `predictionService.js`).

---

## 2. Completed Deliverables Checklist

| Deliverable | Status | Files / Components | Summary |
| :--- | :--- | :--- | :--- |
| **Week 3 Contracts & Types** | Completed | `frontend/docs/model_output_contract.md`<br>`frontend/docs/api_contract.md`<br>`frontend/src/types/prediction.js` | Locked v2.0.0 schemas, `SCORE_TYPES`, `JOB_STATUS`, `ADAPTER_MODE`, `formatScore()`, `isKnownClass()`. |
| **Model Prediction Adapter** | Completed | `frontend/src/adapters/predictionAdapter.js` | `adaptPredictionResponse()`, `adaptFeature()`, `createEmptyViewModel()` for Week 3, legacy Week 2, and async job envelopes. |
| **Multi-Geometry & Spatial Filtering** | Completed | `frontend/src/map/layers/layerFactory.js`<br>`frontend/src/hooks/usePredictionFilters.js`<br>`frontend/src/components/PredictionFilters.jsx` | `Polygon`/`MultiPolygon`/`Point`/`MultiPoint`, `filterSpatialFeatures()`, scene/class/date/keyword/alerts-only filters. |
| **Model Transparency & Details** | Completed | `frontend/src/utils/formatPrediction.js`<br>`frontend/src/components/ModelMetadata.jsx`<br>`frontend/src/components/DetailsPanel.jsx` | Explicit score labels, probability breakdown bars, non-spatial badges, provenance tags, hidden-selection banner. |
| **Dynamic Legend & Dashboard** | Completed | `frontend/src/components/MapLegend.jsx`<br>`frontend/src/pages/Dashboard.jsx`<br>`frontend/src/App.jsx` | Live per-class counts, dataset presets, stats strip, readiness pill, async progress bar, embedded `MapView`. |
| **Async Job Polling & Integration Hardening** | Completed | `frontend/src/services/predictionService.js`<br>`frontend/src/hooks/usePrediction.js`<br>`frontend/docs/week3_integration_notes.md` | `getJobStatus()`, `pollJobUntilComplete()`, Week 3 mock envelope parity, `AbortController` cleanup. |
| **Automated Test Suites** | Completed (pending local run) | `src/**/__tests__/*.test.js` | Added contract, adapter, filter, formatting, workflow, service polling, and Week 3 integration hardening suites. |
| **Documentation & Handoff** | Completed | `frontend/README.md`<br>`frontend/docs/week3_notes.md`<br>`frontend/docs/week3_handoff.md` | Updated architecture docs, daily engineering log, and cross-team handoff specifications. |

---

## 3. Backend Integration Handoff (for Kanishka)

1. **Endpoints Integrated:**
   - `GET /health`: Basic liveness probe.
   - `GET /api/v1/system/status`: Probes `model_ready`, `active_adapter` (`real` vs `mock`), and `model_metadata.device` on Dashboard mount.
   - `POST /api/v1/analyze`: Submits `AnalysisRequestSchema` (`dataset_id`, `sensor_name`, `bounding_box`, `include_uncertainty`, `max_tiles`).
   - `GET /api/v1/jobs/{job_id}`: Polled automatically when `/api/v1/analyze` returns `status: "queued"` or `"running"`, surfacing `progress` (`0.0`–`1.0`) until `completed` or `failed`.
2. **Error & Timeout Expectations:**
   - Structured `ErrorResponse` payloads (e.g., `MODEL_NOT_READY`) and HTTP 422 Pydantic validation arrays are mapped to readable UI errors.
   - Polling timeout emits `ApiError` with code `JOB_POLL_TIMEOUT` after `maxAttempts` (default 30 attempts at 1000ms).
3. **Live Switching:**
   - Set `VITE_API_BASE_URL=http://localhost:8000` in `frontend/.env` to switch from mock mode to the live FastAPI backend.

---

## 4. ML & GIS Data Handoff (for Harsh & Khushi)

1. **Class Taxonomy & Unknown Labels:**
   - Confirmed classes remain `healthy` (`0`), `stressed` (`1`, alert), and `unclassified_nodata` (`-1`).
   - Experimental or unrecognized class labels render safely under `Unknown Category` with `isProvisional: true` and live legend/filter counts.
2. **Score & Uncertainty Guardrails:**
   - The UI distinguishes `softmax_score` (`Softmax Score`), `calibrated_confidence` (`Calibrated Confidence`), and `raw_logit` (`Raw Model Score` without `%` scaling).
   - `uncertainty: null` renders explicitly as `"Not estimated"`, and `stressed` alerts never claim confirmed disease pathology without ground-truth verification.
3. **Geospatial Standards:**
   - All spatial layers expect `EPSG:4326` with `[longitude, latitude]` coordinate order (`Polygon`, `MultiPolygon`, `Point`, `MultiPoint`).
   - Records with `geometry: null` are isolated by `filterSpatialFeatures()` so Deck.gl never crashes while metadata remains inspectable.

---

## 5. Next Steps & Week 4 Roadmap

1. **Live End-to-End Smoke Verification:** Run `npm test`, `npm run lint`, and `npm run build` in `frontend/` and test live `/api/v1/analyze` + `/api/v1/jobs/{job_id}` against Kanishka's FastAPI server with Harsh's checkpoint loaded.
2. **Raster Artifact Layer (`BitmapLayer`):** Render `data.artifacts.raster_download_url` overlays directly alongside GeoJSON patch vectors.
3. **Multi-Temporal Time-Series Slider:** Scrub across multi-date `acquisition_date` passes for temporal stress progression analysis.
4. **ViT Attention Overlay:** Add optional toggleable layer for Vision Transformer spatial attention maps when emitted by the ML pipeline.

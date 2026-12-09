# TerraSpectra — Week 4 Frontend & GIS Final Integration Handoff

**Author:** Ritvik (Frontend / GIS Engineering Lead)  
**Date:** 8 December 2026 (Week 4 Final Delivery)  
**Target Audience:** Kanishka (Backend Lead), Harsh (ML Lead), Khushi (Data Lead)  
**Repository Branch:** `Ritik`  
**Contract References:** [api_contract.md](api_contract.md) (v2.1.0), [model_output_contract.md](model_output_contract.md) (v2.0.0)

---

## 1. Executive Summary

During Week 4 (2–8 December 2026), Frontend and GIS Engineering hardened the production integration baseline, connected `frontend/.env` to `http://localhost:8000`, and delivered all remaining roadmap layers and performance polish:
- **Live-Smoke Readiness & Error Resilience:** `runBackendSmokeCheck()`, `systemStatusError` live probe banner + `Recheck Backend` action, structured `[errorCode]` + `X-Request-ID` formatting, and elimination of stale/sample feature leakage on `isError`, `isEmpty`, and live idle states.
- **Raster Artifact Overlay (`BitmapLayer`):** Georeferenced rendering of `data.artifacts.raster_download_url` with `EPSG:4326` `bounds` alignment, `resolveRasterUrl()` mock-mode protection, and a `Raster Overlay` toggle in `LayerControls.jsx`.
- **Multi-Temporal Time-Series Slider:** Interactive `TimeSeriesSlider.jsx` scrubber with `Play`/`Pause`, `Previous`/`Next` stepping, per-pass stress alert badges, and direct synchronization with `PredictionFilters.jsx`.
- **ViT Spatial Attention Overlay:** Optional toggleable layer supporting both georeferenced `attention_map_url` bitmaps and per-patch `attention_score` weights, plus `ViT Attention` inspection in `DetailsPanel.jsx`.
- **Bundle & Performance Polish:** Route-level `React.lazy()` + `<Suspense>` in `App.jsx` paired with Vite 8 / Rolldown vendor chunk splitting (`deckgl-vendor`, `maplibre-vendor`, `react-vendor`).

---

## 2. Week 4 Deliverables Summary (Days 1–6)

| Day | Deliverable | Key Files | Summary |
| :--- | :--- | :--- | :--- |
| **Day 1** | **Contract Freeze & Checklist** | `frontend/docs/api_contract.md`<br>`frontend/docs/final_integration_checklist.md` | Locked v2.1.0 contract freeze candidate and cross-team integration checklist (`707c82dc`). |
| **Day 2** | **Readiness & Smoke Hardening** | `frontend/src/services/predictionService.js`<br>`frontend/src/hooks/usePrediction.js`<br>`frontend/src/pages/Dashboard.jsx` | Added `runBackendSmokeCheck()`, `systemStatusError`, `[errorCode]` + `requestId` formatting, and clean empty/error states (`1381f672`). |
| **Day 3** | **Raster `BitmapLayer` & `localhost:8000`** | `frontend/.env`<br>`frontend/src/map/layers/layerFactory.js`<br>`frontend/src/adapters/predictionAdapter.js`<br>`frontend/src/components/LayerControls.jsx` | Configured `VITE_API_BASE_URL=http://localhost:8000`, added `resolveRasterUrl()` + `buildRasterArtifactLayer()`, preserved `metadata.bounds`, and added `Raster Overlay` toggle (`a997bd89`). |
| **Day 4** | **Multi-Temporal Time-Series Slider** | `frontend/src/components/TimeSeriesSlider.jsx`<br>`frontend/src/hooks/usePredictionFilters.js`<br>`frontend/src/map/MapView.jsx` | Added `summarizeTimelineDates()`, `stepTimelineDate()`, interactive pass scrubber with playback, and `BitmapLayer`/lint fixes (`1427b361`, `167f584f`). |
| **Day 5** | **ViT Spatial Attention Overlay** | `frontend/src/map/layers/layerFactory.js`<br>`frontend/src/components/DetailsPanel.jsx`<br>`frontend/src/components/LayerControls.jsx` | Added `buildVitAttentionLayer()`, `attention_map_url` & `attention_score` mapping, `ViT Attention` toggle, and DetailsPanel readout (`de816f9f`). |
| **Day 6** | **Code-Splitting, E2E Suite & Handoff** | `frontend/vite.config.js`<br>`frontend/src/App.jsx`<br>`frontend/src/pages/__tests__/week4Integration.test.js`<br>`frontend/docs/week4_handoff.md` | Added Rolldown vendor chunking, lazy page loading, Week 4 E2E test suite, and final handoff docs (`4e28fdc8`, `63d78714`). |

---

## 3. Integration Expectations for Live Team Sign-Off

### Backend (Kanishka — `Kanishka` branch)
1. Serve FastAPI at `http://localhost:8000` (or update `frontend/.env` `VITE_API_BASE_URL`) with CORS allowing `http://localhost:5173`.
2. Confirm endpoints: `GET /health`, `GET /api/v1/system/status`, `POST /api/v1/analyze`, `GET /api/v1/jobs/{job_id}`, and legacy `POST /predict` scope.
3. Ensure `data.artifacts.raster_download_url` (and optional `data.artifacts.attention_map_url`) serve browser-renderable PNG/WebP images with CORS headers for Deck.gl `BitmapLayer`.

### ML & GIS Pipelines (Harsh & Khushi — `Harsh` / `khushi` branches)
1. Confirm final `model_name`, `model_version`, `checkpoint`, `score_type`, `uncertainty`, and `classes.yaml` labels.
2. Confirm approved demo `dataset_id`s (`AVIRIS_CHENNAI_RICE_01`, `AVIRIS_CHENNAI_RICE_02`), `EPSG:4326` `[longitude, latitude]` coordinates, and multi-date `acquisition_date` values for `TimeSeriesSlider`.
3. Optional ViT attention maps can be emitted either via `data.artifacts.attention_map_url` or per-feature `properties.attention_score` in `[0, 1]`.

---

## 4. Verification Commands

Run from `d:\TerraSpectra\frontend`:

```powershell
npm test
npm run lint
npm run build
npm run dev
```

To revert to offline Mock Mode for standalone UI demos, clear `VITE_API_BASE_URL=` in `frontend/.env`.

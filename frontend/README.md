# TerraSpectra — Frontend & GIS Engineering

**Role:** Frontend / GIS Engineering Lead (Ritvik)  
**Project:** TerraSpectra — Hyperspectral Crop Stress Intelligence Platform  
**Tech Stack:** React 19, Vite 8, Deck.gl 9, MapLibre GL, Lucide React, Oxlint  

---

## 1. Overview

The TerraSpectra Frontend is a model-aware web application and GIS dashboard engineered to visualize hyperspectral crop stress analytics, asynchronous inference workflows, and spatial field metadata. It connects to the FastAPI backend service (Kanishka) and presents outputs from the 3D-CNN / ViT machine learning pipelines (Harsh & Khushi).

### Key Features (Week 3–4 Deliverables)
- **Prediction Exploration Dashboard (`Dashboard.jsx`):**
  - Preset dataset/scene selector (`AVIRIS_CHENNAI_RICE_01`, `AVIRIS_CHENNAI_RICE_02`, `SAMPLE_DEMO_TILES`), `Run Analysis` trigger, quick stats strip, system readiness device pill, live probe error banner (`Recheck Backend`), and Live API vs. Demo Mode indicator.
- **Asynchronous Job Polling & Resilience:**
  - `POST /api/v1/analyze` integration with automatic polling of `GET /api/v1/jobs/{job_id}` (`queued` → `running` → `completed` / `failed`), `runBackendSmokeCheck()` diagnostics, `AbortController` cancellation, and accessible progress feedback (`role="progressbar"`).
- **Decoupled Model Response Adapter (`predictionAdapter.js`):**
  - Adapts Week 3–4 `StandardResponseEnvelope`, legacy Week 2 payloads, async job envelopes, `metadata.bounds`, ViT `attention_score` / `attention_map_url`, unknown class categories, missing optional metadata, and non-spatial/tabular records into a consistent `PredictionViewModel`.
- **Interactive Deck.gl Geospatial Map (`MapView.jsx`):**
  - Multi-geometry rendering (`Polygon`, `MultiPolygon`, `Point`, `MultiPoint`), georeferenced raster artifact `BitmapLayer`, toggleable `ViT Attention` overlay, and `filterSpatialFeatures()` protection against `geometry: null`.
  - Carto Positron basemap via MapLibre GL in WGS-84 / `EPSG:4326`.
  - Real-time `PredictionFilters` (Scene, Class, Acquisition Date, Keyword Search, Stress Alerts Only) and `TimeSeriesSlider` pass scrubber synchronized with `MapLegend` counts and `DetailsPanel` hidden-selection warnings.
- **Model Transparency & Score Semantics (`formatPrediction.js`, `ModelMetadata.jsx`, `DetailsPanel.jsx`):**
  - Enforces explicit score labeling (`Softmax Score`, `Calibrated Confidence`, `Raw Model Score`) without conflating numeric scores with disease probability.
  - Displays multi-class score breakdowns, uncertainty estimation (`± X.X%` or `"Not estimated"`), checkpoint/device provenance, and Live vs. Mock badges.
- **Zero-Dependency Test Suite:**
  - Unit and integration tests running on Node.js native test runner (`npm test`).

---

## 2. Getting Started

### Prerequisites
- Node.js `v20+` or `v24+`
- npm `v10+`

### Installation & Startup
```bash
# Navigate to the frontend directory
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### Verification Scripts
```bash
# Run unit and integration test suites
npm test

# Run Oxlint linter
npm run lint

# Production build
npm run build
```

---

## 3. Environment Configuration & Mock vs. Real Mode

The frontend automatically toggles between **Mock Mode** and **Live Backend Mode** based on `frontend/.env`.

### Local Mock Mode (Default)
When `VITE_API_BASE_URL` is omitted or empty:
```env
# frontend/.env
VITE_API_BASE_URL=
```
- The frontend operates with an internal switchable mock adapter (`predictionService.js`).
- Mock responses conform to the Week 3 `StandardResponseEnvelope` (`data.features`, `score_type`, `mean_score`, `is_mock: true`, and `mean_confidence` compatibility).
- All mock payloads are stamped with `_isMock: true` and surfaced with demo banners so sample fixtures are never mistaken for real crop predictions.

### Live Backend Mode
To connect to Kanishka's running FastAPI backend:
```env
# frontend/.env
VITE_API_BASE_URL=http://localhost:8000
```
- REST calls are dispatched to `/health`, `/api/v1/system/status`, `/api/v1/analyze`, and `/api/v1/jobs/{job_id}`.
- Network errors, timeouts (`TIMEOUT` / `JOB_POLL_TIMEOUT`), and Pydantic validation errors (`HTTP_422`) are captured into structured `ApiError` instances with retry actions.

---

## 4. Geospatial & ML Data Contract

### Coordinate Reference System (CRS)
- **Standard:** `EPSG:4326` (WGS-84).
- **Coordinate Order:** `[longitude, latitude]` per GeoJSON RFC 7946 (e.g., `[80.205, 13.085]`).
- **Bounding Box:** `[min_lon, min_lat, max_lon, max_lat]`.

### Classification Taxonomy
Aligned with `ml/configs/classes.yaml` by Harsh:
- **Class 0 (`healthy`):** Normal spectral reflectance; emerald green fill.
- **Class 1 (`stressed`):** Red-edge / water-absorption anomaly; coral red fill; tagged with **Alert Class**.
- **Class -1 (`unclassified_nodata`):** Background or cloud mask; neutral slate fill.
- **Unknown / Provisional Categories:** Unrecognized labels from experimental checkpoints fall back cleanly to an `Unknown Category` badge without crashing.

---

## 5. Project Directory Structure

```text
frontend/
├── docs/
│   ├── api_contract.md              # Frontend/Backend/ML contract specification (v2.1.0)
│   ├── final_integration_checklist.md # Week 4 final integration audit & cross-team checklist
│   ├── model_output_contract.md     # Week 3 ML, GIS & backend alignment contract (v2.0.0)
│   ├── integration_test_notes.md    # Week 2 integration test report
│   ├── week2_handoff.md             # Week 2 handoff report
│   ├── week2_notes.md               # Week 2 daily execution log (Days 1–7)
│   ├── week3_integration_notes.md   # Week 3 integration & edge-case verification report
│   ├── week3_handoff.md             # Week 3 final handoff report
│   ├── week3_notes.md               # Week 3 daily execution log (Days 1–7)
│   ├── week4_handoff.md             # Week 4 final integration handoff report
│   └── week4_notes.md               # Week 4 daily execution log (Days 1–6)
├── public/                          # Static assets & SVG icons
├── src/
│   ├── adapters/
│   │   ├── __tests__/               # Adapter fixture tests (predictionAdapter.test.js)
│   │   └── predictionAdapter.js     # Decoupled API-to-ViewModel response adapter
│   ├── assets/                      # Branding images & hero illustrations
│   ├── components/
│   │   ├── DetailsPanel.jsx         # Feature inspection panel, score breakdown & hidden-selection notice
│   │   ├── LayerControls.jsx        # Multi-layer visibility toggles
│   │   ├── MapLegend.jsx            # Dynamic category legend with live counts
│   │   ├── ModelMetadata.jsx        # Model architecture, checkpoint, device & provenance card
│   │   ├── PredictionFilters.jsx    # Scene, class, date, keyword & alert filter bar
│   │   └── TimeSeriesSlider.jsx     # Multi-temporal acquisition_date pass scrubber
│   ├── hooks/
│   │   ├── usePrediction.js         # Inference lifecycle + async job polling + system readiness
│   │   ├── usePredictionFilters.js  # Pure filter reducers & reactive filter hook
│   │   └── useSelectedFeature.js    # Feature selection, hover & stable ID sync
│   ├── map/
│   │   ├── __tests__/               # Layer, fixture & filter tests
│   │   ├── layers/
│   │   │   ├── layerFactory.js      # Deck.gl GeoJsonLayer builders, multi-geom & spatial guards
│   │   │   └── predictionLayer.js   # Contract-compliant GeoJSON sample fixtures
│   │   └── MapView.jsx              # Interactive Deck.gl + MapLibre GIS map
│   ├── pages/
│   │   ├── __tests__/               # Workflow & integration hardening tests
│   │   ├── Dashboard.jsx            # Unified Week 3 prediction exploration dashboard
│   │   ├── DiseaseAnalysis.jsx      # Diagnostic view
│   │   ├── ScanHistory.jsx          # Historical scans
│   │   └── Settings.jsx             # Preferences & configuration
│   ├── services/
│   │   ├── __tests__/               # API client & prediction service tests
│   │   ├── apiClient.js             # Centralized fetch wrapper with timeout & error parsing
│   │   └── predictionService.js     # Endpoints, async job polling & Week 3 mock adapter
│   ├── types/
│   │   ├── __tests__/               # Contract & score helper tests
│   │   └── prediction.js            # Typed interfaces, score types, job statuses & normalizers
│   ├── utils/
│   │   ├── __tests__/               # Score & provenance formatting tests
│   │   └── formatPrediction.js      # Strict score, uncertainty, GSD & provenance formatters
│   ├── App.css                      # Responsive layouts & GIS styling
│   ├── App.jsx                      # Root navigation & application shell
│   └── main.jsx                     # React 19 entry point
├── package.json
└── vite.config.js
```

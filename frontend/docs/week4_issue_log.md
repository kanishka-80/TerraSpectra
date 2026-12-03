# TerraSpectra — Week 4 Frontend & GIS Issue Log

**Auditor:** Ritvik (Frontend & GIS Engineering)  
**Date:** 2 December 2026 (Week 4 Day 1)  
**Scope:** Full audit of `frontend/src/` against `api_contract.md` (v2.1.0), `model_output_contract.md` (v2.0.0), and Week 4 reliability/GIS guardrails.

---

## Prioritized Issue Summary

| ID | Priority | Category | Location | Summary | Target Fix Day |
| :--- | :---: | :--- | :--- | :--- | :---: |
| **W4-01** | **Blocker (P0)** | Cross-Team / Env | `frontend/.env`, `Kanishka` / `Harsh` / `khushi` branches | No live backend/ML endpoint URL or merged `backend/`/`ml/` schemas checked in on `Ritik` branch yet; `VITE_API_BASE_URL` is blank. | Day 1–2 |
| **W4-02** | **Defect (P1)** | Stale / Fallback State | `frontend/src/pages/Dashboard.jsx` (L68–70, L99–105) | On API error or empty response, `Dashboard` silently falls back to `SAMPLE_FEATURES` and hardcoded `"89.2%"` mean score instead of empty/error stats (`"--"` / `"Unavailable"`). | Day 2 |
| **W4-03** | **Defect (P1)** | Adapter / Selection Sync | `frontend/src/hooks/useSelectedFeature.js` (L21–30) | Uses legacy `normalizePredictionFeature` (`types/prediction.js`) instead of `adaptFeature` (`predictionAdapter.js`), omitting `scoreFormatted`, `isUnknown`, and `hasGeometry` consistency. | Day 2–3 |
| **W4-04** | **Defect (P1)** | Map Interaction | `frontend/src/map/MapView.jsx` | `selectedFeature` is not cleared when `features` changes (e.g., switching dataset preset and running a new analysis), risking stale `DetailsPanel` data from a prior scene. | Day 3 |
| **W4-05** | **Defect (P1)** | Contract Cleanup | `frontend/src/services/predictionService.js` (L21–24, L130–161) | Temporary Week 2 fallback routes (`/api/v1/status`, `/api/v1/predictions`) remain active alongside v2.0.0 endpoints; should be audited/removed once Kanishka freezes routes. | Day 2 |
| **W4-06** | **Defect (P1)** | Guardrails / Claims | `frontend/src/pages/DiseaseAnalysis.jsx`, `frontend/src/pages/ScanHistory.jsx`, `frontend/src/App.jsx` (L1800–1854) | Static mock data presents hardcoded disease names (`Rice Blast`, `Bacterial Leaf Blight`, `94.2%` confidence) without live model wiring; must stay clearly labeled as static prototype or scoped cleanly so it never contradicts ML guardrails. | Day 4 |
| **W4-07** | **Polish (P2)** | Config & Deployment | `frontend/.env.example` | Missing committed `.env.example` template documenting `VITE_API_BASE_URL` safely (only local `.env` exists). | Day 6 |
| **W4-08** | **Polish (P2)** | UI Copy | `frontend/src/pages/Dashboard.jsx` (L114) | Eyebrow badge still displays `HYPERSPECTRAL WORKSPACE • WEEK 3`; update to product-neutral label (`HYPERSPECTRAL WORKSPACE`). | Day 4 |
| **W4-09** | **Polish (P2)** | Observability | `frontend/src/services/apiClient.js` | Capture optional `X-Request-ID` / `X-Correlation-ID` response header in `ApiError` / debug context if exposed by Kanishka's Week 4 Day 4 logging updates. | Day 2 |

---

## Detailed Defect Notes

### W4-02 — `Dashboard.jsx` Silent Fallback to `SAMPLE_FEATURES` & Hardcoded `"89.2%"` on Error/Empty
- **Observed Behavior:**
  - `activeFeatures` (`Dashboard.jsx:68-70`) evaluates `viewModel?.features?.length ? viewModel.features : SAMPLE_FEATURES`. When `runAnalysis` fails (`isError === true`) or returns zero features (`isEmpty === true`), `viewModel` is `null` or empty, causing `Dashboard` to keep showing `SAMPLE_FEATURES` underneath the error banner.
  - `scoreFormatted` (`Dashboard.jsx:99-105`) falls back to the hardcoded string `"89.2%"` whenever `viewModel?.metrics?.meanScore` is not a number.
- **Expected Behavior (Week 4 Guardrail):**
  - Before any analysis is run (`isIdle`), showing `SAMPLE_FEATURES` as an explicit baseline demo preview is acceptable if clearly badged; once `isError` or `isEmpty` occurs after a user action, `activeFeatures` must be `[]` and stats strip values must show `"--"` / `"0"` rather than invented `"89.2%"` or stale sample tiles.

### W4-03 — `useSelectedFeature.js` Dual Normalization Path
- **Observed Behavior:** `useSelectedFeature.js` imports `normalizePredictionFeature` from `types/prediction.js` instead of `adaptFeature` from `adapters/predictionAdapter.js`.
- **Risk:** `normalizePredictionFeature` does not set `isUnknown`, `scoreFormatted`, or `hasGeometry`, and skips `adaptFeature`'s unified metadata/score normalization if raw features are passed directly (e.g., `MapView` on About page).

### W4-04 — Stale Selection Across Scene / Dataset Changes in `MapView.jsx`
- **Observed Behavior:** `MapView.jsx` holds `useSelectedFeature()` state independently of `features` prop updates.
- **Risk:** Switching from `AVIRIS_CHENNAI_RICE_01` to `AVIRIS_CHENNAI_RICE_02` and re-running analysis leaves the previous scene's selected feature in `DetailsPanel` until manually clicked away.

### W4-06 — Static Disease Mock Claims in Non-Map Pages
- **Observed Behavior:** `DiseaseAnalysis.jsx` (`mockDiseases`), `ScanHistory.jsx` (`mockHistory`), and `App.jsx` (`#section-ai`) show hardcoded rice disease predictions (`Rice Blast`, `94.2%`).
- **Expected Behavior:** Clearly label static UI preview cards as non-live design previews and ensure the primary Week 4 demonstration journey uses `Map View` (`Dashboard.jsx`) with honest physiological stress classes (`healthy`, `stressed`, `unclassified_nodata`).

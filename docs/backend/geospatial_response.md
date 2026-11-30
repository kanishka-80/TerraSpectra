
# Geospatial Prediction Response Contract

## 1. Overview

Week 3 Day 5 introduces geospatial prediction response
formatting for the TerraSpectra backend.

The implementation converts validated model-shaped
prediction results into structured spatial metadata,
prediction metrics and GeoJSON Point features.

Existing prediction fields and request context are preserved.

## 2. Implementation Files

- backend/app/schemas/geospatial_response.py
- backend/app/services/result_formatter.py
- backend/app/services/inference_service.py
- backend/tests/test_geospatial_response.py

## 3. Response Architecture

Prediction Request
    -> Bounded Inference Execution
    -> Original Output Validation
    -> Geospatial Result Formatter
    -> Final Output Validation
    -> Standard Response Envelope

The existing POST /api/v1/predictions endpoint remains
unchanged.

## 4. Response Metadata

The formatted response supports:

- Dataset identifier
- Sensor identifier
- Requested scene identifier
- Requested tile identifier
- Observed scene identifiers
- Observed tile identifiers
- Requested bounding box
- Frontend coordinate reference system
- Model name and version
- Execution device
- Label confirmation status
- Mock provenance
- Patch count
- Mapped feature count
- Unmapped feature count

Requested identifiers are preserved separately from
observed scene and tile identifiers.

## 5. Spatial Feature Properties

Each formatted prediction feature supports:

- Unique feature identifier
- Sample index
- Predicted class identifier
- Predicted class label
- Prediction score
- Score type
- Class probabilities
- Optional uncertainty
- Scene identifier
- Tile identifier
- Patch identifier
- Source metadata
- Row and column indices
- Coordinate verification status
- Mock provenance

Feature identifiers combine the prediction job ID
and sample index.

## 6. Coordinate Handling

Frontend geometry uses EPSG:4326 longitude and latitude.

Coordinates must satisfy:

- Longitude between -180 and 180.
- Latitude between -90 and 90.
- Exactly two finite numeric values.
- Explicit provider coordinate verification.
- Explicit EPSG:4326 coordinate reference system.

The proposed coordinates_verified field must be
the boolean value True.

This field represents a provider assertion and does
not independently prove coordinate accuracy.

## 7. Geometry Policy

Verified WGS84 coordinates produce Point geometry.

Missing, unverified or projected coordinates produce
null geometry.

Invalid coordinates explicitly marked as verified
are rejected.

The formatter does not fabricate coordinates from
row indices, column indices or requested bounding boxes.

Polygon generation and CRS transformation are not
implemented.

## 8. Prediction Metrics

The formatted metrics include:

- Dominant predicted class
- Class distribution
- Mean prediction score
- Score type
- Optional mean uncertainty

Existing class labels are preserved without introducing
unconfirmed disease or risk classifications.

The softmax_probability score type follows the
current provisional ML output contract.

Scores are not represented as calibrated probabilities.

## 9. Uncertainty Handling

When include_uncertainty is False, formatted feature
uncertainty and mean uncertainty are set to null.

Legacy prediction fields remain unchanged for backward
compatibility.

Complete uncertainty suppression across legacy fields
requires additional contract confirmation.

## 10. Backward Compatibility

Existing mock and synthetic test outputs remain unchanged
by the geospatial formatter.

Existing model prediction fields and request context
remain available.

Formatted metadata, metrics and features are added to
validated model-shaped responses.

No existing API endpoint is removed or renamed.

## 11. Verification Results

Week 3 Day 5 verification:

- 32 new geospatial tests passed.
- 308 total backend regression tests passed.
- Zero failed tests.
- Python compilation passed.
- No broken requirements found.
- One existing Starlette deprecation warning.

Test coverage includes:

- Verified Point geometry.
- Spatial metadata preservation.
- Prediction metrics.
- Mapped and unmapped feature counts.
- Missing and unverified coordinates.
- Projected coordinate handling.
- Invalid verified coordinate rejection.
- Column alias normalization.
- Conflicting column rejection.
- Formatted uncertainty suppression.
- Original result preservation.
- Provisional class label preservation.
- Mock and synthetic backward compatibility.
- Duplicate sample index rejection.
- Inference service integration.
- Invalid geometry failure propagation.

All model-shaped test outputs are fabricated fixtures.
No actual trained ML inference is performed.

## 12. Known Limitations

- Approved trained model checkpoint remains unavailable.
- Verified real data provider integration remains pending.
- Provider coordinate verification contract is provisional.
- CRS transformation is not implemented.
- CRS transformation round-trip testing remains pending.
- Patch polygon generation is not implemented.
- Geographic containment within requested bounds is
  not independently verified.
- Confirmed disease and risk taxonomy remains unavailable.
- Full frontend contract compatibility remains unverified.
- Live browser and CORS verification remain pending.
- Legacy uncertainty fields remain unchanged.
- Formatting occurs outside the bounded execution deadline.
- Response size and formatting memory limits require review.
- Mock output is not converted into spatial features.
- Existing Day 4 integration limitations remain open.

## 13. Next Milestone

Week 3 Day 6 will focus on end-to-end backend integration,
execution performance measurements, environment
compatibility, serialization verification and failure
recovery testing.

Real inference verification requires an approved checkpoint
and verified data provider.

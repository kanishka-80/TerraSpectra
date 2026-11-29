/**
 * TerraSpectra — MapLegend Component (Week 3 Refined)
 *
 * Week 3 Day 5 Deliverable
 *
 * Displays color-coded prediction layer categories dynamically aligned with
 * categories actually returned by the ML model / API:
 *   • Confirmed Categories (Healthy, Stressed Alert, NoData)
 *   • Unmapped / Unknown Categories returned by experimental models
 *   • Real-time visible feature count per category
 *   • Active layer counter
 *   • Clear distinction between sample demo data and real model predictions
 */

import {
  CLASS_METADATA,
  CONFIRMED_CLASSES,
} from "../types/prediction.js";

export default function MapLegend({
  isDemo = true,
  visibleCategories = null,
  categoryCounts = {},
  activeLayerCount = 1,
}) {
  // Primary confirmed classes
  const defaultList = [
    CONFIRMED_CLASSES.HEALTHY,
    CONFIRMED_CLASSES.STRESSED,
    CONFIRMED_CLASSES.NODATA,
  ];

  if (isDemo) {
    defaultList.push("demo", "uncertain");
  }

  // Combine default categories with any dynamically discovered categories from API
  const allKnownSet = new Set(defaultList);
  if (Array.isArray(visibleCategories)) {
    visibleCategories.forEach((c) => {
      if (c) allKnownSet.add(c.toLowerCase());
    });
  }

  const categoryKeys = Array.from(allKnownSet);

  return (
    <aside className="map-legend" aria-label="Map Legend">
      <div className="map-legend-header">
        <div className="legend-title-group">
          <h4>Spectral Prediction Legend</h4>
          <span className="legend-badge">
            {isDemo ? "Sample / Demo" : "Model Output"}
          </span>
        </div>
        <span className="legend-layer-count">
          {activeLayerCount} layer{activeLayerCount !== 1 ? "s" : ""} active
        </span>
      </div>

      <div className="map-legend-items" role="list">
        {categoryKeys.map((key) => {
          const lower = key.toLowerCase();
          const meta = CLASS_METADATA[lower] || {
            id: 999,
            name: key,
            hex: "#8c96a0",
            isAlert: false,
            isProvisional: true,
            isUnknown: true,
          };

          const count = typeof categoryCounts[lower] === "number" ? categoryCounts[lower] : null;

          return (
            <div key={key} className="legend-item" role="listitem">
              <span
                className="legend-color-box"
                style={{ backgroundColor: meta.hex }}
                aria-hidden="true"
              />

              <div className="legend-item-info">
                <span className="legend-item-label">
                  {meta.name}
                  {count !== null && (
                    <span className="legend-item-count" title={`${count} visible`}>
                      ({count})
                    </span>
                  )}
                </span>

                {meta.isAlert && (
                  <span className="alert-pill" title="Early stress alert">
                    Alert
                  </span>
                )}
                {meta.isUnknown && (
                  <span className="provisional-pill" title="Unrecognized class from model output">
                    Unknown
                  </span>
                )}
                {meta.isProvisional && !meta.isUnknown && (
                  <span className="provisional-pill" title="Provisional category awaiting ML confirmation">
                    Provisional
                  </span>
                )}
              </div>
            </div>
          );
        })}
      </div>

      <div className="map-legend-footer" role="note">
        <span className="info-icon" aria-hidden="true">ⓘ</span>
        <p>
          {isDemo
            ? "DEMO: Geometry and categories are sample placeholders. Not real farm crop stress predictions."
            : "EPSG:4326 | Predictions derived from hyperspectral 3D-CNN / ViT pipeline."}
        </p>
      </div>
    </aside>
  );
}

/**
 * TerraSpectra — Interactive Prediction Map View (Week 3 Refined)
 *
 * Full-featured geospatial visualization dashboard incorporating:
 *   • Multi-layer Deck.gl rendering (Polygons, MultiPolygons, Points, Boundaries, Alerts)
 *   • MapLibre GL Carto Positron basemap
 *   • Real-time reactive PredictionFilters (Scene, Class, Date, Keyword Search, Alerts Only)
 *   • Interactive selection and hover tooltips synchronized with DetailsPanel
 *   • LayerControls for granular visibility toggling
 *   • MapLegend reflecting confirmed ML categories vs provisional demo data
 *   • Graceful handling of empty, filtered, loading, and error states
 */

import { useState, useMemo, useCallback } from "react";
import DeckGL from "@deck.gl/react";
import Map, { NavigationControl } from "react-map-gl/maplibre";
import { AlertCircle, RefreshCw, Layers, FilterX } from "lucide-react";

import { setWorkerUrl } from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import "maplibre-gl/dist/maplibre-gl.css";
import { getMapDemoNotice } from "../utils/mapDemoNotice.js";

import { SAMPLE_FEATURES } from "./layers/predictionLayer.js";
import {
  buildRasterArtifactLayer,
  buildVitAttentionLayer,
  buildPredictionLayer,
  buildStressAlertLayer,
  buildTileBoundaryLayer,
  getFeatureAttention,
} from "./layers/layerFactory.js";
import { isValidBoundingBox } from "../types/prediction.js";

import { useSelectedFeature } from "../hooks/useSelectedFeature.js";
import { usePredictionFilters } from "../hooks/usePredictionFilters.js";
import MapLegend from "../components/MapLegend.jsx";
import DetailsPanel from "../components/DetailsPanel.jsx";
import LayerControls from "../components/LayerControls.jsx";
import PredictionFilters from "../components/PredictionFilters.jsx";
import TimeSeriesSlider from "../components/TimeSeriesSlider.jsx";

// Configure the Vite-bundled MapLibre v6 worker before creating maps.
setWorkerUrl(workerUrl);

const INITIAL_VIEW_STATE = {
  longitude: 80.207,
  latitude: 13.086,
  zoom: 14,
  pitch: 15,
  bearing: 0,
};

export default function MapView({
  features = SAMPLE_FEATURES,
  rasterArtifact = null,
  attentionArtifact = null,
  isDemo = true,
  isSampleFixture = false,
  isLoading = false,
  errorMessage = null,
  onRetry = null,
}) {
  // Layer visibility state
  const [layerVisibility, setLayerVisibility] = useState({
    raster: true,
    attention: true,
    predictions: true,
    alerts: true,
    boundaries: true,
  });
  const [rasterErrorState, setRasterErrorState] = useState(null);
  const [attentionErrorState, setAttentionErrorState] = useState(null);

  const rasterError =
    rasterErrorState &&
    rasterArtifact?.url &&
    rasterErrorState.url === rasterArtifact.url
      ? rasterErrorState.message
      : null;

  const attentionError =
    attentionErrorState &&
    attentionArtifact?.url &&
    attentionErrorState.url === attentionArtifact.url
      ? attentionErrorState.message
      : null;

  const hasRaster = Boolean(
    rasterArtifact?.url && isValidBoundingBox(rasterArtifact?.bounds)
  );
  const hasAttentionArtifact = Boolean(
    attentionArtifact?.url && isValidBoundingBox(attentionArtifact?.bounds)
  );

  // Feature selection & hover hook
  const {
    selectedFeature,
    selectedFeatureId,
    hoveredFeature,
    handleFeatureClick,
    handleFeatureHover,
    resetSelection,
  } = useSelectedFeature();

  // Ensure features is a safe memoized array
  const safeFeatures = useMemo(
    () => (Array.isArray(features) ? features : []),
    [features]
  );

  const demoNotice = getMapDemoNotice({
    isDemo,
    isSampleFixture: isSampleFixture || features === SAMPLE_FEATURES,
    features: safeFeatures,
  });

  const hasAttentionFeatures = useMemo(
    () => safeFeatures.some((f) => getFeatureAttention(f) !== null),
    [safeFeatures]
  );

  const hasAttention = hasAttentionArtifact || hasAttentionFeatures;

  // Spatial & attribute filters hook
  const {
    sceneFilter,
    classFilter,
    dateFilter,
    searchQuery,
    alertsOnly,
    isFiltered,
    availableScenes,
    availableClasses,
    availableDates,
    timelineDates,
    filteredFeatures,
    counts,
    setSceneFilter,
    setClassFilter,
    setDateFilter,
    setSearchQuery,
    setAlertsOnly,
    resetFilters,
  } = usePredictionFilters(safeFeatures);

  // Toggle layer visibility
  const handleToggleLayer = useCallback((layerKey) => {
    setLayerVisibility((prev) => ({
      ...prev,
      [layerKey]: !prev[layerKey],
    }));
  }, []);

  // Compute scene quick summary from currently visible / filtered features
  const sceneSummary = useMemo(() => {
    return {
      total: counts.visible,
      healthy: counts.healthy,
      stressed: counts.stressed,
    };
  }, [counts]);

  // Clear stale selection if the underlying dataset changed and no longer contains the feature
  const activeSelectedFeature = useMemo(() => {
    if (!selectedFeature) return null;
    const sId = selectedFeature.stableId || selectedFeature.id;
    const existsInDataset = safeFeatures.some(
      (f) =>
        f.id === sId ||
        f.stableId === sId ||
        f.properties?.tile_id === sId ||
        f.properties?.feature_id === sId
    );
    return existsInDataset ? selectedFeature : null;
  }, [selectedFeature, safeFeatures]);

  // Check if the currently selected feature is hidden by active filter criteria
  const isSelectedHidden = useMemo(() => {
    if (!activeSelectedFeature) return false;
    const sId = activeSelectedFeature.stableId || activeSelectedFeature.id;
    return !filteredFeatures.some(
      (f) =>
        f.id === sId ||
        f.stableId === sId ||
        f.properties?.tile_id === sId ||
        f.properties?.feature_id === sId
    );
  }, [activeSelectedFeature, filteredFeatures]);

  // Compute category counts for MapLegend based on active filtered features
  const categoryCounts = useMemo(() => {
    const cCounts = {};
    for (const f of filteredFeatures) {
      const cls = (f.className || f.properties?.class || "").toLowerCase();
      if (cls) {
        cCounts[cls] = (cCounts[cls] || 0) + 1;
      }
    }
    return cCounts;
  }, [filteredFeatures]);

  // Compute Deck.gl layers dynamically based on visibility, selection, and filtered features
  const layers = useMemo(() => {
    const activeLayers = [];

    // 0. Georeferenced Raster Artifact Layer (Bottom-most)
    if (hasRaster && layerVisibility.raster) {
      const rasterLayer = buildRasterArtifactLayer(
        "raster-artifact-layer",
        rasterArtifact.url,
        rasterArtifact.bounds,
        {
          onError: () => {
            setRasterErrorState({
              url: rasterArtifact.url,
              message: "Raster artifact image could not be loaded from backend.",
            });
          },
        }
      );
      if (rasterLayer) activeLayers.push(rasterLayer);
    }

    // 0b. Georeferenced ViT Attention Bitmap Layer (when emitted as raster artifact)
    if (hasAttentionArtifact && layerVisibility.attention) {
      const attentionBitmap = buildRasterArtifactLayer(
        "vit-attention-bitmap-layer",
        attentionArtifact.url,
        attentionArtifact.bounds,
        {
          opacity: 0.6,
          onError: () => {
            setAttentionErrorState({
              url: attentionArtifact.url,
              message: "ViT attention map image could not be loaded from backend.",
            });
          },
        }
      );
      if (attentionBitmap) activeLayers.push(attentionBitmap);
    }

    if (filteredFeatures.length === 0) return activeLayers;

    // 1. Boundary Grid layer
    if (layerVisibility.boundaries) {
      const boundaryLayer = buildTileBoundaryLayer(
        "tile-boundaries-layer",
        filteredFeatures
      );
      if (boundaryLayer) activeLayers.push(boundaryLayer);
    }

    // 2. Primary Prediction Overlay (Middle)
    if (layerVisibility.predictions) {
      const predLayer = buildPredictionLayer(
        "prediction-overlay-layer",
        filteredFeatures,
        {
          selectedFeatureId,
          onClick: handleFeatureClick,
          onHover: handleFeatureHover,
        }
      );
      if (predLayer) activeLayers.push(predLayer);
    }

    // 2b. Per-Patch ViT Attention Overlay (when emitted as feature weights)
    if (hasAttentionFeatures && layerVisibility.attention) {
      const attentionVectorLayer = buildVitAttentionLayer(
        "vit-attention-vector-layer",
        filteredFeatures
      );
      if (attentionVectorLayer) activeLayers.push(attentionVectorLayer);
    }

    // 3. Stress Alert Highlights (Top)
    if (layerVisibility.alerts) {
      const alertLayer = buildStressAlertLayer(
        "stress-alert-highlight-layer",
        filteredFeatures,
        {
          onClick: handleFeatureClick,
        }
      );
      if (alertLayer) activeLayers.push(alertLayer);
    }

    return activeLayers;
  }, [
    hasRaster,
    rasterArtifact,
    hasAttentionArtifact,
    attentionArtifact,
    hasAttentionFeatures,
    filteredFeatures,
    layerVisibility,
    selectedFeatureId,
    handleFeatureClick,
    handleFeatureHover,
  ]);

  // Check if all available layers are hidden
  const allLayersHidden =
    !layerVisibility.predictions &&
    !layerVisibility.alerts &&
    !layerVisibility.boundaries &&
    (!hasRaster || !layerVisibility.raster) &&
    (!hasAttention || !layerVisibility.attention);

  const activeLayerCount = Object.entries(layerVisibility).filter(
    ([key, enabled]) =>
      Boolean(enabled) &&
      (key !== "raster" || hasRaster) &&
      (key !== "attention" || hasAttention)
  ).length;

  return (
    <div
      className="terra-map-container"
      role="region"
      aria-label="Hyperspectral Prediction Map"
    >
      {/* Top Demo Banner */}
      {demoNotice && (
        <div className="terra-map-demo-banner" role="banner">
          <span className="demo-tag">{demoNotice.title}</span>
          <span>{demoNotice.message}</span>
        </div>
      )}

      {/* Main Map Viewport + Multi-Temporal Scrubber */}
      <div className="terra-map-main">
        <div className="terra-map-canvas">
        <DeckGL
          initialViewState={INITIAL_VIEW_STATE}
          controller={true}
          layers={layers}
          onClick={handleFeatureClick}
          getCursor={({ isHovering }) => (isHovering ? "pointer" : "default")}
        >
          <Map
            mapStyle="https://basemaps.cartocdn.com/gl/positron-gl-style/style.json"
            reuseMaps
          >
            <NavigationControl position="top-right" />
          </Map>
        </DeckGL>

        {/* Hover Tooltip */}
        {hoveredFeature && (
          <div
            className="map-hover-tooltip"
            role="tooltip"
            aria-hidden="true"
          >
            <strong>{hoveredFeature.label}</strong>
            <div className="tooltip-sub">
              <span>{hoveredFeature.classDisplayName}</span>
              {typeof hoveredFeature.score === "number" && (
                <span> | Score: {(hoveredFeature.score * 100).toFixed(0)}%</span>
              )}
            </div>
          </div>
        )}

        {/* Empty State Overlay if no raw features or raster exist */}
        {safeFeatures.length === 0 && !hasRaster && !hasAttentionArtifact && !isLoading && (
          <div className="map-overlay-message empty-overlay">
            <Layers size={36} />
            <h4>No Prediction Layers Available</h4>
            <p>
              Submit an analysis request or configure backend endpoints to load
              hyperspectral prediction overlays.
            </p>
            {onRetry && (
              <button type="button" className="retry-btn" onClick={onRetry}>
                <RefreshCw size={14} /> Reload Data
              </button>
            )}
          </div>
        )}

        {/* Filtered Out Empty State: Raw features exist, but active filters matched 0 */}
        {safeFeatures.length > 0 && filteredFeatures.length === 0 && !isLoading && (
          <div className="map-overlay-message empty-overlay">
            <FilterX size={36} />
            <h4>No Features Match Active Filters</h4>
            <p>
              None of the {safeFeatures.length} available features meet the selected filter criteria.
            </p>
            <button type="button" className="retry-btn" onClick={resetFilters}>
              <RefreshCw size={14} /> Reset Filters
            </button>
          </div>
        )}

        {/* All Layers Hidden Overlay */}
        {allLayersHidden && (filteredFeatures.length > 0 || hasRaster || hasAttention) && (
          <div className="map-overlay-message hidden-layers-overlay">
            <Layers size={32} />
            <h4>All Map Layers Hidden</h4>
            <p>Use the Map Layers panel on the right to toggle visible overlays.</p>
            <button
              type="button"
              className="retry-btn"
              onClick={() =>
                setLayerVisibility({
                  raster: true,
                  attention: true,
                  predictions: true,
                  alerts: true,
                  boundaries: true,
                })
              }
            >
              Show All Layers
            </button>
          </div>
        )}

        {/* Raster / ViT Attention Artifact Load Warning */}
        {(rasterError || attentionError) && !errorMessage && (
          <div className="map-raster-warning" role="status">
            <AlertCircle size={15} />
            <span>{rasterError || attentionError}</span>
          </div>
        )}

        {/* Loading State Overlay */}
        {isLoading && (
          <div className="map-overlay-message loading-overlay">
            <RefreshCw size={32} className="spin-icon" />
            <h4>Processing Hyperspectral Overlays...</h4>
            <p>Rendering Deck.gl layers and spatial geometries.</p>
          </div>
        )}

        {/* Error State Banner */}
        {errorMessage && (
          <div className="map-error-banner" role="alert">
            <AlertCircle size={18} />
            <span>{errorMessage}</span>
            {onRetry && (
              <button type="button" className="error-retry-action" onClick={onRetry}>
                Retry
              </button>
            )}
          </div>
        )}
        </div>

        <TimeSeriesSlider
          timelineDates={timelineDates}
          activeDate={dateFilter}
          onDateChange={setDateFilter}
          totalFeatures={counts.total}
        />
      </div>

      {/* Sidebar with Prediction Filters, Layer Controls, Legend, and Feature Details Panel */}
      <div className="terra-map-sidebar">
        <PredictionFilters
          sceneFilter={sceneFilter}
          classFilter={classFilter}
          dateFilter={dateFilter}
          searchQuery={searchQuery}
          alertsOnly={alertsOnly}
          isFiltered={isFiltered}
          availableScenes={availableScenes}
          availableClasses={availableClasses}
          availableDates={availableDates}
          counts={counts}
          onSceneChange={setSceneFilter}
          onClassChange={setClassFilter}
          onDateChange={setDateFilter}
          onSearchChange={setSearchQuery}
          onAlertsOnlyToggle={setAlertsOnly}
          onResetFilters={resetFilters}
        />

        <LayerControls
          layerVisibility={layerVisibility}
          onToggleLayer={handleToggleLayer}
          totalFeatures={counts.visible}
          hasRaster={hasRaster}
          hasAttention={hasAttention}
        />

        <MapLegend
          isDemo={isDemo}
          activeLayerCount={activeLayerCount}
          visibleCategories={availableClasses}
          categoryCounts={categoryCounts}
        />

        <DetailsPanel
          selectedFeature={activeSelectedFeature}
          onResetSelection={resetSelection}
          isDemo={isDemo}
          sceneSummary={sceneSummary}
          isSelectedHidden={isSelectedHidden}
        />
      </div>
    </div>
  );
}

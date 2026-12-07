/**
 * TerraSpectra — Prediction Exploration Dashboard Page
 *
 * Week 3 Day 5 Deliverable
 *
 * Full dashboard workflow connecting:
 *   • Hyperspectral dataset / scene intake
 *   • Bounded analysis request submission via usePrediction
 *   • Dynamic stats overview (Scenes, Total Patches, Alerts, Mean Score)
 *   • Interactive Deck.gl GIS visualization with PredictionFilters
 *   • Comprehensive loading, error, empty, and mock status feedback
 */

import { useState, useCallback, useEffect } from "react";
import {
  Activity,
  Play,
  RotateCcw,
  Sparkles,
  AlertTriangle,
  Layers,
  Database,
  BarChart3,
  Cpu,
} from "lucide-react";

import MapView from "../map/MapView.jsx";
import { SAMPLE_FEATURES } from "../map/layers/predictionLayer.js";
import {
  calculateFeatureBounds,
  resolveRasterUrl,
} from "../map/layers/layerFactory.js";
import { usePrediction } from "../hooks/usePrediction.js";
import { BASE_URL } from "../services/apiClient.js";
import { formatModelScore } from "../utils/formatPrediction.js";
import { JOB_STATUS, isValidBoundingBox } from "../types/prediction.js";

const PRESET_DATASETS = [
  {
    id: "AVIRIS_CHENNAI_RICE_01",
    label: "AVIRIS-NG Chennai Rice Pass 01 (South)",
    sensor: "AVIRIS-NG",
    bbox: [80.200, 13.080, 80.215, 13.095],
  },
  {
    id: "AVIRIS_CHENNAI_RICE_02",
    label: "AVIRIS-NG Chennai Rice Pass 02 (North)",
    sensor: "AVIRIS-NG",
    bbox: [80.205, 13.085, 80.220, 13.100],
  },
  {
    id: "SAMPLE_DEMO_TILES",
    label: "Local Sample Geometries (Test Fixtures)",
    sensor: "Synthetic Benchmark",
    bbox: [80.200, 13.080, 80.218, 13.095],
  },
];

export default function Dashboard() {
  const [selectedDatasetId, setSelectedDatasetId] = useState(
    PRESET_DATASETS[0].id
  );

  const {
    runAnalysis,
    isLoading,
    isEmpty,
    isError,
    errorMessage,
    errorCode,
    errorRequestId,
    viewModel,
    jobStatus,
    jobProgress,
    systemStatus,
    systemStatusError,
    checkBackendStatus,
    isMockMode,
    reset,
  } = usePrediction();

  const handleRecheckStatus = useCallback(() => {
    checkBackendStatus().catch(() => {
      // System status error is captured in systemStatusError
    });
  }, [checkBackendStatus]);

  useEffect(() => {
    handleRecheckStatus();
  }, [handleRecheckStatus]);

  const showSampleFallback =
    isMockMode && !viewModel && !isLoading && !isError && !isEmpty;

  const isDemoMode = Boolean(
    isMockMode ||
      viewModel?.isMock ||
      systemStatus?.active_adapter === "mock" ||
      showSampleFallback
  );

  const modelNotReady =
    systemStatus && systemStatus.model_ready === false;

  const progressPct =
    typeof jobProgress === "number"
      ? Math.max(0, Math.min(100, Math.round(jobProgress * 100)))
      : null;

  // Active features: never display stale/sample features on error, empty result, or live idle state
  const activeFeatures = viewModel?.features?.length
    ? viewModel.features
    : showSampleFallback
    ? SAMPLE_FEATURES
    : [];

  // Resolve optional backend raster & ViT attention artifact overlays (live non-mock outputs only)
  const resolvedRasterUrl =
    viewModel && !viewModel.isMock
      ? resolveRasterUrl(viewModel.artifacts?.rasterDownloadUrl, BASE_URL)
      : null;
  const resolvedAttentionUrl =
    viewModel && !viewModel.isMock
      ? resolveRasterUrl(viewModel.artifacts?.attentionMapUrl, BASE_URL)
      : null;
  const resolvedRasterBounds = isValidBoundingBox(viewModel?.metadata?.bounds)
    ? viewModel.metadata.bounds
    : calculateFeatureBounds(activeFeatures);
  const rasterArtifact =
    resolvedRasterUrl && isValidBoundingBox(resolvedRasterBounds)
      ? { url: resolvedRasterUrl, bounds: resolvedRasterBounds }
      : null;
  const attentionArtifact =
    resolvedAttentionUrl && isValidBoundingBox(resolvedRasterBounds)
      ? { url: resolvedAttentionUrl, bounds: resolvedRasterBounds }
      : null;

  // Selected dataset config
  const currentDataset =
    PRESET_DATASETS.find((d) => d.id === selectedDatasetId) ||
    PRESET_DATASETS[0];

  // Submit analysis request for current dataset
  const handleRunAnalysis = useCallback(async () => {
    await runAnalysis({
      dataset_id: currentDataset.id,
      sensor_name: currentDataset.sensor,
      bounding_box: currentDataset.bbox,
      include_uncertainty: true,
      max_tiles: 50,
    });
  }, [runAnalysis, currentDataset]);

  // Derive metrics
  const totalTiles = viewModel?.metrics?.totalFeatures ?? activeFeatures.length;
  const alertCount =
    viewModel?.metrics?.alertCount ??
    activeFeatures.filter(
      (f) =>
        f.isAlert ||
        f.className === "stressed" ||
        f.properties?.class === "stressed"
    ).length;

  const sampleMeanScore = showSampleFallback
    ? SAMPLE_FEATURES.reduce((sum, f) => {
        const val = f.properties?.score ?? f.properties?.confidence;
        return typeof val === "number" ? sum + val : sum;
      }, 0) / SAMPLE_FEATURES.length
    : null;

  const scoreFormatted =
    typeof viewModel?.metrics?.meanScore === "number"
      ? formatModelScore(
          viewModel.metrics.meanScore,
          viewModel.metrics.scoreType
        ).formatted
      : typeof sampleMeanScore === "number"
      ? formatModelScore(sampleMeanScore).formatted
      : "--";

  const formattedErrorMessage = isError
    ? [
        errorCode ? `[${errorCode}]` : null,
        errorMessage || "Prediction analysis failed.",
        errorRequestId ? `(Request ID: ${errorRequestId})` : null,
      ]
        .filter(Boolean)
        .join(" ")
    : null;

  return (
    <div className="prediction-dashboard" role="main" aria-label="Prediction Dashboard">
      {/* Top Action & Preset Selection Bar */}
      <div className="dashboard-control-bar">
        <div className="dashboard-title-area">
          <div className="dashboard-eyebrow">
            <Activity size={14} />
            <span>HYPERSPECTRAL WORKSPACE • WEEK 4</span>
          </div>
          <h2>Prediction Exploration Dashboard</h2>
          <p className="dashboard-subtitle">
            Model-aware GIS dashboard with interactive spatial filtering, multi-geometry rendering, and transparent provenance.
          </p>
        </div>

        <div className="dashboard-actions">
          {/* Dataset Selector */}
          <div className="dataset-select-wrapper">
            <Database size={15} className="select-icon" />
            <select
              className="dataset-dropdown"
              value={selectedDatasetId}
              onChange={(e) => setSelectedDatasetId(e.target.value)}
              aria-label="Select Dataset"
              disabled={isLoading}
            >
              {PRESET_DATASETS.map((ds) => (
                <option key={ds.id} value={ds.id}>
                  {ds.label}
                </option>
              ))}
            </select>
          </div>

          {/* Run Inference Button */}
          <button
            type="button"
            className="run-analysis-btn"
            onClick={handleRunAnalysis}
            disabled={isLoading}
            aria-busy={isLoading}
          >
            {isLoading ? (
              <>
                <RotateCcw size={15} className="spin-icon" />
                <span>
                  {jobStatus === JOB_STATUS.QUEUED
                    ? "Queued..."
                    : jobStatus === JOB_STATUS.RUNNING && progressPct !== null
                    ? `Running (${progressPct}%)...`
                    : "Running Inference..."}
                </span>
              </>
            ) : (
              <>
                <Play size={15} />
                <span>Run Analysis</span>
              </>
            )}
          </button>

          {/* Reset Action */}
          {viewModel && (
            <button
              type="button"
              className="dashboard-reset-btn"
              onClick={reset}
              title="Reset dashboard to baseline"
            >
              <RotateCcw size={14} />
            </button>
          )}

          {/* System Readiness & Mode Badge */}
          {systemStatus?.model_metadata?.device && (
            <div
              className={`dashboard-readiness-pill ${
                modelNotReady ? "pill-warn" : ""
              }`}
              title={`Adapter: ${systemStatus.active_adapter || "unknown"} | Model: ${
                systemStatus.model_metadata?.name || "Standard"
              }`}
            >
              <Cpu size={12} />
              <span>
                {modelNotReady
                  ? "Model Not Ready"
                  : String(systemStatus.model_metadata.device).toUpperCase()}
              </span>
            </div>
          )}

          <div
            className={`dashboard-mode-pill ${
              isDemoMode ? "pill-mock" : "pill-live"
            }`}
            title={
              isDemoMode
                ? "Running with mock fallback adapter"
                : "Connected to live API service"
            }
          >
            <Sparkles size={12} />
            <span>{isDemoMode ? "Demo Mode" : "Live API"}</span>
          </div>
        </div>
      </div>

      {/* Live Backend Status Probe Warning */}
      {!isMockMode && systemStatusError && (
        <div className="dashboard-status-warning" role="status">
          <div className="status-warning-text">
            <AlertTriangle size={16} />
            <span>
              Backend status check failed ({systemStatusError.errorCode}):{" "}
              {systemStatusError.message}
            </span>
          </div>
          <button
            type="button"
            className="status-recheck-btn"
            onClick={handleRecheckStatus}
          >
            <RotateCcw size={13} />
            <span>Recheck Backend</span>
          </button>
        </div>
      )}

      {/* Asynchronous Job Progress Bar */}
      {isLoading &&
        (jobStatus === JOB_STATUS.QUEUED || jobStatus === JOB_STATUS.RUNNING) && (
          <div
            className="dashboard-job-progress"
            role="progressbar"
            aria-label="Asynchronous inference progress"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={progressPct ?? 0}
          >
            <div className="job-progress-header">
              <span>
                {jobStatus === JOB_STATUS.QUEUED
                  ? "Inference job queued on backend..."
                  : "Running hyperspectral model inference..."}
              </span>
              <strong>{progressPct !== null ? `${progressPct}%` : "Pending"}</strong>
            </div>
            <div className="job-progress-track">
              <div
                className="job-progress-fill"
                style={{ width: `${progressPct ?? 15}%` }}
              />
            </div>
          </div>
        )}

      {/* Quick Stats Overview Strip */}
      <div className="dashboard-stats-strip" role="region" aria-label="Analysis Summary">
        <div className="stat-strip-item">
          <div className="stat-strip-icon icon-blue">
            <Layers size={18} />
          </div>
          <div>
            <span className="stat-strip-label">Spatial Patches</span>
            <strong className="stat-strip-value">{totalTiles}</strong>
          </div>
        </div>

        <div className="stat-strip-item">
          <div className="stat-strip-icon icon-red">
            <AlertTriangle size={18} />
          </div>
          <div>
            <span className="stat-strip-label">Stress Alerts</span>
            <strong className="stat-strip-value">{alertCount}</strong>
          </div>
        </div>

        <div className="stat-strip-item">
          <div className="stat-strip-icon icon-green">
            <BarChart3 size={18} />
          </div>
          <div>
            <span className="stat-strip-label">Mean Model Score</span>
            <strong className="stat-strip-value">{scoreFormatted}</strong>
          </div>
        </div>

        <div className="stat-strip-item">
          <div className="stat-strip-icon icon-slate">
            <Database size={18} />
          </div>
          <div>
            <span className="stat-strip-label">Active Scene</span>
            <strong className="stat-strip-value scene-name-text">
              {currentDataset.id}
            </strong>
          </div>
        </div>
      </div>

      {/* Full Map View Component with Integrated Filters and Details */}
      <div className="dashboard-map-wrapper">
        <MapView
          features={activeFeatures}
          rasterArtifact={rasterArtifact}
          attentionArtifact={attentionArtifact}
          isDemo={isDemoMode}
          isLoading={isLoading}
          errorMessage={formattedErrorMessage}
          onRetry={handleRunAnalysis}
        />
      </div>
    </div>
  );
}

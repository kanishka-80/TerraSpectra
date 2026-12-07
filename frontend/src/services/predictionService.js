/**
 * TerraSpectra — Prediction Service (Week 4 Final Integration)
 *
 * Implements the frozen backend contract (`frontend/docs/api_contract.md` v2.1.0):
 *   • Health check: GET /health
 *   • System status: GET /api/v1/system/status
 *   • Analysis inference: POST /api/v1/analyze (AnalysisRequestSchema)
 *   • Async job polling: GET /api/v1/jobs/{job_id} (JobStatusEnvelope)
 *   • Leaf scanner fallback: POST /predict (multipart)
 *
 * Provides a high-fidelity switchable mock adapter for local UI development.
 * All mock responses are clearly stamped with { _isMock: true }.
 */

import { apiGet, apiPost, ApiError, USE_MOCK } from "./apiClient.js";
import { SAMPLE_FEATURES } from "../map/layers/predictionLayer.js";
import {
  JOB_STATUS,
  SCORE_TYPES,
  isValidBoundingBox,
} from "../types/prediction.js";

// ─── ENDPOINTS (Frozen Week 4 Contract) ───────────────────────────────────────

export const ENDPOINTS = {
  HEALTH: "/health",
  SYSTEM_STATUS: "/api/v1/system/status",
  ANALYZE: "/api/v1/analyze",
  JOBS: "/api/v1/jobs",
  PREDICT_SCAN: "/predict",
};

// ─── MOCK FIXTURES ────────────────────────────────────────────────────────────

export const MOCK_HEALTH_RESPONSE = {
  _isMock: true,
  status: "healthy",
  service: "TerraSpectra Backend (Local Mock Adapter)",
  version: "0.3.0-mock",
  mockNotice: "Running local mock adapter. Set VITE_API_BASE_URL to connect to the live backend.",
};

export const MOCK_SYSTEM_STATUS_RESPONSE = {
  _isMock: true,
  status: "operational",
  service: "TerraSpectra Intelligence Service",
  version: "0.3.0-mock",
  startup_completed: true,
  model_ready: false,
  mock_available: true,
  real_inference_available: false,
  analysis_available: true,
  active_adapter: "mock",
  model_metadata: null,
  timestamp: new Date().toISOString(),
  mockNotice: "Running local mock adapter. Set VITE_API_BASE_URL to connect to the live backend.",
};

/**
 * Generate a contract-compliant mock analysis response envelope.
 * Aligned with Week 3 StandardResponseEnvelope and ML class taxonomy.
 *
 * @param {object} [requestData]
 * @returns {object} StandardResponseEnvelope
 */
export function generateMockAnalysisResponse(requestData = {}) {
  const datasetId = requestData.dataset_id || "AVIRIS_CHENNAI_RICE_01";
  const sensor = requestData.sensor_name || "AVIRIS-NG";
  const bbox = requestData.bounding_box || [80.200, 13.080, 80.215, 13.095];

  const matchingFeatures = SAMPLE_FEATURES.filter(
    (feature) => feature.properties?.metadata?.scene_id === datasetId
  );
  const selectedFeatures =
    matchingFeatures.length > 0 ? matchingFeatures : SAMPLE_FEATURES;

  const mockFeatures = selectedFeatures.map((feature) => {
    const props = feature.properties || {};
    const score =
      typeof props.score === "number"
        ? props.score
        : typeof props.confidence === "number"
        ? props.confidence
        : null;

    return {
      ...feature,
      properties: {
        ...props,
        score,
        score_type: props.score_type || SCORE_TYPES.SOFTMAX_SCORE,
        _isMock: true,
        _isSampleFixture: true,
      },
    };
  });

  const classCounts = {};
  let scoreSum = 0;
  let scoreCount = 0;
  let uncertaintySum = 0;
  let uncertaintyCount = 0;

  for (const feature of mockFeatures) {
    const props = feature.properties || {};
    const cls = props.class || "unclassified_nodata";
    classCounts[cls] = (classCounts[cls] || 0) + 1;

    if (typeof props.score === "number") {
      scoreSum += props.score;
      scoreCount += 1;
    }
    if (typeof props.uncertainty === "number") {
      uncertaintySum += props.uncertainty;
      uncertaintyCount += 1;
    }
  }

  const totalCount = mockFeatures.length || 1;
  const classDistribution = {};
  let dominantClass = "healthy";
  let maxCount = -1;

  for (const [cls, count] of Object.entries(classCounts)) {
    classDistribution[cls] = Number((count / totalCount).toFixed(3));
    if (count > maxCount) {
      maxCount = count;
      dominantClass = cls;
    }
  }

  const meanScore =
    scoreCount > 0 ? Number((scoreSum / scoreCount).toFixed(3)) : 0.885;
  const meanUncertainty =
    uncertaintyCount > 0
      ? Number((uncertaintySum / uncertaintyCount).toFixed(3))
      : 0.062;
  const jobId = requestData.job_id || `job_mock_${Date.now()}`;

  return {
    _isMock: true,
    _isSampleFixture: true,
    status: "success",
    timestamp: new Date().toISOString(),
    job_id: jobId,
    message: "SIMULATED RESULT — Demo mock adapter output. Not real crop disease predictions.",
    mockNotice: "SIMULATED RESULT — Demo mock adapter output. Not real crop disease predictions.",
    data: {
      job_id: jobId,
      metadata: {
        _isSampleFixture: true,
        scene_id: datasetId,
        sensor,
        crs: "EPSG:4326",
        acquisition_date: "2026-10-15T09:30:00Z",
        spatial_dimensions: { height: 256, width: 256 },
        patch_dimensions: [32, 32],
        spatial_resolution_m: 4.0,
        model_name: "3D-CNN Baseline (Mock)",
        model_version: "v0.3.0-mock",
        checkpoint: null,
        execution_device: "mock",
        is_mock: true,
        bounding_box: bbox,
      },
      metrics: {
        dominant_class: dominantClass,
        class_distribution: classDistribution,
        mean_score: meanScore,
        score_type: SCORE_TYPES.SOFTMAX_SCORE,
        mean_confidence: meanScore,
        mean_uncertainty: meanUncertainty,
      },
      features: mockFeatures,
      artifacts: {},
    },
  };
}

export const MOCK_PREDICTION_SCAN = {
  _isMock: true,
  status: "success",
  message: "SIMULATED RESULT — Scanner mock adapter output.",
  mockNotice: "SIMULATED RESULT — Scanner mock adapter output.",
  data: {
    disease: "Early Blight (Sample Output)",
    confidence: 0.912,
    recommendation: "Provisional diagnostic — submit for field verification.",
  },
};

// ─── PUBLIC SERVICE API ───────────────────────────────────────────────────────

/**
 * Check whether the backend service is healthy.
 * @returns {Promise<object>}
 */
export async function checkHealth() {
  if (USE_MOCK) {
    return MOCK_HEALTH_RESPONSE;
  }
  return apiGet(ENDPOINTS.HEALTH);
}

/**
 * Check backend operational status, version, and ML model readiness.
 * @returns {Promise<object>}
 */
export async function checkSystemStatus() {
  if (USE_MOCK) {
    return MOCK_SYSTEM_STATUS_RESPONSE;
  }
  return apiGet(ENDPOINTS.SYSTEM_STATUS);
}

/**
 * Submit an analysis inference request following AnalysisRequestSchema.
 *
 * @param {object} payload
 * @param {string} [payload.dataset_id]
 * @param {string} [payload.sensor_name]
 * @param {number[]} [payload.bounding_box] - [min_lon, min_lat, max_lon, max_lat]
 * @param {boolean} [payload.include_uncertainty=true]
 * @param {number} [payload.max_tiles=50]
 * @param {boolean} [payload.async_execution=false]
 * @returns {Promise<object>} StandardResponseEnvelope or JobStatusEnvelope
 */
export async function submitAnalysis(payload = {}) {
  if (
    payload?.bounding_box !== undefined &&
    !isValidBoundingBox(payload.bounding_box)
  ) {
    throw new ApiError(
      "Invalid EPSG:4326 bounding_box coordinates: expected [min_lon, min_lat, max_lon, max_lat].",
      400,
      "INVALID_BOUNDING_BOX"
    );
  }

  if (
    payload?.max_tiles !== undefined &&
    (!Number.isInteger(payload.max_tiles) || payload.max_tiles < 1)
  ) {
    throw new ApiError(
      "Invalid max_tiles guardrail: expected a positive integer.",
      400,
      "INVALID_MAX_TILES"
    );
  }

  if (USE_MOCK) {
    // Simulate brief network latency for realistic UI state handling
    await new Promise((resolve) => setTimeout(resolve, 350));
    return generateMockAnalysisResponse(payload);
  }
  return apiPost(ENDPOINTS.ANALYZE, payload);
}

/**
 * Run a lightweight Day 2 contract smoke check against /health and /api/v1/system/status.
 * Returns a structured diagnostic summary without throwing on backend errors.
 *
 * @param {object} [options]
 * @param {() => Promise<object>} [options.fetchHealth=checkHealth]
 * @param {() => Promise<object>} [options.fetchStatus=checkSystemStatus]
 * @returns {Promise<object>}
 */
export async function runBackendSmokeCheck(options = {}) {
  const { fetchHealth = checkHealth, fetchStatus = checkSystemStatus } = options;
  const checkedAt = new Date().toISOString();

  try {
    const [health, systemStatus] = await Promise.all([
      fetchHealth(),
      fetchStatus(),
    ]);

    const healthOk =
      Boolean(health) &&
      ["healthy", "ok", "operational"].includes(
        String(health.status || "").toLowerCase()
      );
    const statusOk =
      Boolean(systemStatus) &&
      typeof systemStatus.model_ready === "boolean";
    const modelReady = systemStatus?.model_ready ?? null;
    const activeAdapter = systemStatus?.active_adapter ?? null;
    const isMock = Boolean(
      USE_MOCK ||
        health?._isMock ||
        systemStatus?._isMock ||
        activeAdapter === "mock"
    );

    const analysisAvailable =
      activeAdapter === "mock"
        ? systemStatus?.mock_available === true
          && systemStatus?.analysis_available === true
        : modelReady === true
          && activeAdapter !== "none"
          && systemStatus?.analysis_available !== false
          && systemStatus?.real_inference_available !== false;

    return {
      ok: Boolean(healthOk && statusOk && analysisAvailable),
      analysisAvailable,
      isMock,
      healthOk,
      statusOk,
      modelReady,
      activeAdapter,
      executionDevice: systemStatus?.model_metadata?.device ?? null,
      modelMetadata: systemStatus?.model_metadata ?? null,
      checkedAt,
      error: null,
    };
  } catch (err) {
    return {
      ok: false,
      isMock: USE_MOCK,
      healthOk: false,
      statusOk: false,
      modelReady: null,
      analysisAvailable: false,
      activeAdapter: null,
      executionDevice: null,
      modelMetadata: null,
      checkedAt,
      error: {
        message: err?.message || "Backend smoke check failed.",
        errorCode: err?.errorCode || "SMOKE_CHECK_FAILED",
        status: err?.status ?? 0,
        requestId: err?.requestId ?? null,
      },
    };
  }
}

/**
 * Query asynchronous inference job status via GET /api/v1/jobs/{job_id}.
 *
 * @param {string} jobId
 * @returns {Promise<object>} JobStatusEnvelope
 */
export async function getJobStatus(jobId) {
  if (!jobId || typeof jobId !== "string") {
    throw new ApiError("Job ID is required to check job status.", 400, "INVALID_JOB_ID");
  }

  if (USE_MOCK) {
    const mockEnvelope = generateMockAnalysisResponse({ job_id: jobId });
    return {
      _isMock: true,
      _isSampleFixture: true,
      job_id: jobId,
      status: JOB_STATUS.COMPLETED,
      created_at: mockEnvelope.timestamp,
      updated_at: mockEnvelope.timestamp,
      progress: 1.0,
      result: mockEnvelope,
      error: null,
    };
  }

  return apiGet(`${ENDPOINTS.JOBS}/${encodeURIComponent(jobId)}`);
}

/**
 * Poll an asynchronous inference job until it completes, fails, or times out.
 *
 * @param {string} jobId
 * @param {object} [options]
 * @param {number} [options.intervalMs=1000]
 * @param {number} [options.maxAttempts=30]
 * @param {(envelope: object) => void} [options.onProgress]
 * @param {(jobId: string) => Promise<object>} [options.fetchStatus]
 * @param {AbortSignal} [options.signal]
 * @returns {Promise<object>} Terminal JobStatusEnvelope
 */
export async function pollJobUntilComplete(jobId, options = {}) {
  const {
    intervalMs = 1000,
    maxAttempts = 30,
    onProgress = null,
    fetchStatus = getJobStatus,
    signal = null,
  } = options;

  for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
    if (signal?.aborted) {
      throw new ApiError("Analysis polling was cancelled.", 499, "POLL_CANCELLED");
    }

    const jobEnvelope = await fetchStatus(jobId);
    if (!jobEnvelope || typeof jobEnvelope !== "object" || !jobEnvelope.status) {
      throw new ApiError(
        `Invalid job status envelope received for job ${jobId}.`,
        502,
        "INVALID_JOB_ENVELOPE",
        { jobId }
      );
    }

    const status = String(jobEnvelope.status).toLowerCase();

    if (typeof onProgress === "function") {
      onProgress(jobEnvelope);
    }

    if (
      status === JOB_STATUS.COMPLETED ||
      status === JOB_STATUS.FAILED ||
      status === "success" ||
      status === "error"
    ) {
      return jobEnvelope;
    }

    if (attempt + 1 < maxAttempts && intervalMs > 0) {
      await new Promise((resolve) => setTimeout(resolve, intervalMs));
    }
  }

  throw new ApiError(
    `Inference job ${jobId} did not finish within ${maxAttempts} polling attempts.`,
    408,
    "JOB_POLL_TIMEOUT",
    { jobId, maxAttempts }
  );
}

/**
 * Submit plant image(s) to the legacy leaf prediction endpoint.
 *
 * @param {File|File[]} files
 * @returns {Promise<object>}
 */
export async function predictDisease(files) {
  if (USE_MOCK) {
    await new Promise((resolve) => setTimeout(resolve, 400));
    return MOCK_PREDICTION_SCAN;
  }

  const fileArray = Array.isArray(files) ? files : Array.from(files);
  const formData = new FormData();
  fileArray.forEach((file) => formData.append("images", file));

  return apiPost(ENDPOINTS.PREDICT_SCAN, formData, /* isFormData */ true);
}

export default {
  ENDPOINTS,
  checkHealth,
  checkSystemStatus,
  runBackendSmokeCheck,
  submitAnalysis,
  getJobStatus,
  pollJobUntilComplete,
  predictDisease,
  generateMockAnalysisResponse,
  MOCK_HEALTH_RESPONSE,
  MOCK_SYSTEM_STATUS_RESPONSE,
  MOCK_PREDICTION_SCAN,
};

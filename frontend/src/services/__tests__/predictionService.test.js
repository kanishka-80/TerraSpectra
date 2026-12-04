/**
 * TerraSpectra — predictionService Unit Tests
 *
 * Verifies backend endpoint definitions, health and status checks,
 * mock envelope generation, and ML contract compliance.
 */

import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  checkHealth,
  checkSystemStatus,
  runBackendSmokeCheck,
  submitAnalysis,
  getJobStatus,
  pollJobUntilComplete,
  generateMockAnalysisResponse,
  ENDPOINTS,
} from "../predictionService.js";
import { ApiError } from "../apiClient.js";

describe("predictionService", () => {
  it("should have confirmed endpoint paths aligned with backend specification", () => {
    assert.equal(ENDPOINTS.HEALTH, "/health");
    assert.equal(ENDPOINTS.SYSTEM_STATUS, "/api/v1/system/status");
    assert.equal(ENDPOINTS.ANALYZE, "/api/v1/analyze");
    assert.equal(ENDPOINTS.JOBS, "/api/v1/jobs");
    assert.equal(ENDPOINTS.PREDICT_SCAN, "/predict");
  });

  it("should return a healthy response envelope when checking health in mock mode", async () => {
    const health = await checkHealth();

    assert.ok(health);
    assert.equal(health.status, "healthy");
    assert.equal(health._isMock, true);
    assert.ok(health.service.includes("TerraSpectra"));
  });

  it("should return an operational response envelope when checking system status in mock mode", async () => {
    const status = await checkSystemStatus();

    assert.ok(status);
    assert.equal(status.status, "operational");
    assert.equal(status._isMock, true);
    assert.equal(status.model_ready, true);
    assert.equal(status.active_adapter, "mock");
    assert.ok(status.model_metadata?.name);
    assert.ok(status.timestamp);
  });

  it("should generate contract-compliant mock analysis envelopes matching StandardResponseEnvelope", async () => {
    const requestPayload = {
      dataset_id: "AVIRIS_CHENNAI_RICE_01",
      sensor_name: "AVIRIS-NG",
      bounding_box: [80.200, 13.080, 80.215, 13.095],
      include_uncertainty: true,
    };

    const response = await submitAnalysis(requestPayload);

    assert.equal(response.status, "success");
    assert.equal(response._isMock, true);
    assert.ok(response.job_id.startsWith("job_mock_"));
    assert.ok(response.timestamp);
    assert.ok(response.mockNotice.includes("SIMULATED RESULT"));

    // Check payload data structure
    const data = response.data;
    assert.ok(data);
    assert.equal(data.metadata.sensor, "AVIRIS-NG");
    assert.equal(data.metadata.crs, "EPSG:4326");
    assert.equal(data.metadata.is_mock, true);
    assert.deepEqual(data.metadata.bounding_box, [80.200, 13.080, 80.215, 13.095]);

    // Check features and Week 3 metrics structure
    assert.ok(Array.isArray(data.features));
    assert.ok(data.features.length > 0);
    assert.ok(data.metrics);
    assert.ok(["healthy", "stressed"].includes(data.metrics.dominant_class));
    assert.equal(data.metrics.score_type, "softmax_score");
    assert.ok(typeof data.metrics.mean_score === "number");
    assert.ok(typeof data.metrics.mean_confidence === "number");
    assert.ok(typeof data.metrics.mean_uncertainty === "number");
    assert.ok(data.metrics.class_distribution.healthy >= 0);

    // Check artifacts
    assert.ok(data.artifacts.raster_download_url);
    assert.ok(data.artifacts.summary_url);
  });

  it("should generate default mock envelope when payload is omitted", () => {
    const envelope = generateMockAnalysisResponse();

    assert.equal(envelope.status, "success");
    assert.equal(envelope._isMock, true);
    assert.ok(envelope.data.metadata.scene_id);
    assert.equal(envelope.data.metadata.crs, "EPSG:4326");
    assert.ok(Array.isArray(envelope.data.features) && envelope.data.features.length > 0);
  });

  it("should return a completed job envelope from getJobStatus in mock mode", async () => {
    const job = await getJobStatus("job_mock_test_01");

    assert.equal(job.job_id, "job_mock_test_01");
    assert.equal(job.status, "completed");
    assert.equal(job.progress, 1.0);
    assert.equal(job.result?.status, "success");
    assert.equal(job._isMock, true);
  });

  it("should reject missing jobId in getJobStatus", async () => {
    await assert.rejects(() => getJobStatus(""), {
      errorCode: "INVALID_JOB_ID",
    });
  });

  it("should poll async jobs across queued -> running -> completed states", async () => {
    const states = [
      { job_id: "job_async_1", status: "queued", progress: 0 },
      { job_id: "job_async_1", status: "running", progress: 0.55 },
      {
        job_id: "job_async_1",
        status: "completed",
        progress: 1.0,
        result: { status: "success", data: { features: [] } },
      },
    ];
    let index = 0;
    const seenProgress = [];

    const finalEnvelope = await pollJobUntilComplete("job_async_1", {
      intervalMs: 0,
      maxAttempts: 5,
      fetchStatus: async () => states[index++],
      onProgress: (env) => seenProgress.push({ status: env.status, progress: env.progress }),
    });

    assert.equal(finalEnvelope.status, "completed");
    assert.deepEqual(seenProgress, [
      { status: "queued", progress: 0 },
      { status: "running", progress: 0.55 },
      { status: "completed", progress: 1.0 },
    ]);
  });

  it("should throw JOB_POLL_TIMEOUT when async job exceeds maxAttempts", async () => {
    await assert.rejects(
      () =>
        pollJobUntilComplete("job_stuck_1", {
          intervalMs: 0,
          maxAttempts: 2,
          fetchStatus: async () => ({ job_id: "job_stuck_1", status: "running", progress: 0.2 }),
        }),
      { errorCode: "JOB_POLL_TIMEOUT" }
    );
  });

  it("should reject non-positive max_tiles in submitAnalysis", async () => {
    await assert.rejects(() => submitAnalysis({ max_tiles: 0 }), {
      errorCode: "INVALID_MAX_TILES",
    });
  });

  it("should pass runBackendSmokeCheck in mock mode", async () => {
    const report = await runBackendSmokeCheck();

    assert.equal(report.ok, true);
    assert.equal(report.isMock, true);
    assert.equal(report.healthOk, true);
    assert.equal(report.statusOk, true);
    assert.equal(report.modelReady, true);
    assert.equal(report.activeAdapter, "mock");
    assert.equal(report.error, null);
  });

  it("should flag model_ready: false in runBackendSmokeCheck for live server", async () => {
    const report = await runBackendSmokeCheck({
      fetchHealth: async () => ({ status: "healthy" }),
      fetchStatus: async () => ({
        status: "degraded",
        model_ready: false,
        active_adapter: "none",
        model_metadata: { device: "cpu" },
      }),
    });

    assert.equal(report.ok, false);
    assert.equal(report.healthOk, true);
    assert.equal(report.statusOk, true);
    assert.equal(report.modelReady, false);
    assert.equal(report.activeAdapter, "none");
  });

  it("should return structured error details when backend is unreachable in runBackendSmokeCheck", async () => {
    const report = await runBackendSmokeCheck({
      fetchHealth: async () => {
        throw new ApiError("Connection refused", 0, "NETWORK_ERROR");
      },
      fetchStatus: async () => ({ status: "operational", model_ready: true }),
    });

    assert.equal(report.ok, false);
    assert.equal(report.healthOk, false);
    assert.equal(report.error?.errorCode, "NETWORK_ERROR");
    assert.equal(report.error?.message, "Connection refused");
  });
});

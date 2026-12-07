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
import { ApiError, USE_MOCK } from "../apiClient.js";

describe("predictionService", () => {
  it("should have confirmed endpoint paths aligned with backend specification", () => {
    assert.equal(ENDPOINTS.HEALTH, "/health");
    assert.equal(ENDPOINTS.SYSTEM_STATUS, "/api/v1/system/status");
    assert.equal(ENDPOINTS.ANALYZE, "/api/v1/analyze");
    assert.equal(ENDPOINTS.JOBS, "/api/v1/jobs");
    assert.equal(ENDPOINTS.PREDICT_SCAN, "/predict");
  });

  it("should verify health in the configured adapter mode", async () => {
    const health = await checkHealth();

    assert.ok(health);
    assert.equal(health.status, "healthy");
    assert.ok(health.service.includes("TerraSpectra"));

    if (USE_MOCK) {
      assert.equal(health._isMock, true);
    } else {
      assert.notEqual(health._isMock, true);
    }
  });

  it("should identify mock availability without claiming real model readiness", async () => {
    const status = await checkSystemStatus();

    assert.equal(status.status, "operational");
    assert.equal(status._isMock, true);
    assert.equal(status.model_ready, false);
    assert.equal(status.active_adapter, "mock");
    assert.equal(status.mock_available, true);
    assert.equal(status.real_inference_available, false);
    assert.equal(status.analysis_available, true);
    assert.equal(status.model_metadata, null);
    assert.ok(status.timestamp);
  });

  it("should preserve the configured adapter prediction provenance", async () => {
    const requestPayload = {
      dataset_id: "AVIRIS_CHENNAI_RICE_01",
      sensor_name: "AVIRIS-NG",
      bounding_box: [80.200, 13.080, 80.215, 13.095],
      include_uncertainty: true,
    };

    const response = await submitAnalysis(requestPayload);

    assert.equal(response.status, "success");
    assert.equal(response._isMock, true);
    assert.ok(response.timestamp);
    assert.ok(response.job_id);

    const data = response.data;

    assert.ok(data);
    assert.equal(data.metadata.sensor, "AVIRIS-NG");
    assert.equal(data.metadata.crs, "EPSG:4326");
    assert.equal(data.metadata.is_mock, true);
    assert.deepEqual(data.metadata.bounding_box, requestPayload.bounding_box);
    assert.equal(data.job_id, response.job_id);
    assert.ok(Array.isArray(data.features));
    assert.deepEqual(data.artifacts, {});

    if (USE_MOCK) {
      assert.equal(response._isSampleFixture, true);
      assert.ok(response.job_id.startsWith("job_mock_"));
      assert.ok(response.mockNotice.includes("SIMULATED RESULT"));
      assert.ok(data.features.length > 0);
      assert.ok(data.features.every(
        (feature) => feature.properties._isSampleFixture === true
      ));
      assert.ok(data.metrics);
      assert.ok(["healthy", "stressed"].includes(data.metrics.dominant_class));
      assert.equal(data.metrics.score_type, "softmax_score");
      assert.equal(typeof data.metrics.mean_score, "number");
      assert.equal(typeof data.metrics.mean_confidence, "number");
      assert.equal(typeof data.metrics.mean_uncertainty, "number");
      assert.ok(data.metrics.class_distribution.healthy >= 0);
    } else {
      assert.equal(response._isSampleFixture, false);
      assert.equal(data.prediction_type, "MOCK_ONLY");
      assert.equal(data.inference_status, "simulated");
      assert.deepEqual(data.features, []);
      assert.equal(data.metrics, null);
      assert.equal(data.metadata.model_name, null);
      assert.equal(data.metadata.labels_confirmed, false);
      assert.equal(data.metadata.patch_count, 0);
      assert.deepEqual(
        data.request_context.bounding_box,
        requestPayload.bounding_box
      );
    }
  });

  it("should generate default mock envelope when payload is omitted", () => {
    const envelope = generateMockAnalysisResponse();

    assert.equal(envelope.status, "success");
    assert.equal(envelope._isMock, true);
    assert.ok(envelope.data.metadata.scene_id);
    assert.equal(envelope.data.metadata.crs, "EPSG:4326");
    assert.ok(Array.isArray(envelope.data.features) && envelope.data.features.length > 0);
  });

  it("should retrieve a completed job using the correct adapter identifier", async () => {
    let job;

    if (USE_MOCK) {
      const jobId = "job_mock_test_01";

      job = await getJobStatus(jobId);

      assert.equal(job.job_id, jobId);
      assert.equal(job.result.job_id, jobId);
      assert.equal(job._isMock, true);
      assert.equal(job._isSampleFixture, true);
    } else {
      const original = await submitAnalysis({
        dataset_id: "frontend-connected-job-contract",
        sensor_name: "AVIRIS-NG",
        bounding_box: [80.200, 13.080, 80.215, 13.095],
        max_tiles: 3,
      });

      job = await getJobStatus(original.job_id);

      assert.equal(job.job_id, original.job_id);
      assert.deepEqual(job.result, original);
      assert.equal(job.result._isMock, true);
      assert.equal(job.result._isSampleFixture, false);
    }

    assert.equal(job.status, "completed");
    assert.equal(job.progress, 1.0);
    assert.equal(job.result.status, "success");
    assert.equal(job.error, null);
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

  it("should report operational mock analysis without real model readiness", async () => {
    const report = await runBackendSmokeCheck();

    assert.equal(report.ok, true);
    assert.equal(report.isMock, true);
    assert.equal(report.healthOk, true);
    assert.equal(report.statusOk, true);
    assert.equal(report.modelReady, false);
    assert.equal(report.analysisAvailable, true);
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

  it("should not approve unavailable mock analysis", async () => {
    const report = await runBackendSmokeCheck({
      fetchHealth: async () => ({ status: "healthy" }),
      fetchStatus: async () => ({
        status: "operational",
        active_adapter: "mock",
        model_ready: false,
        mock_available: true,
        analysis_available: false,
      }),
    });

    assert.equal(report.ok, false);
    assert.equal(report.modelReady, false);
    assert.equal(report.analysisAvailable, false);
  });

  it("should distinguish verified real-model readiness from mock availability", async () => {
    const report = await runBackendSmokeCheck({
      fetchHealth: async () => ({ status: "healthy" }),
      fetchStatus: async () => ({
        status: "operational",
        active_adapter: "real",
        model_ready: true,
        real_inference_available: true,
        analysis_available: true,
      }),
    });

    assert.equal(report.ok, true);
    assert.equal(report.modelReady, true);
    assert.equal(report.analysisAvailable, true);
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

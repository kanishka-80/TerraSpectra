/**
 * TerraSpectra — Week 3 Integration & Edge-Case Hardening Tests
 *
 * Week 3 Day 6 Deliverable
 *
 * Verifies end-to-end integration across:
 *   • Asynchronous job polling -> predictionAdapter -> predictionFilters -> spatial layers
 *   • Failed job, empty feature set, and non-spatial record resilience
 *   • Strict score semantics, missing metadata fallbacks, and provenance tagging
 *   • EPSG:4326 bounding box and coordinate validation invariants
 */

import { describe, it } from "node:test";
import assert from "node:assert/strict";

import {
  generateMockAnalysisResponse,
  pollJobUntilComplete,
} from "../../services/predictionService.js";
import { adaptPredictionResponse } from "../../adapters/predictionAdapter.js";
import { applyPredictionFilters } from "../../hooks/usePredictionFilters.js";
import {
  calculateFeatureBounds,
  filterSpatialFeatures,
  isValidCoordinate,
} from "../../map/layers/layerFactory.js";
import {
  formatModelScore,
  formatUncertainty,
  getProvenanceInfo,
} from "../../utils/formatPrediction.js";
import { isValidBoundingBox, SCORE_TYPES } from "../../types/prediction.js";

describe("Week 3 End-to-End Integration Hardening (Day 6)", () => {
  it("should transition an async job from queued/running to adapted spatial map features", async () => {
    const completedPayload = generateMockAnalysisResponse({
      dataset_id: "AVIRIS_CHENNAI_RICE_01",
      sensor_name: "AVIRIS-NG",
    });

    const jobStates = [
      { job_id: "job_w3_int_01", status: "queued", progress: 0.0 },
      { job_id: "job_w3_int_01", status: "running", progress: 0.65 },
      {
        job_id: "job_w3_int_01",
        status: "completed",
        progress: 1.0,
        result: completedPayload,
      },
    ];
    let step = 0;

    const terminalJob = await pollJobUntilComplete("job_w3_int_01", {
      intervalMs: 0,
      maxAttempts: 5,
      fetchStatus: async () => jobStates[step++],
    });

    const vm = adaptPredictionResponse(terminalJob);
    assert.equal(vm.status, "success");
    assert.equal(vm.isMock, true);
    assert.ok(vm.features.length > 0);
    assert.equal(vm.metrics.scoreType, SCORE_TYPES.SOFTMAX_SCORE);

    const stressedOnly = applyPredictionFilters(vm.features, {
      alertsOnly: true,
    });
    assert.ok(stressedOnly.length >= 1);
    assert.ok(stressedOnly.every((f) => f.isAlert === true));

    const bounds = calculateFeatureBounds(stressedOnly);
    assert.ok(isValidBoundingBox(bounds));
  });

  it("should adapt failed async jobs into structured error view models without throwing", async () => {
    const failedJob = await pollJobUntilComplete("job_w3_fail_01", {
      intervalMs: 0,
      maxAttempts: 3,
      fetchStatus: async () => ({
        job_id: "job_w3_fail_01",
        status: "failed",
        progress: 0.4,
        result: null,
        error: {
          code: "MODEL_NOT_READY",
          message: "Checkpoint checkpoints/3dcnn_aviris_w3.pt could not be loaded.",
        },
      }),
    });

    const vm = adaptPredictionResponse(failedJob);
    assert.equal(vm.status, "error");
    assert.equal(vm.errorCode, "MODEL_NOT_READY");
    assert.ok(vm.message.includes("Checkpoint"));
    assert.deepEqual(vm.features, []);
  });

  it("should isolate non-spatial features from Deck.gl while keeping them inspectable and filterable", () => {
    const mixedResponse = {
      status: "success",
      timestamp: "2026-11-30T10:00:00Z",
      data: {
        metadata: {
          scene_id: "AVIRIS_CHENNAI_RICE_02",
          sensor: "AVIRIS-NG",
          model_name: "ViT Hybrid Experimental",
          model_version: "v0.4.0-exp",
          is_mock: false,
          execution_device: "cuda",
        },
        metrics: {
          mean_score: 0.782,
          score_type: SCORE_TYPES.RAW_LOGIT,
          mean_uncertainty: null,
        },
        features: [
          {
            type: "Feature",
            id: "tabular_patch_01",
            properties: {
              tile_id: "tabular_patch_01",
              class: "experimental_blight_signal",
              score: 1.425,
              score_type: SCORE_TYPES.RAW_LOGIT,
              uncertainty: null,
              metadata: { scene_id: "AVIRIS_CHENNAI_RICE_02" },
            },
            geometry: null,
          },
          {
            type: "Feature",
            id: "spatial_patch_02",
            properties: {
              tile_id: "spatial_patch_02",
              class: "healthy",
              score: 0.91,
              score_type: SCORE_TYPES.CALIBRATED_CONFIDENCE,
              metadata: { scene_id: "AVIRIS_CHENNAI_RICE_02" },
            },
            geometry: {
              type: "Point",
              coordinates: [80.211, 13.088],
            },
          },
        ],
      },
    };

    const vm = adaptPredictionResponse(mixedResponse);
    assert.equal(vm.status, "success");
    assert.equal(vm.isMock, false);
    assert.equal(vm.features.length, 2);

    const spatialOnly = filterSpatialFeatures(vm.features);
    assert.equal(spatialOnly.length, 1);
    assert.equal(spatialOnly[0].id, "spatial_patch_02");
    assert.equal(isValidCoordinate(spatialOnly[0].geometry.coordinates), true);

    const unknownFeature = vm.features.find((f) => f.id === "tabular_patch_01");
    assert.equal(unknownFeature.hasGeometry, false);
    assert.equal(unknownFeature.isUnknown, true);

    const rawFormatted = formatModelScore(
      unknownFeature.score,
      unknownFeature.scoreType
    );
    assert.equal(rawFormatted.formatted, "1.425");
    assert.equal(rawFormatted.label, "Raw Model Score");
    assert.equal(formatUncertainty(unknownFeature.uncertainty), "Not estimated");

    const provenance = getProvenanceInfo(vm.metadata, vm.isMock);
    assert.equal(provenance.type, "real");
    assert.equal(provenance.label, "Live Model Output");
  });

  it("should enforce EPSG:4326 [longitude, latitude] ordering across adapted mock features", () => {
    const response = generateMockAnalysisResponse({
      dataset_id: "AVIRIS_CHENNAI_RICE_01",
    });
    const vm = adaptPredictionResponse(response);
    const spatialFeatures = filterSpatialFeatures(vm.features);

    assert.ok(spatialFeatures.length > 0);
    const bounds = calculateFeatureBounds(spatialFeatures);
    assert.ok(isValidBoundingBox(bounds));
    assert.ok(bounds[0] >= 80.0 && bounds[2] <= 81.0);
    assert.ok(bounds[1] >= 12.5 && bounds[3] <= 13.5);
  });
});

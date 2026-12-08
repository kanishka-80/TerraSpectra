/**
 * TerraSpectra — Week 4 Final End-to-End Integration Suite
 *
 * Week 4 Day 6 Deliverable
 *
 * Verifies full Week 4 capabilities working together:
 *   • Day 2: Backend smoke-check diagnostics
 *   • Day 3: Raster artifact URL resolution & BitmapLayer bounds validation
 *   • Day 4: Multi-temporal timeline aggregation, stepping & date filtering
 *   • Day 5: ViT spatial attention artifact & per-patch GeoJsonLayer rendering
 */

import { describe, it } from "node:test";
import assert from "node:assert/strict";

import { runBackendSmokeCheck } from "../../services/predictionService.js";
import { USE_MOCK } from "../../services/apiClient.js";
import { adaptPredictionResponse } from "../../adapters/predictionAdapter.js";
import {
  resolveRasterUrl,
  buildRasterArtifactLayer,
  buildVitAttentionLayer,
  calculateFeatureBounds,
} from "../../map/layers/layerFactory.js";
import {
  summarizeTimelineDates,
  stepTimelineDate,
  applyPredictionFilters,
} from "../../hooks/usePredictionFilters.js";
import {
  formatModelScore,
  getProvenanceInfo,
} from "../../utils/formatPrediction.js";

describe("Week 4 End-to-End Integration Suite (Day 6)", () => {
  it("should pass smoke check and orchestrate raster, timeline, and ViT attention layers for a live multi-pass scene", async () => {
    const smoke = await runBackendSmokeCheck({
      fetchHealth: async () => ({ status: "healthy" }),
      fetchStatus: async () => ({
        status: "operational",
        model_ready: true,
        active_adapter: "real",
        model_metadata: {
          name: "ViT Spatial-Spectral Hybrid",
          version: "v0.4.0",
          device: "cuda",
        },
      }),
    });

    assert.equal(smoke.ok, true);
    assert.equal(smoke.isMock, USE_MOCK);
    assert.equal(smoke.activeAdapter, "real");
    assert.equal(smoke.executionDevice, "cuda");

    const liveApiResponse = {
      status: "success",
      job_id: "job_w4_e2e_01",
      timestamp: "2026-12-08T09:00:00Z",
      data: {
        metadata: {
          scene_id: "AVIRIS_CHENNAI_RICE_01",
          sensor: "AVIRIS-NG",
          crs: "EPSG:4326",
          bounding_box: [80.2, 13.08, 80.22, 13.095],
          model_name: "ViT Spatial-Spectral Hybrid",
          model_version: "v0.4.0",
          checkpoint: "checkpoints/vit_aviris_w4.pt",
          is_mock: false,
          execution_device: "cuda",
        },
        metrics: {
          dominant_class: "stressed",
          mean_score: 0.875,
          score_type: "calibrated_confidence",
          mean_uncertainty: 0.042,
        },
        features: [
          {
            type: "Feature",
            id: "patch_t1",
            properties: {
              tile_id: "patch_t1",
              class: "healthy",
              score: 0.91,
              score_type: "calibrated_confidence",
              attention_score: 0.25,
              metadata: {
                scene_id: "AVIRIS_CHENNAI_RICE_01",
                acquisition_date: "2026-10-15T09:30:00Z",
              },
            },
            geometry: {
              type: "Polygon",
              coordinates: [
                [
                  [80.2, 13.08],
                  [80.205, 13.08],
                  [80.205, 13.085],
                  [80.2, 13.085],
                  [80.2, 13.08],
                ],
              ],
            },
          },
          {
            type: "Feature",
            id: "patch_t2",
            properties: {
              tile_id: "patch_t2",
              class: "stressed",
              score: 0.84,
              score_type: "calibrated_confidence",
              attention_score: 0.92,
              metadata: {
                scene_id: "AVIRIS_CHENNAI_RICE_01",
                acquisition_date: "2026-10-22T09:30:00Z",
              },
            },
            geometry: {
              type: "Polygon",
              coordinates: [
                [
                  [80.21, 13.085],
                  [80.215, 13.085],
                  [80.215, 13.09],
                  [80.21, 13.09],
                  [80.21, 13.085],
                ],
              ],
            },
          },
        ],
        artifacts: {
          raster_download_url: "/api/v1/results/job_w4_e2e_01/raster",
          attention_map_url: "/api/v1/results/job_w4_e2e_01/attention",
        },
      },
    };

    const vm = adaptPredictionResponse(liveApiResponse);
    assert.equal(vm.status, "success");
    assert.equal(vm.isMock, false);
    assert.deepEqual(vm.metadata.bounds, [80.2, 13.08, 80.22, 13.095]);

    const provenance = getProvenanceInfo(vm.metadata, vm.isMock);
    assert.equal(provenance.type, "real");
    assert.equal(provenance.label, "Live Model Output");

    const scoreInfo = formatModelScore(vm.metrics.meanScore, vm.metrics.scoreType);
    assert.equal(scoreInfo.formatted, "87.5%");
    assert.equal(scoreInfo.label, "Calibrated Confidence");

    // Day 3: Raster BitmapLayer
    const rasterUrl = resolveRasterUrl(
      vm.artifacts.rasterDownloadUrl,
      "http://localhost:8000"
    );
    const rasterLayer = buildRasterArtifactLayer(
      "e2e-raster",
      rasterUrl,
      vm.metadata.bounds || calculateFeatureBounds(vm.features)
    );
    assert.ok(rasterLayer);
    assert.equal(rasterLayer.constructor.layerName, "BitmapLayer");

    // Day 4: Multi-temporal timeline scrubbing
    const timeline = summarizeTimelineDates(vm.features);
    assert.equal(timeline.length, 2);
    assert.equal(timeline[0].date, "2026-10-15");
    assert.equal(timeline[1].date, "2026-10-22");
    assert.equal(timeline[1].stressed, 1);

    const secondPassDate = stepTimelineDate(timeline, "2026-10-15", 1);
    assert.equal(secondPassDate, "2026-10-22");

    const pass2Features = applyPredictionFilters(vm.features, {
      dateFilter: secondPassDate,
    });
    assert.equal(pass2Features.length, 1);
    assert.equal(pass2Features[0].id, "patch_t2");

    // Day 5: ViT attention overlay (both bitmap URL & per-patch GeoJsonLayer)
    const attentionUrl = resolveRasterUrl(
      vm.artifacts.attentionMapUrl,
      "http://localhost:8000"
    );
    const attentionBitmap = buildRasterArtifactLayer(
      "e2e-vit-bitmap",
      attentionUrl,
      vm.metadata.bounds
    );
    assert.ok(attentionBitmap);

    const attentionVector = buildVitAttentionLayer("e2e-vit-vector", pass2Features);
    assert.ok(attentionVector);
    assert.equal(attentionVector.props.data.features.length, 1);
    assert.equal(attentionVector.props.data.features[0].attentionScore, 0.92);
  });
});

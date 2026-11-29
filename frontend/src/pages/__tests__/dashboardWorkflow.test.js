/**
 * TerraSpectra — Dashboard Workflow Integration Tests
 *
 * Week 3 Day 5 Deliverable
 */

import { describe, it } from "node:test";
import assert from "node:assert/strict";

import { SAMPLE_FEATURES } from "../../map/layers/predictionLayer.js";
import {
  extractFilterOptions,
  applyPredictionFilters,
} from "../../hooks/usePredictionFilters.js";
import { adaptPredictionResponse } from "../../adapters/predictionAdapter.js";
import { formatModelScore } from "../../utils/formatPrediction.js";

describe("Dashboard Prediction Exploration Workflow (Day 5)", () => {
  describe("Filter and Selection Synchronization", () => {
    it("should correctly detect when a selected feature is hidden by active filters", () => {
      // User has selected tile_sec_001 (healthy)
      const selectedFeatureId = "tile_sec_001";

      // Filter is set to only stressed features
      const filtered = applyPredictionFilters(SAMPLE_FEATURES, {
        classFilter: "stressed",
      });

      // Check if selected feature is hidden in filtered view
      const isHidden = !filtered.some((f) => f.id === selectedFeatureId);
      assert.equal(isHidden, true);

      // Now reset filters
      const resetFiltered = applyPredictionFilters(SAMPLE_FEATURES, {
        classFilter: "all",
      });
      const isHiddenAfterReset = !resetFiltered.some((f) => f.id === selectedFeatureId);
      assert.equal(isHiddenAfterReset, false);
    });

    it("should retain selected feature when it matches active filter", () => {
      // User has selected tile_sec_002 (stressed alert)
      const selectedFeatureId = "tile_sec_002";

      const filtered = applyPredictionFilters(SAMPLE_FEATURES, {
        alertsOnly: true,
      });

      const isHidden = !filtered.some((f) => f.id === selectedFeatureId);
      assert.equal(isHidden, false);
    });
  });

  describe("Dynamic Category Alignment", () => {
    it("should extract category counts matching active filtered features", () => {
      const filtered = applyPredictionFilters(SAMPLE_FEATURES, {
        sceneFilter: "AVIRIS_CHENNAI_RICE_01",
      });

      const categoryCounts = {};
      for (const f of filtered) {
        const cls = (f.className || f.properties?.class || "").toLowerCase();
        categoryCounts[cls] = (categoryCounts[cls] || 0) + 1;
      }

      assert.ok(categoryCounts.healthy >= 1);
      assert.ok(categoryCounts.stressed >= 1);
      assert.ok(categoryCounts.unclassified_nodata >= 1);
    });

    it("should handle unknown model categories in filter options seamlessly", () => {
      const customFeatures = [
        ...SAMPLE_FEATURES,
        {
          id: "custom_unk_1",
          properties: {
            tile_id: "custom_unk_1",
            class: "bacterial_leaf_streak_provisional",
            metadata: { scene_id: "AVIRIS_CHENNAI_RICE_03" },
          },
        },
      ];

      const options = extractFilterOptions(customFeatures);
      assert.ok(options.classes.includes("bacterial_leaf_streak_provisional"));
      assert.ok(options.scenes.includes("AVIRIS_CHENNAI_RICE_03"));
    });
  });

  describe("End-to-End Prediction Adapter to Dashboard Metrics", () => {
    it("should adapt backend response and compute metrics for Dashboard stats strip", () => {
      const mockBackendResponse = {
        status: "success",
        timestamp: "2026-11-29T10:00:00Z",
        data: {
          metadata: {
            scene_id: "AVIRIS_CHENNAI_RICE_01",
            sensor: "AVIRIS-NG",
            model_name: "3D-CNN Spatial-Spectral Baseline",
            model_version: "v0.3.0",
          },
          metrics: {
            dominant_class: "healthy",
            mean_score: 0.914,
            score_type: "softmax_score",
            mean_uncertainty: 0.038,
          },
          features: SAMPLE_FEATURES,
        },
      };

      const viewModel = adaptPredictionResponse(mockBackendResponse);

      assert.equal(viewModel.status, "success");
      assert.equal(viewModel.metrics.totalFeatures, SAMPLE_FEATURES.length);
      assert.equal(viewModel.metrics.meanScore, 0.914);

      const formattedScore = formatModelScore(
        viewModel.metrics.meanScore,
        viewModel.metrics.scoreType
      );

      assert.equal(formattedScore.formatted, "91.4%");
      assert.equal(formattedScore.label, "Softmax Score");
      assert.equal(formattedScore.isAvailable, true);
    });
  });
});

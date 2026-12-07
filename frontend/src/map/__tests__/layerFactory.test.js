/**
 * TerraSpectra — layerFactory Unit Tests
 *
 * Verifies class color resolution, EPSG:4326 coordinate validation,
 * bounding box calculations, and Deck.gl layer constructors.
 */

import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  colorForClass,
  colorForAttention,
  isValidCoordinate,
  calculateFeatureBounds,
  resolveRasterUrl,
  buildRasterArtifactLayer,
  buildVitAttentionLayer,
  getFeatureAttention,
  buildPredictionLayer,
  buildStressAlertLayer,
  buildTileBoundaryLayer,
  CLASS_COLORS,
} from "../layers/layerFactory.js";
import { CONFIRMED_CLASSES } from "../../types/prediction.js";

describe("layerFactory", () => {
  describe("colorForClass", () => {
    it("should resolve emerald green for healthy vegetation", () => {
      const color = colorForClass(CONFIRMED_CLASSES.HEALTHY);
      assert.deepEqual(color, CLASS_COLORS.healthy);
    });

    it("should resolve red alert color for stressed vegetation", () => {
      const color = colorForClass(CONFIRMED_CLASSES.STRESSED);
      assert.deepEqual(color, CLASS_COLORS.stressed);
    });

    it("should resolve slate color for unclassified nodata", () => {
      const color = colorForClass(CONFIRMED_CLASSES.NODATA);
      assert.deepEqual(color, CLASS_COLORS.unclassified_nodata);
    });

    it("should fallback to demo color for unknown or unspecified classes", () => {
      const fallbackColor = colorForClass("unknown_crop_disease");
      assert.deepEqual(fallbackColor, CLASS_COLORS.demo);
    });

    it("should respect custom opacity override when supplied", () => {
      const color = colorForClass(CONFIRMED_CLASSES.HEALTHY, 255);
      assert.equal(color[3], 255);
    });
  });

  describe("isValidCoordinate", () => {
    it("should accept valid [lon, lat] coordinates within WGS-84 limits", () => {
      assert.equal(isValidCoordinate([80.205, 13.085]), true);
      assert.equal(isValidCoordinate([-122.4, 37.7]), true);
      assert.equal(isValidCoordinate([0, 0]), true);
      assert.equal(isValidCoordinate([180, 90]), true);
      assert.equal(isValidCoordinate([-180, -90]), true);
    });

    it("should reject out-of-range latitude (> 90 or < -90)", () => {
      assert.equal(isValidCoordinate([80.205, 95.0]), false);
      assert.equal(isValidCoordinate([80.205, -95.0]), false);
    });

    it("should reject out-of-range longitude (> 180 or < -180)", () => {
      assert.equal(isValidCoordinate([185.0, 13.085]), false);
      assert.equal(isValidCoordinate([-185.0, 13.085]), false);
    });

    it("should reject malformed non-numeric or short coordinates", () => {
      assert.equal(isValidCoordinate([]), false);
      assert.equal(isValidCoordinate([80.205]), false);
      assert.equal(isValidCoordinate(["80.205", "13.085"]), false);
      assert.equal(isValidCoordinate([NaN, 13.085]), false);
      assert.equal(isValidCoordinate(null), false);
    });
  });

  describe("calculateFeatureBounds", () => {
    it("should calculate correct bounding box [minLon, minLat, maxLon, maxLat] from polygon features", () => {
      const testFeatures = [
        {
          type: "Feature",
          geometry: {
            type: "Polygon",
            coordinates: [
              [
                [80.200, 13.080],
                [80.210, 13.080],
                [80.210, 13.090],
                [80.200, 13.090],
                [80.200, 13.080],
              ],
            ],
          },
        },
      ];

      const bounds = calculateFeatureBounds(testFeatures);
      assert.deepEqual(bounds, [80.200, 13.080, 80.210, 13.090]);
    });

    it("should return null for empty or invalid feature lists", () => {
      assert.equal(calculateFeatureBounds([]), null);
      assert.equal(calculateFeatureBounds(null), null);
      assert.equal(calculateFeatureBounds([{ type: "Feature", geometry: null }]), null);
    });
  });

  describe("Deck.gl layer builders", () => {
    const mockFeatures = [
      {
        type: "Feature",
        id: "test_f1",
        properties: { class: "healthy", tile_id: "tile_1" },
        geometry: { type: "Point", coordinates: [80.205, 13.085] },
      },
      {
        type: "Feature",
        id: "test_f2",
        properties: { class: "stressed", tile_id: "tile_2" },
        geometry: { type: "Point", coordinates: [80.208, 13.088] },
      },
    ];

    it("should return null when building layer with empty features", () => {
      assert.equal(buildPredictionLayer("test", []), null);
      assert.equal(buildTileBoundaryLayer("test", []), null);
    });

    it("should construct a valid GeoJsonLayer for prediction features", () => {
      const layer = buildPredictionLayer("pred-test", mockFeatures);
      assert.ok(layer);
      assert.equal(layer.id, "pred-test");
      assert.ok(layer.props.data.features.length === 2);
    });

    it("should filter only stressed features in buildStressAlertLayer", () => {
      const alertLayer = buildStressAlertLayer("alert-test", mockFeatures);
      assert.ok(alertLayer);
      assert.equal(alertLayer.props.data.features.length, 1);
      assert.equal(alertLayer.props.data.features[0].id, "test_f2");
    });
  });

  describe("Raster Artifact Layer (BitmapLayer)", () => {
    it("should resolve relative artifact URLs against baseUrl and guard mock mode", () => {
      assert.equal(
        resolveRasterUrl("/api/v1/results/job_1/raster", "http://localhost:8000/"),
        "http://localhost:8000/api/v1/results/job_1/raster"
      );
      assert.equal(
        resolveRasterUrl("https://cdn.example.com/raster.png", null),
        "https://cdn.example.com/raster.png"
      );
      assert.equal(resolveRasterUrl("/api/v1/results/job_1/raster", null), null);
      assert.equal(resolveRasterUrl("", "http://localhost:8000"), null);
    });

    it("should return null when rasterUrl or bounds are missing or invalid", () => {
      assert.equal(
        buildRasterArtifactLayer("r1", null, [80.2, 13.08, 80.21, 13.09]),
        null
      );
      assert.equal(
        buildRasterArtifactLayer("r2", "http://localhost:8000/raster.png", [80.2, 13.08]),
        null
      );
      assert.equal(
        buildRasterArtifactLayer("r3", "http://localhost:8000/raster.png", [80.22, 13.08, 80.20, 13.09]),
        null
      );
    });

    it("should construct a valid BitmapLayer with EPSG:4326 bounds", () => {
      const bounds = [80.2, 13.08, 80.215, 13.095];
      const layer = buildRasterArtifactLayer(
        "raster-test",
        "http://localhost:8000/api/v1/results/job_1/raster",
        bounds,
        { opacity: 0.6 }
      );

      assert.ok(layer);
      assert.equal(layer.id, "raster-test");
      assert.equal(layer.constructor.layerName, "BitmapLayer");
      assert.deepEqual(layer.props.bounds, bounds);
      assert.equal(layer.props.opacity, 0.6);
    });
  });

  describe("ViT Spatial Attention Overlay", () => {
    it("should extract valid attention weights in [0, 1] and ignore invalid values", () => {
      assert.equal(getFeatureAttention({ attentionScore: 0.72 }), 0.72);
      assert.equal(
        getFeatureAttention({ properties: { attention_score: 0.4 } }),
        0.4
      );
      assert.equal(
        getFeatureAttention({ properties: { vit_attention: 1.0 } }),
        1.0
      );
      assert.equal(getFeatureAttention({ properties: { attention: -0.1 } }), null);
      assert.equal(getFeatureAttention({ properties: { attention: 1.5 } }), null);
      assert.equal(getFeatureAttention({ properties: {} }), null);
    });

    it("should map attention weights to warm-to-violet RGBA colors", () => {
      const low = colorForAttention(0);
      const high = colorForAttention(1);
      assert.equal(low.length, 4);
      assert.equal(high.length, 4);
      assert.ok(high[3] > low[3]);
    });

    it("should return null when no spatial features include attention scores", () => {
      const noAttention = [
        {
          type: "Feature",
          id: "f1",
          properties: { class: "healthy" },
          geometry: { type: "Point", coordinates: [80.2, 13.08] },
        },
      ];
      assert.equal(buildVitAttentionLayer("vit-empty", noAttention), null);
    });

    it("should construct a GeoJsonLayer containing only features with attention weights", () => {
      const mixed = [
        {
          type: "Feature",
          id: "att_1",
          properties: { class: "stressed", attention_score: 0.88 },
          geometry: { type: "Point", coordinates: [80.205, 13.085] },
        },
        {
          type: "Feature",
          id: "no_att_2",
          properties: { class: "healthy" },
          geometry: { type: "Point", coordinates: [80.208, 13.088] },
        },
      ];

      const layer = buildVitAttentionLayer("vit-test", mixed);
      assert.ok(layer);
      assert.equal(layer.id, "vit-test");
      assert.equal(layer.props.data.features.length, 1);
      assert.equal(layer.props.data.features[0].id, "att_1");
    });
  });
});

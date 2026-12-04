/**
 * TerraSpectra — apiClient Unit Tests
 *
 * Verifies base URL resolution, mock mode detection, error envelope parsing,
 * and ApiError structured error propagation.
 */

import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  USE_MOCK,
  BASE_URL,
  ApiError,
  DEFAULT_TIMEOUT_MS,
  handleResponse,
} from "../apiClient.js";

describe("apiClient", () => {
  it("should default to Mock Mode when VITE_API_BASE_URL is not set", () => {
    // In local development or test without backend URL, USE_MOCK must be true
    assert.equal(typeof USE_MOCK, "boolean");
    if (!process.env.VITE_API_BASE_URL) {
      assert.equal(USE_MOCK, true);
      assert.equal(BASE_URL, null);
    }
  });

  it("should specify a reasonable default request timeout", () => {
    assert.equal(typeof DEFAULT_TIMEOUT_MS, "number");
    assert.ok(DEFAULT_TIMEOUT_MS >= 5000 && DEFAULT_TIMEOUT_MS <= 30000);
  });

  it("should construct structured ApiError instances with status and error codes", () => {
    const error = new ApiError("Failed to fetch raster", 404, "NOT_FOUND", { sceneId: "test_01" });

    assert.equal(error.name, "ApiError");
    assert.equal(error.message, "Failed to fetch raster");
    assert.equal(error.status, 404);
    assert.equal(error.errorCode, "NOT_FOUND");
    assert.deepEqual(error.details, { sceneId: "test_01" });
    assert.ok(error instanceof Error);
  });

  it("should provide default status and code when not specified in ApiError", () => {
    const error = new ApiError("General internal error");

    assert.equal(error.status, 500);
    assert.equal(error.errorCode, "API_ERROR");
    assert.equal(error.details, null);
  });

  it("should parse structured ErrorResponse and X-Request-ID header in handleResponse", async () => {
    const mockResponse = new Response(
      JSON.stringify({
        status: "error",
        error_code: "MODEL_NOT_READY",
        message: "Real ML model checkpoint is not loaded.",
      }),
      {
        status: 503,
        statusText: "Service Unavailable",
        headers: {
          "content-type": "application/json",
          "x-request-id": "req-w4-day2-001",
        },
      }
    );

    await assert.rejects(() => handleResponse(mockResponse), (err) => {
      assert.equal(err.name, "ApiError");
      assert.equal(err.status, 503);
      assert.equal(err.errorCode, "MODEL_NOT_READY");
      assert.equal(err.requestId, "req-w4-day2-001");
      assert.ok(err.message.includes("checkpoint"));
      return true;
    });
  });

  it("should parse FastAPI 422 validation error arrays in handleResponse", async () => {
    const mockResponse = new Response(
      JSON.stringify({
        detail: [
          {
            loc: ["body", "bounding_box"],
            msg: "min_lon must be less than max_lon",
          },
        ],
      }),
      {
        status: 422,
        statusText: "Unprocessable Entity",
        headers: { "content-type": "application/json" },
      }
    );

    await assert.rejects(() => handleResponse(mockResponse), (err) => {
      assert.equal(err.status, 422);
      assert.equal(err.errorCode, "VALIDATION_ERROR");
      assert.ok(err.message.includes("body.bounding_box"));
      return true;
    });
  });
});

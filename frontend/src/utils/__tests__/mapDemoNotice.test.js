import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { getMapDemoNotice } from "../mapDemoNotice.js";

describe("Map demonstration provenance", () => {
  it("does not advertise sample geometry for empty backend mock results", () => {
    const result = getMapDemoNotice({
      isDemo: true,
      isSampleFixture: false,
      features: [],
    });

    assert.equal(result.title, "SIMULATED RESULT");
    assert.match(result.message, /No verified trained model/);
  });

  it("identifies explicit sample geometry", () => {
    const result = getMapDemoNotice({
      isDemo: true,
      isSampleFixture: true,
      features: [{}],
    });

    assert.equal(result.title, "SAMPLE FIXTURE");
  });

  it("recognizes per-feature sample provenance", () => {
    const result = getMapDemoNotice({
      features: [{ _isSampleFixture: true }],
    });

    assert.equal(result.title, "SAMPLE FIXTURE");
  });

  it("does not claim geometry for an empty sample fixture", () => {
    const result = getMapDemoNotice({
      isSampleFixture: true,
      features: [],
    });

    assert.equal(result.title, "SIMULATED RESULT");
  });

  it("does not display a demo banner for real results", () => {
    assert.equal(
      getMapDemoNotice({
        isDemo: false,
        features: [{}],
      }),
      null
    );
  });
});

export function getMapDemoNotice({
  isDemo = false,
  isSampleFixture = false,
  features = [],
} = {}) {
  const safeFeatures = Array.isArray(features) ? features : [];

  const containsSampleGeometry = safeFeatures.length > 0 && (
    isSampleFixture === true ||
    safeFeatures.some((feature) =>
      feature?._isSampleFixture === true ||
      feature?.properties?._isSampleFixture === true ||
      feature?.metadata?._isSampleFixture === true
    )
  );

  if (containsSampleGeometry) {
    return {
      title: "SAMPLE FIXTURE",
      message: "Sample geometry and mock categories. Not real farm locations or verified disease predictions.",
    };
  }

  if (isDemo || isSampleFixture) {
    return {
      title: "SIMULATED RESULT",
      message: "No verified trained model prediction is available. Empty overlays do not establish absence of crop stress.",
    };
  }

  return null;
}

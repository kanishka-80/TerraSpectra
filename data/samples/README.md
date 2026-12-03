# TerraSpectra Demonstration Samples

No approved real hyperspectral demonstration sample is currently
included in this directory.

Before adding a sample:
- Obtain an approved source scene and verify its license.
- Record source name, acquisition date, and scene identifier.
- Record CRS, affine transform, and spatial bounds.
- Record band names, wavelengths, units, and band order.
- Document NoData representation and masking behavior.
- Verify label definitions and split provenance.
- Record the preprocessing configuration used.
- Keep large source imagery out of Git unless approved by the team.

A reproducible demo should include an approved small input,
configuration version, expected output dimensions, and metadata
that traces generated tiles to the source scene.

Synthetic software fixtures are not evidence of real-scene
crop-disease detection or scientific validation.

# TerraSpectra — Week 4 Day 4 Progress

Date: 30 November 2026
Owner: Khushi
Branch: khushi

## Objective

Today's focus is to organize the data validation requirements for
the upcoming model integration phase. The existing data pipeline
provides a foundation for patch preparation, preprocessing, dataset
loading, and dimensionality reduction. The next step is to ensure
that these components follow a clearly documented interface.

## Validation Checklist

Input data should be checked for expected dimensions, valid data
types, finite values, and consistent sample counts. Patch metadata
and labels should remain aligned throughout the loading process.
Any unexpected input should produce a clear validation error rather
than being silently modified.

## Preprocessing Compatibility

Normalization and PCA must preserve the training-only fitting rule.
Validation and test samples should be transformed using the fitted
training parameters. Band ordering and feature dimensions must remain
consistent across all dataset splits.

## Integration Dependencies

The model owner still needs to confirm tensor layout, patch size,
spectral band selection, wavelength metadata, normalization range,
and label encoding. Dataset source, license, acquisition details,
and approved data splits also require verification.

## Reporting and Reproducibility

Future experiments should record dataset provenance, configuration,
preprocessing settings, and test results. Synthetic fixtures may
support software testing but cannot establish real-scene performance.

## Next Steps

Review the confirmed data contract before changing interfaces.
After approval, prepare focused integration tests and validate
compatibility with the selected model input requirements.

## Day 4 Status

Validation planning has been documented. Real-data validation and
model integration remain pending until required confirmations arrive.

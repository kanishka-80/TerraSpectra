# Rice Blast Dataset Access Check — 9 December 2026

## Purpose
This check records the current access status of the Rice Blast hyperspectral dataset registered in TerraSpectra.

## Verified information
The dataset is registered from Zenodo record 20791118. Its three listed archives are Nangeng44.zip, Wuyungeng7.zip, and Nipponbare.zip. The repository contains the dataset metadata, file listing, and README documentation. The dataset record identifies the license as Creative Commons Attribution 4.0.

## Access attempt
An attempt was made to inspect the Nangeng44.zip archive through the Zenodo container endpoint. The request returned HTTP 403 Forbidden. No archive contents were retrieved, and no dataset archive was downloaded during this check.

## Current limitations
The internal directory structure, individual sample files, sample-level disease labels, and availability of healthy controls remain unverified. The dataset must not yet be treated as training-ready.

## Next actions
Retry archive inspection using an available access method. Verify the actual sample structure and label information before creating a real-data manifest. Keep this hyperspectral disease dataset separate from the Dryad rice salinity dataset. Run validation only after genuine sample metadata is available.

## Integrity note
This document records observed results only. It does not claim that model training, real-scene validation, or disease classification has been completed.

# TerraSpectra - Week 4 Final Cross-Team Handoff

## 1. Backend Handoff Status

Backend Engineer: Kanishka Gupta.

The Week 4 backend implementation and documented local
mock demonstration workflow are ready for team review.

Final team acknowledgement and unresolved integration
approval remain pending.

## 2. Backend Deliverables

- Versioned API contract.
- Frontend-compatible analysis and readiness endpoints.
- Synchronous completed job retrieval.
- Bounded resource protection.
- Security configuration and structured logging.
- Automated regression test suite.
- Benchmark script and performance results.
- Reproducible local demonstration runner.
- Deployment and troubleshooting guide.
- Final backend and integration reports.
- Consolidated open issues.

## 3. Startup Instructions

From the repository root:

    python -m pip install -r backend/requirements.txt

    python backend/scripts/run_demo.py

Run automated demonstration verification:

    python backend/scripts/run_demo.py --verify

Run all backend regression tests:

    python -m pytest backend/tests -q

Expected full backend regression result:

    517 passed, 1 warning

Expected demonstration result:

    Checks passed: 31

## 4. Frontend Handoff - Ritik

Required follow-up:

1. Resolve MapLibre worker loading failure.
2. Verify map rendering and GIS controls.
3. Correct the sample geometry banner for connected mock responses.
4. Review connected-mode automated test expectations.
5. Preserve backend mock and model provenance flags.
6. Do not display absent metrics as scientific measurements.

API base URL:

    http://127.0.0.1:8000

Approved local frontend origins:

- http://localhost:5173
- http://127.0.0.1:5173

## 5. ML Handoff - Harsh

Required follow-up:

1. Deliver an approved trained checkpoint.
2. Provide model architecture and version metadata.
3. Confirm exact input dimensions and spectral depth.
4. Confirm odd spatial patch dimensions.
5. Provide verified label mapping and preprocessing contract.
6. Supply reproducible real-data evaluation evidence.
7. Confirm output semantics and uncertainty limitations.

Do not substitute experimental synthetic checkpoints for
approved trained model artifacts.

## 6. Data Handoff - Khushi

Required follow-up:

1. Deliver approved hyperspectral source data.
2. Confirm dataset provenance and license.
3. Supply spectral wavelength metadata and band ordering.
4. Deliver training-compatible preprocessing artifacts.
5. Resolve patch dimension mismatch with ML.
6. Confirm NoData handling, CRS and spatial metadata.
7. Provide a validated inference data provider contract.

## 7. Backend Follow-up

After verified ML and data delivery:

1. Validate the artifact and preprocessing contracts.
2. Configure the trusted checkpoint and approved data provider.
3. Configure verified model execution resource limits.
4. Verify model initialization and readiness.
5. Execute actual inference integration tests.
6. Confirm output provenance and geographic alignment.
7. Benchmark actual model inference.
8. Update readiness and deployment documentation.

No automatic fallback to mock mode is permitted when real
model execution is explicitly requested and unavailable.

## 8. Acceptance Boundaries

| Scope | Status |
| --- | --- |
| Week 4 backend implementation | Completed |
| Mock API integration | Verified |
| Local demonstration | Verified |
| Full backend regression | Passed |
| Complete frontend visual acceptance | Pending |
| Real model and approved data integration | Blocked |
| Production deployment | Not verified |
| Team acknowledgement | Pending |

## 9. Document Index

- [Backend README](../../backend/README.md)
- [API contract](week4_api_contract.md)
- [API examples](api_examples.md)
- [Deployment guide](week4_day6_deployment_guide.md)
- [Backend completion report](week4_final_backend_report.md)
- [Integration report](week4_final_integration_report.md)
- [Integration checklist](week4_integration_checklist.md)
- [Open issues](week4_open_issues.md)

## 10. Handoff Conclusion

The backend deliverables are prepared for team review
and reproducible local mock demonstration.

Full platform completion remains dependent on the
documented cross-team requirements.

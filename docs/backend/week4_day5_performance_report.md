# TerraSpectra - Week 4 Day 5 Backend Performance Report

## 1. Benchmark Scope

Local Windows loopback HTTP benchmark using one Uvicorn server process with the backend mock adapter.

- Five warm-up requests per sequential endpoint.
- Fifty measured requests per sequential endpoint.
- Five sequential endpoint scenarios.
- Twenty concurrent requests using four client workers.
- Application structured logging enabled.
- Uvicorn access logging disabled.
- P95 uses the nearest-rank percentile method.
- Each request uses a local HTTP connection.

## 2. API Latency and Throughput

| Endpoint | Requests | Mean ms | P50 ms | P95 ms | Min ms | Max ms | Requests/s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| health | 50 | 8.909 | 2.322 | 25.811 | 1.626 | 27.941 | 110.68 |
| system_status | 50 | 9.659 | 2.595 | 26.207 | 1.965 | 28.239 | 102.05 |
| analyze | 50 | 7.808 | 3.276 | 28.061 | 2.887 | 29.978 | 125.48 |
| predictions | 50 | 7.265 | 3.071 | 27.282 | 2.635 | 28.825 | 134.78 |
| job_retrieval | 50 | 6.042 | 2.488 | 25.199 | 2.157 | 28.909 | 161.63 |
| Concurrent analysis | 20 | 12.34 | 11.441 | 22.821 | 3.328 | 28.372 | 295.29 |

## 3. Process Resource Consumption

| Resource | Measurement |
| --- | --- |
| Initial working-set memory | 52.04 MiB |
| Final working-set memory | 53.53 MiB |
| Peak working-set memory | 54.33 MiB |
| Working-set change | 1.49 MiB |
| Process CPU time | 1.109 seconds |
| Concurrent workers | 4 |

The initial benchmark identified the Windows virtual environment launcher rather than the listening server process. The benchmark was corrected to identify the actual server PID and rerun. Only corrected measurements are recorded here.

Peak working set covers the server process lifetime. CPU time differences cover warm-up and measured workload. Working-set measurements include shared memory and do not represent Python heap size or GPU VRAM.

## 4. Verification Results

| Verification | Result |
| --- | --- |
| Previous backend baseline | 501 passing tests |
| New Day 5 integration tests | 16 |
| Complete backend regression | 517 passed, 1 warning |
| Targeted integration tests | 16 passed |
| Live integration checks | 25/25 passed |
| Sequential measured requests | 250/250 successful |
| Concurrent measured requests | 20/20 successful |
| Failed benchmark requests | 0 |

## 5. Interpretation

All measured requests completed successfully. The short concurrent run demonstrates local mock API operation with four workers, not maximum sustainable production throughput.

## 6. Limitations

- Benchmark uses the local synchronous mock backend.
- Spatial model-shaped responses were generated only in isolated tests.
- No real-data scientific accuracy or inference claims are made.
- No GPU memory measurements are available from this benchmark.
- Short-duration working-set changes do not establish leak-free execution.
- Production deployment, authentication and capacity remain unverified.

## 7. Reproduction

From the repository root run:

python backend/scripts/week4_day5_benchmark.py

The script writes the actual measured values to week4_day5_benchmark_results.json.

[Machine-readable benchmark results](week4_day5_benchmark_results.json)

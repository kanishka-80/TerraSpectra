/**
 * TerraSpectra — usePrediction Hook (Week 3 Integration)
 *
 * Manages the complete lifecycle of backend prediction requests:
 *   idle → loading (queued / running) → success | empty | error
 *
 * Features:
 *   • Guard against concurrent / duplicate submissions while a request is in flight.
 *   • Automatic polling of asynchronous inference jobs via GET /api/v1/jobs/{job_id}.
 *   • Surfaces granular loading, async progress, success, empty, and error states.
 *   • Supports both Hyperspectral Scene Analysis (submitAnalysis) and Leaf Image Scanner (predict).
 *   • Transparent switch between switchable mock adapter and live backend API.
 *   • Stores system readiness metadata, error code, and detailed error message.
 */

import { useState, useCallback, useRef, useEffect } from "react";
import {
  submitAnalysis,
  pollJobUntilComplete,
  predictDisease,
  checkHealth,
  checkSystemStatus,
} from "../services/predictionService.js";
import { USE_MOCK } from "../services/apiClient.js";
import { adaptPredictionResponse } from "../adapters/predictionAdapter.js";
import { JOB_STATUS } from "../types/prediction.js";

/**
 * @typedef {"idle"|"loading"|"success"|"empty"|"error"} RequestStatus
 */

export function usePrediction() {
  const [status, setStatus] = useState("idle");
  const [result, setResult] = useState(null);
  const [viewModel, setViewModel] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);
  const [errorCode, setErrorCode] = useState(null);
  const [errorRequestId, setErrorRequestId] = useState(null);
  const [jobStatus, setJobStatus] = useState(null);
  const [jobProgress, setJobProgress] = useState(null);
  const [systemStatus, setSystemStatus] = useState(null);
  const [systemStatusError, setSystemStatusError] = useState(null);

  const pollAbortRef = useRef(null);

  useEffect(() => {
    return () => {
      pollAbortRef.current?.abort();
    };
  }, []);

  /**
   * Submit an analysis inference request (hyperspectral bounding box / dataset).
   * Automatically polls /api/v1/jobs/{job_id} when the backend queues an async job.
   *
   * @param {object} payload
   */
  const runAnalysis = useCallback(
    async (payload) => {
      if (status === "loading") return; // Guard: prevent repeated submission

      pollAbortRef.current?.abort();
      const abortController = new AbortController();
      pollAbortRef.current = abortController;

      setStatus("loading");
      setResult(null);
      setViewModel(null);
      setErrorMessage(null);
      setErrorCode(null);
      setErrorRequestId(null);
      setJobStatus(null);
      setJobProgress(null);

      try {
        let finalResponse = await submitAnalysis(payload);
        let vm = adaptPredictionResponse(finalResponse);

        if (
          (vm.status === JOB_STATUS.QUEUED || vm.status === JOB_STATUS.RUNNING) &&
          vm.jobId
        ) {
          setJobStatus(vm.status);
          setJobProgress(typeof vm.progress === "number" ? vm.progress : 0);
          setViewModel(vm);

          finalResponse = await pollJobUntilComplete(vm.jobId, {
            signal: abortController.signal,
            onProgress: (jobEnvelope) => {
              const nextStatus = String(jobEnvelope?.status || "").toLowerCase();
              if (nextStatus) setJobStatus(nextStatus);
              if (typeof jobEnvelope?.progress === "number") {
                setJobProgress(jobEnvelope.progress);
              }
            },
          });

          vm = adaptPredictionResponse(finalResponse);
        }

        setResult(finalResponse);
        setViewModel(vm);

        if (!finalResponse || vm.status === "empty") {
          setJobStatus(JOB_STATUS.COMPLETED);
          setJobProgress(1);
          setStatus("empty");
          return;
        }

        if (vm.status === "error") {
          setJobStatus(JOB_STATUS.FAILED);
          setStatus("error");
          setErrorMessage(vm.message || "Analysis error occurred.");
          setErrorCode(vm.errorCode || "ANALYSIS_ERROR");
          return;
        }

        setJobStatus(JOB_STATUS.COMPLETED);
        setJobProgress(1);
        setStatus("success");
      } catch (err) {
        if (err?.errorCode === "POLL_CANCELLED") return;
        setJobStatus(JOB_STATUS.FAILED);
        setErrorMessage(err?.message || "Failed to complete prediction analysis.");
        setErrorCode(err?.errorCode || "ANALYSIS_FAILED");
        setErrorRequestId(err?.requestId || null);
        setStatus("error");
      }
    },
    [status]
  );

  /**
   * Submit image files for leaf disease prediction.
   *
   * @param {File[]} files
   */
  const predict = useCallback(
    async (files) => {
      if (status === "loading") return; // Guard: prevent repeated submission

      if (!files || files.length === 0) {
        setErrorMessage("Please select at least one image file before analysing.");
        setErrorCode("NO_INPUT_FILES");
        setStatus("error");
        return;
      }

      setStatus("loading");
      setResult(null);
      setErrorMessage(null);
      setErrorCode(null);

      try {
        const data = await predictDisease(files);

        if (!data) {
          setStatus("empty");
          setResult(null);
          return;
        }

        setResult(data);
        setStatus("success");
      } catch (err) {
        setErrorMessage(err?.message || "Prediction request failed.");
        setErrorCode(err?.errorCode || "PREDICTION_FAILED");
        setStatus("error");
      }
    },
    [status]
  );

  /**
   * Check backend health.
   */
  const checkBackendHealth = useCallback(() => checkHealth(), []);

  /**
   * Check backend system operational status and store readiness details.
   */
  const checkBackendStatus = useCallback(async () => {
    setSystemStatusError(null);
    try {
      const statusInfo = await checkSystemStatus();
      setSystemStatus(statusInfo);
      return statusInfo;
    } catch (err) {
      setSystemStatus(null);
      setSystemStatusError({
        message: err?.message || "Unable to reach backend system status endpoint.",
        errorCode: err?.errorCode || "STATUS_PROBE_FAILED",
        requestId: err?.requestId || null,
        status: err?.status ?? 0,
      });
      throw err;
    }
  }, []);

  /**
   * Reset the hook state back to idle.
   */
  const reset = useCallback(() => {
    pollAbortRef.current?.abort();
    setStatus("idle");
    setResult(null);
    setViewModel(null);
    setErrorMessage(null);
    setErrorCode(null);
    setErrorRequestId(null);
    setJobStatus(null);
    setJobProgress(null);
  }, []);

  return {
    status,
    result,
    viewModel,
    errorMessage,
    errorCode,
    errorRequestId,
    jobStatus,
    jobProgress,
    systemStatus,
    systemStatusError,
    isMockMode: USE_MOCK,
    isIdle: status === "idle",
    isLoading: status === "loading",
    isSuccess: status === "success",
    isEmpty: status === "empty",
    isError: status === "error",
    hasResult: (status === "success" || status === "empty") && result !== null,
    runAnalysis,
    predict,
    checkBackendHealth,
    checkBackendStatus,
    reset,
  };
}

export default usePrediction;

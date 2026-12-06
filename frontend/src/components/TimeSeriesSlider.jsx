/**
 * TerraSpectra — TimeSeriesSlider Component
 *
 * Week 4 Day 4 Deliverable
 *
 * Multi-temporal pass scrubber allowing users to step or play across
 * chronological `acquisition_date` passes and track stress progression.
 * Synchronizes directly with `dateFilter` in `usePredictionFilters`.
 */

import { useState, useEffect, useMemo } from "react";
import {
  Calendar,
  Play,
  Pause,
  ChevronLeft,
  ChevronRight,
  AlertTriangle,
} from "lucide-react";
import { stepTimelineDate } from "../hooks/usePredictionFilters.js";

export default function TimeSeriesSlider({
  timelineDates = [],
  activeDate = "all",
  onDateChange,
  totalFeatures = 0,
}) {
  const [isPlaying, setIsPlaying] = useState(false);

  const hasMultiplePasses = Array.isArray(timelineDates) && timelineDates.length > 1;
  const effectiveIsPlaying = isPlaying && hasMultiplePasses;

  // Auto-advance across chronological date passes while playing
  useEffect(() => {
    if (!effectiveIsPlaying) return undefined;

    const timerId = setInterval(() => {
      const datesOnly = timelineDates.map((d) => d.date);
      const currentIdx = datesOnly.indexOf(activeDate);
      const nextIdx = currentIdx === -1 ? 0 : (currentIdx + 1) % datesOnly.length;
      onDateChange?.(datesOnly[nextIdx]);
    }, 1500);

    return () => clearInterval(timerId);
  }, [effectiveIsPlaying, timelineDates, activeDate, onDateChange]);

  const activeStepIndex = useMemo(() => {
    if (!activeDate || activeDate === "all") return 0;
    const idx = timelineDates.findIndex((item) => item.date === activeDate);
    return idx >= 0 ? idx + 1 : 0;
  }, [timelineDates, activeDate]);

  const activePass = useMemo(() => {
    if (activeStepIndex === 0) {
      const totalAlerts = timelineDates.reduce((sum, d) => sum + d.stressed, 0);
      return {
        label: `All Passes (${timelineDates.length})`,
        total: totalFeatures,
        stressed: totalAlerts,
      };
    }
    const bucket = timelineDates[activeStepIndex - 1];
    return {
      label: bucket.date,
      total: bucket.total,
      stressed: bucket.stressed,
    };
  }, [timelineDates, activeStepIndex, totalFeatures]);

  if (!hasMultiplePasses) {
    return null;
  }

  const handleSelectDate = (nextDate) => {
    setIsPlaying(false);
    onDateChange?.(nextDate);
  };

  const handleSliderChange = (event) => {
    const step = Number(event.target.value);
    const nextDate = step <= 0 ? "all" : timelineDates[step - 1]?.date || "all";
    handleSelectDate(nextDate);
  };

  return (
    <section
      className="time-series-card"
      aria-label="Multi-Temporal Time-Series Slider"
    >
      <div className="time-series-header">
        <div className="time-series-title">
          <Calendar size={16} />
          <div>
            <h4>Multi-Temporal Pass Timeline</h4>
            <p className="time-series-subtitle">
              Scrub across acquisition dates to inspect crop stress progression
            </p>
          </div>
        </div>

        <div className="time-series-summary">
          <span className="time-series-active-pill">{activePass.label}</span>
          <span className="time-series-stat">
            {activePass.total} patch{activePass.total === 1 ? "" : "es"}
          </span>
          {activePass.stressed > 0 && (
            <span className="time-series-alert-pill">
              <AlertTriangle size={11} />
              {activePass.stressed} alert{activePass.stressed === 1 ? "" : "s"}
            </span>
          )}
        </div>
      </div>

      <div className="time-series-controls">
        <div className="time-series-buttons" role="group" aria-label="Timeline playback controls">
          <button
            type="button"
            className="ts-icon-btn"
            onClick={() =>
              handleSelectDate(stepTimelineDate(timelineDates, activeDate, -1))
            }
            title="Previous acquisition pass"
            aria-label="Previous acquisition pass"
          >
            <ChevronLeft size={15} />
          </button>

          <button
            type="button"
            className={`ts-play-btn ${effectiveIsPlaying ? "playing" : ""}`}
            onClick={() => setIsPlaying((prev) => !prev)}
            aria-pressed={effectiveIsPlaying}
            title={
              effectiveIsPlaying
                ? "Pause timeline playback"
                : "Play timeline passes"
            }
          >
            {effectiveIsPlaying ? <Pause size={14} /> : <Play size={14} />}
            <span>{effectiveIsPlaying ? "Pause" : "Play"}</span>
          </button>

          <button
            type="button"
            className="ts-icon-btn"
            onClick={() =>
              handleSelectDate(stepTimelineDate(timelineDates, activeDate, 1))
            }
            title="Next acquisition pass"
            aria-label="Next acquisition pass"
          >
            <ChevronRight size={15} />
          </button>
        </div>

        <div className="time-series-slider-wrap">
          <input
            type="range"
            min={0}
            max={timelineDates.length}
            step={1}
            value={activeStepIndex}
            onChange={handleSliderChange}
            className="time-series-range"
            aria-label="Select acquisition date pass"
            aria-valuetext={activePass.label}
          />
          <div className="time-series-ticks">
            <button
              type="button"
              className={`ts-tick-pill ${activeDate === "all" ? "active" : ""}`}
              onClick={() => handleSelectDate("all")}
            >
              All ({timelineDates.length})
            </button>
            {timelineDates.map((bucket) => (
              <button
                key={bucket.date}
                type="button"
                className={`ts-tick-pill ${
                  activeDate === bucket.date ? "active" : ""
                }`}
                onClick={() => handleSelectDate(bucket.date)}
                title={`${bucket.date}: ${bucket.total} patches, ${bucket.stressed} alerts`}
              >
                <span>{bucket.date}</span>
                {bucket.stressed > 0 && (
                  <span className="ts-tick-alert-dot" aria-hidden="true" />
                )}
              </button>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

import { useEffect, useRef, useState, type RefObject } from "react";
import { useTranslation } from "react-i18next";
import { useTourStore } from "../state/tourStore";
import { STEP_TIMECODES } from "../data/tourTimecodes";

interface Props {
  audioRef: RefObject<HTMLAudioElement | null>;
}

const TOTAL_STEPS = STEP_TIMECODES.length;

// Step title keys in i18n — must match GuidedTour step order
const STEP_TITLE_KEYS = Array.from({ length: TOTAL_STEPS }, (_, i) => `tour.demoStep${i}Title`);

export default function NarrationBar({ audioRef }: Props) {
  const { t } = useTranslation();
  const { isNarrated, isTourRunning, stepIndex, endTour } = useTourStore();
  const [isPaused, setIsPaused] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const animRef = useRef<number>(null);

  // Track audio time for the progress bar using requestAnimationFrame
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio || !isNarrated || !isTourRunning) {
      cancelAnimationFrame(animRef.current ?? 0);
      return;
    }

    function tick() {
      setCurrentTime(audio!.currentTime);
      animRef.current = requestAnimationFrame(tick);
    }

    animRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animRef.current ?? 0);
  }, [audioRef, isNarrated, isTourRunning]);

  // Listen for audio metadata load to get total duration
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    function onMetadata() {
      setDuration(audio!.duration);
    }

    if (audio.duration && isFinite(audio.duration)) {
      setDuration(audio.duration);
    }

    audio.addEventListener("loadedmetadata", onMetadata);
    return () => audio.removeEventListener("loadedmetadata", onMetadata);
  }, [audioRef]);

  // Sync paused state with actual audio state
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    function onPlay()  { setIsPaused(false); }
    function onPause() { setIsPaused(true);  }

    audio.addEventListener("play",  onPlay);
    audio.addEventListener("pause", onPause);
    return () => {
      audio.removeEventListener("play",  onPlay);
      audio.removeEventListener("pause", onPause);
    };
  }, [audioRef]);

  if (!isNarrated || !isTourRunning) return null;

  const safeStep   = Math.min(stepIndex, TOTAL_STEPS - 1);
  const stepLabel  = t(STEP_TITLE_KEYS[safeStep]);
  const totalSec   = duration > 0 ? duration : (STEP_TIMECODES[TOTAL_STEPS - 1] + 30);
  const progressPct = totalSec > 0 ? Math.min(100, (currentTime / totalSec) * 100) : 0;

  function formatTime(sec: number) {
    const m = Math.floor(sec / 60);
    const s = Math.floor(sec % 60);
    return `${m}:${String(s).padStart(2, "0")}`;
  }

  function togglePlayPause() {
    const audio = audioRef.current;
    if (!audio) return;
    if (audio.paused) {
      audio.play().catch(() => {});
    } else {
      audio.pause();
    }
  }

  function handleStop() {
    const audio = audioRef.current;
    if (audio) {
      audio.pause();
      audio.currentTime = 0;
    }
    endTour();
  }

  function handleProgressClick(e: React.MouseEvent<HTMLDivElement>) {
    const audio = audioRef.current;
    if (!audio || totalSec === 0) return;
    const rect = e.currentTarget.getBoundingClientRect();
    const ratio = (e.clientX - rect.left) / rect.width;
    audio.currentTime = ratio * totalSec;
  }

  return (
    <div
      className="fixed bottom-5 left-1/2 -translate-x-1/2 z-[11000] flex items-center gap-3
                 px-4 py-2.5 rounded-2xl shadow-2xl border
                 bg-demo-surface border-demo-border text-demo-text
                 min-w-[340px] max-w-[560px] w-[90vw]"
      role="region"
      aria-label="Narrated tour controls"
    >
      {/* Play / Pause */}
      <button
        onClick={togglePlayPause}
        className="flex-shrink-0 w-8 h-8 flex items-center justify-center rounded-full
                   bg-demo-accent text-white hover:opacity-90 transition-opacity"
        title={isPaused ? "Resume narration" : "Pause narration"}
      >
        {isPaused ? (
          <svg viewBox="0 0 24 24" fill="currentColor" className="w-4 h-4 ml-0.5">
            <path d="M8 5v14l11-7z" />
          </svg>
        ) : (
          <svg viewBox="0 0 24 24" fill="currentColor" className="w-4 h-4">
            <path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z" />
          </svg>
        )}
      </button>

      {/* Step info + progress */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center justify-between mb-1 gap-2">
          <span className="text-demo-xs text-demo-text-muted truncate">
            {safeStep + 1}/{TOTAL_STEPS} · {stepLabel}
          </span>
          <span className="text-demo-xs text-demo-text-muted flex-shrink-0 tabular-nums">
            {formatTime(currentTime)} / {formatTime(totalSec)}
          </span>
        </div>

        {/* Progress bar — clickable to seek */}
        <div
          className="h-1.5 rounded-full bg-demo-border cursor-pointer overflow-hidden"
          onClick={handleProgressClick}
          title="Click to seek"
        >
          <div
            className="h-full rounded-full bg-demo-accent transition-[width] duration-100"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      {/* Stop */}
      <button
        onClick={handleStop}
        className="flex-shrink-0 w-7 h-7 flex items-center justify-center rounded-full
                   border border-demo-border text-demo-text-muted hover:text-demo-accent
                   hover:border-demo-accent transition-colors"
        title="Stop narrated tour"
      >
        <svg viewBox="0 0 24 24" fill="currentColor" className="w-3.5 h-3.5">
          <path d="M6 6h12v12H6z" />
        </svg>
      </button>
    </div>
  );
}

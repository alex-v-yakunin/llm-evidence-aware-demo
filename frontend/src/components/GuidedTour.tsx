import { useEffect, useRef } from "react";
import { Joyride, EVENTS, STATUS, type Controls, type EventData } from "react-joyride";
import { useTranslation } from "react-i18next";
import { DEMO_QUERIES, useQueryStore } from "../state/queryStore";
import { useTourStore } from "../state/tourStore";
import { useThemeStore } from "../state/themeStore";
import { runQuery } from "../lib/api";
import { STEP_TIMECODES } from "../data/tourTimecodes";
import NarrationBar from "./NarrationBar";

const Q1 = DEMO_QUERIES.find((q) => q.id === "q1")!;

async function goTo(path: string) {
  useTourStore.getState().navigate?.(path);
  // Yield to let React re-render the new route before joyride looks for targets.
  await new Promise<void>((r) => setTimeout(r, 150));
}

async function runVectorQ1() {
  const store = useQueryStore.getState();
  store.setQuery(Q1.query);
  store.setMode("vector");
  store.setLoading(true);
  await new Promise<void>((r) => setTimeout(r, 0));
  const result = await runQuery({ query: Q1.query, mode: "vector", fallback: true });
  useQueryStore.getState().setResult(result);
}

async function runGraphQ1() {
  const store = useQueryStore.getState();
  store.setQuery(Q1.query);
  store.setMode("graph");
  store.setLoading(true);
  await new Promise<void>((r) => setTimeout(r, 0));
  const result = await runQuery({ query: Q1.query, mode: "graph", fallback: true });
  useQueryStore.getState().setResult(result);
}

async function runHybridQ1() {
  const store = useQueryStore.getState();
  store.setQuery(Q1.query);
  store.setMode("hybrid");
  store.setLoading(true);
  await new Promise<void>((r) => setTimeout(r, 0));
  const result = await runQuery({ query: Q1.query, mode: "hybrid", fallback: true });
  useQueryStore.getState().setResult(result);
}

async function runHybridSemanticQ1() {
  const store = useQueryStore.getState();
  store.setQuery(Q1.query);
  store.setMode("hybrid_with_semantic_model");
  store.setLoading(true);
  await new Promise<void>((r) => setTimeout(r, 0));
  const result = await runQuery({ query: Q1.query, mode: "hybrid_with_semantic_model", fallback: true });
  useQueryStore.getState().setResult(result);
}

export default function GuidedTour() {
  const { t } = useTranslation();
  const { isTourRunning, isNarrated, stepIndex, setStep, endTour } = useTourStore();
  const { isDark } = useThemeStore();
  const audioRef = useRef<HTMLAudioElement>(null);

  // Play / pause audio when narrated mode changes
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    if (isNarrated && isTourRunning) {
      audio.play().catch(() => {
        // Autoplay blocked by browser — user must interact first; NarrationBar will show play button
      });
    } else {
      audio.pause();
    }
  }, [isNarrated, isTourRunning]);

  // Reset audio when tour ends
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;
    if (!isTourRunning) {
      audio.pause();
      audio.currentTime = 0;
    }
  }, [isTourRunning]);

  // Auto-advance steps by audio timecodes
  useEffect(() => {
    const audio = audioRef.current;
    if (!audio || !isNarrated) return;

    function onTimeUpdate() {
      const nextTimecode = STEP_TIMECODES[stepIndex + 1];
      if (nextTimecode !== undefined && audio!.currentTime >= nextTimecode) {
        setStep(stepIndex + 1);
      }
    }

    audio.addEventListener("timeupdate", onTimeUpdate);
    return () => audio.removeEventListener("timeupdate", onTimeUpdate);
  }, [isNarrated, stepIndex, setStep]);

  const joyrideStyles = {
    options: {
      primaryColor:    isDark ? "#FF1E32" : "#E30611",
      backgroundColor: isDark ? "#1A1A1A" : "#FFFFFF",
      textColor:       isDark ? "#F0F0F0" : "#141414",
      arrowColor:      isDark ? "#1A1A1A" : "#FFFFFF",
      overlayColor:    isDark ? "rgba(0,0,0,0.65)" : "rgba(0,0,0,0.45)",
    },
  };

  const steps = [
    // Step 0 — Welcome
    {
      target: "body",
      placement: "center" as const,
      title: t("tour.demoStep0Title"),
      content: t("tour.demoStep0Content"),
    },
    // Step 1 — Mode selector: tour sets Vector Only + Q1 query
    {
      target: '[data-tour="mode-selector"]',
      placement: "bottom" as const,
      title: t("tour.demoStep1Title"),
      content: t("tour.demoStep1Content"),
      before: async () => {
        const store = useQueryStore.getState();
        store.setQuery(Q1.query);
        store.setMode("vector");
      },
    },
    // Step 2 — QueryBar: run the vector query
    {
      target: '[data-tour="query-bar"]',
      placement: "bottom" as const,
      title: t("tour.demoStep2Title"),
      content: t("tour.demoStep2Content"),
      before: runVectorQ1,
      beforeTimeout: 30000,
    },
    // Step 3 — Retrieval / Selected Context: INC-001 absent
    {
      target: '[data-tour="selected-context-panel"]',
      placement: "right" as const,
      title: t("tour.demoStep3Title"),
      content: t("tour.demoStep3Content"),
      before: () => goTo("/retrieval"),
    },
    // Step 4 — Evidence intro: what are claims?
    {
      target: '[data-tour="evidence-header"]',
      placement: "bottom" as const,
      title: t("tour.demoStep4Title"),
      content: t("tour.demoStep4Content"),
      before: () => goTo("/evidence"),
    },
    // Step 5 — CLAIM-Q1-01: strong support even in Vector Only
    {
      target: '[data-tour="CLAIM-Q1-01"]',
      placement: "top" as const,
      title: t("tour.demoStep5Title"),
      content: t("tour.demoStep5Content"),
    },
    // Step 6 — CLAIM-Q1-02: Unsupported (INC-001 missing)
    {
      target: '[data-tour="CLAIM-Q1-02"]',
      placement: "top" as const,
      title: t("tour.demoStep6Title"),
      content: t("tour.demoStep6Content"),
    },
    // Step 7 — CLAIM-Q1-03: partial support in Vector Only
    {
      target: '[data-tour="CLAIM-Q1-03"]',
      placement: "top" as const,
      title: t("tour.demoStep7Title"),
      content: t("tour.demoStep7Content"),
    },
    // Step 8 — Corpus UMAP: INC-001 far from the cluster
    {
      target: '[data-tour="corpus-umap"]',
      placement: "bottom" as const,
      title: t("tour.demoStep8Title"),
      content: t("tour.demoStep8Content"),
      before: async () => {
        await goTo("/corpus");
        const btn = document.querySelector('[data-tour="corpus-embedding-btn"]') as HTMLButtonElement;
        btn?.click();
        await new Promise<void>((r) => setTimeout(r, 150));
      },
    },
    // Step 9 — Mode selector: switch to Graph Only + run
    {
      target: '[data-tour="mode-selector"]',
      placement: "bottom" as const,
      title: t("tour.demoStep9Title"),
      content: t("tour.demoStep9Content"),
      before: runGraphQ1,
      beforeTimeout: 30000,
    },
    // Step 10 — Retrieval / Selected Context: 12 docs, noisy
    {
      target: '[data-tour="selected-context-panel"]',
      placement: "right" as const,
      title: t("tour.demoStep10Title"),
      content: t("tour.demoStep10Content"),
      before: () => goTo("/retrieval"),
    },
    // Step 11 — Corpus Graph: ADR-001 edge visible
    {
      target: '[data-tour="corpus-graph"]',
      placement: "bottom" as const,
      title: t("tour.demoStep11Title"),
      content: t("tour.demoStep11Content"),
      before: async () => {
        await goTo("/corpus");
        const btn = document.querySelector('[data-tour="corpus-graph-btn"]') as HTMLButtonElement;
        btn?.click();
        await new Promise<void>((r) => setTimeout(r, 150));
      },
    },
    // Step 12 — Mode selector: switch to Hybrid + run
    {
      target: '[data-tour="mode-selector"]',
      placement: "bottom" as const,
      title: t("tour.demoStep12Title"),
      content: t("tour.demoStep12Content"),
      before: runHybridQ1,
      beforeTimeout: 30000,
    },
    // Step 13 — Retrieval / Excluded panel: 7 cut by reranker
    {
      target: '[data-tour="excluded-panel"]',
      placement: "right" as const,
      title: t("tour.demoStep13Title"),
      content: t("tour.demoStep13Content"),
      before: () => goTo("/retrieval"),
    },
    // Step 14 — CLAIM-Q1-01: still strong after Hybrid
    {
      target: '[data-tour="CLAIM-Q1-01"]',
      placement: "top" as const,
      title: t("tour.demoStep14Title"),
      content: t("tour.demoStep14Content"),
      before: () => goTo("/evidence"),
    },
    // Step 15 — CLAIM-Q1-02: now Strong (flipped from Unsupported)
    {
      target: '[data-tour="CLAIM-Q1-02"]',
      placement: "top" as const,
      title: t("tour.demoStep15Title"),
      content: t("tour.demoStep15Content"),
    },
    // Step 16 — CLAIM-Q1-03: still partial after Hybrid
    {
      target: '[data-tour="CLAIM-Q1-03"]',
      placement: "top" as const,
      title: t("tour.demoStep16Title"),
      content: t("tour.demoStep16Content"),
    },
    // Step 17 — Mode selector: switch to Hybrid + Semantic Model + run
    {
      target: '[data-tour="mode-selector"]',
      placement: "bottom" as const,
      title: t("tour.demoStep17Title"),
      content: t("tour.demoStep17Content"),
      before: runHybridSemanticQ1,
      beforeTimeout: 30000,
    },
    // Step 18 — Semantic tab: aliases and canonical concepts
    {
      target: '[data-tour="semantic-section"]',
      placement: "top" as const,
      title: t("tour.demoStep18Title"),
      content: t("tour.demoStep18Content"),
      before: () => goTo("/semantic"),
    },
    // Step 19 — Answer tab: wrap-up
    {
      target: '[data-tour="answer-section"]',
      placement: "top" as const,
      title: t("tour.demoStep19Title"),
      content: t("tour.demoStep19Content"),
      before: () => goTo("/answer"),
    },
  ];

  function handleEvent(data: EventData, _controls: Controls) {
    const { status, type, index } = data;

    if (status === STATUS.FINISHED || status === STATUS.SKIPPED) {
      endTour();
      return;
    }

    if (type === EVENTS.STEP_AFTER || type === EVENTS.TARGET_NOT_FOUND) {
      const nextIndex = index + 1;
      setStep(nextIndex);
      // When user manually advances/backs, seek audio to the new step's timecode
      if (isNarrated && audioRef.current) {
        const timecode = STEP_TIMECODES[nextIndex];
        if (timecode !== undefined) {
          audioRef.current.currentTime = timecode;
        }
      }
    }
  }

  return (
    <>
      <audio ref={audioRef} src="/audio/narration_ru.mp3" preload="auto" />
      <NarrationBar audioRef={audioRef} />
      <Joyride
        steps={steps}
        run={isTourRunning}
        stepIndex={stepIndex}
        continuous
        onEvent={handleEvent}
        styles={joyrideStyles}
        options={{
          primaryColor: isDark ? "#FF1E32" : "#E30611",
          zIndex: 10000,
          showProgress: true,
          skipBeacon: true,
          blockTargetInteraction: true,
          buttons: ["back", "close", "primary", "skip"],
          width: 420,
        }}
        locale={{
          back: t("tour.back"),
          close: t("tour.close"),
          last: t("tour.finish"),
          next: t("tour.next"),
          skip: t("tour.skip"),
        }}
      />
    </>
  );
}

import { create } from "zustand";
import { useQueryStore } from "./queryStore";

const LS_GUIDED = "demo-guided-mode";
const LS_VISITED = "demo-has-visited";

function readBool(key: string, fallback: boolean): boolean {
  try {
    const v = localStorage.getItem(key);
    if (v === null) return fallback;
    return v === "true";
  } catch {
    return fallback;
  }
}

function writeBool(key: string, value: boolean) {
  try {
    localStorage.setItem(key, String(value));
  } catch {
    // ignore
  }
}

interface TourState {
  isGuidedMode: boolean;
  isTourRunning: boolean;
  isNarrated: boolean;
  stepIndex: number;
  hasVisited: boolean;
  navigate: ((path: string) => void) | null;

  setGuidedMode: (value: boolean) => void;
  startTour: () => void;
  startNarratedTour: () => void;
  setNarrated: (value: boolean) => void;
  setStep: (index: number) => void;
  endTour: () => void;
  markVisited: () => void;
  setNavigate: (fn: (path: string) => void) => void;
}

export const useTourStore = create<TourState>((set) => ({
  isGuidedMode: readBool(LS_GUIDED, false),
  isTourRunning: false,
  isNarrated: false,
  stepIndex: 0,
  hasVisited: readBool(LS_VISITED, false),
  navigate: null,

  setGuidedMode: (value) => {
    writeBool(LS_GUIDED, value);
    useQueryStore.getState().reset();
    set({ isGuidedMode: value, isNarrated: false, stepIndex: 0 });
    if (value) {
      set({ isTourRunning: true });
    } else {
      set({ isTourRunning: false });
    }
  },

  startTour: () => {
    set({ isTourRunning: true, stepIndex: 0 });
  },

  startNarratedTour: () => {
    useQueryStore.getState().reset();
    set({ isGuidedMode: true, isNarrated: true, isTourRunning: true, stepIndex: 0 });
  },

  setNarrated: (value) => {
    set({ isNarrated: value });
  },

  setStep: (index) => {
    set({ stepIndex: index });
  },

  endTour: () => {
    set({ isTourRunning: false, isNarrated: false, stepIndex: 0 });
  },

  markVisited: () => {
    writeBool(LS_VISITED, true);
    set({ hasVisited: true });
  },

  setNavigate: (fn) => {
    set({ navigate: fn });
  },
}));

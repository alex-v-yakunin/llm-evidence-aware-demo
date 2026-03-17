import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Presentation-grade dark palette — high contrast for projected display.
        demo: {
          bg: "#0f1117",
          surface: "#1a1d27",
          border: "#2a2d3a",
          muted: "#3a3d4a",
          text: "#e8eaf0",
          "text-muted": "#8b8fa8",
          accent: "#6366f1",        // indigo — query / semantic
          "accent-green": "#22c55e", // green — evidence / support
          "accent-amber": "#f59e0b", // amber — warnings / ambiguity
          "accent-red": "#ef4444",   // red — failures / gaps
          "accent-cyan": "#06b6d4",  // cyan — graph / structural
          "accent-violet": "#a855f7", // violet — provenance / lineage
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      fontSize: {
        // Slightly larger base sizes for projected readability.
        "demo-sm": ["0.875rem", { lineHeight: "1.5" }],
        "demo-base": ["1rem", { lineHeight: "1.6" }],
        "demo-lg": ["1.125rem", { lineHeight: "1.6" }],
        "demo-xl": ["1.25rem", { lineHeight: "1.5" }],
        "demo-2xl": ["1.5rem", { lineHeight: "1.4" }],
        "demo-3xl": ["1.875rem", { lineHeight: "1.3" }],
      },
    },
  },
  plugins: [],
};

export default config;

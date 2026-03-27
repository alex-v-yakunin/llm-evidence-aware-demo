import type { Config } from "tailwindcss";

// All demo-* colors reference CSS custom properties (RGB tuples).
// This makes opacity modifiers like bg-demo-accent/20 work correctly in both themes.
const rgb = (v: string) => `rgb(var(${v}) / <alpha-value>)`;

const config: Config = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        demo: {
          bg:             rgb("--demo-bg"),
          surface:        rgb("--demo-surface"),
          border:         rgb("--demo-border"),
          muted:          rgb("--demo-muted"),
          text:           rgb("--demo-text"),
          "text-muted":   rgb("--demo-text-muted"),
          accent:         rgb("--demo-accent"),
          "accent-green": rgb("--demo-accent-green"),
          "accent-amber": rgb("--demo-accent-amber"),
          "accent-red":   rgb("--demo-accent-red"),
          "accent-cyan":  rgb("--demo-accent-cyan"),
          "accent-violet":rgb("--demo-accent-violet"),
        },
      },
      fontFamily: {
        sans: ["MTS Sans", "Roboto", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "monospace"],
      },
      fontSize: {
        "demo-sm":  ["0.875rem", { lineHeight: "1.5" }],
        "demo-base":["1rem",     { lineHeight: "1.6" }],
        "demo-lg":  ["1.125rem", { lineHeight: "1.6" }],
        "demo-xl":  ["1.25rem",  { lineHeight: "1.5" }],
        "demo-2xl": ["1.5rem",   { lineHeight: "1.4" }],
        "demo-3xl": ["1.875rem", { lineHeight: "1.3" }],
      },
    },
  },
  plugins: [],
};

export default config;

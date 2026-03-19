import { useEffect, useState } from "react";
import { useThemeStore } from "../state/themeStore";

type Theme = "light" | "dark";

function getInitialTheme(): Theme {
  try {
    const stored = localStorage.getItem("demo-theme") as Theme | null;
    if (stored === "light" || stored === "dark") return stored;
  } catch {
    // localStorage unavailable
  }
  return "light";
}

function applyTheme(theme: Theme) {
  if (theme === "dark") {
    document.documentElement.classList.add("dark");
  } else {
    document.documentElement.classList.remove("dark");
  }
  try {
    localStorage.setItem("demo-theme", theme);
  } catch {
    // ignore
  }
}

// Apply theme synchronously before first paint to avoid flash.
// Called once at module load time.
applyTheme(getInitialTheme());

export default function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(getInitialTheme);
  const setStoreTheme = useThemeStore((s) => s.setTheme);

  useEffect(() => {
    applyTheme(theme);
    setStoreTheme(theme);
  }, [theme, setStoreTheme]);

  function toggle() {
    setTheme((t) => (t === "dark" ? "light" : "dark"));
  }

  const isDark = theme === "dark";

  return (
    <button
      onClick={toggle}
      title={isDark ? "Switch to light theme" : "Switch to dark theme"}
      className={[
        "flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-demo-sm",
        "font-medium transition-colors duration-150",
        "border-demo-border bg-demo-surface text-demo-text-muted",
        "hover:border-demo-muted hover:text-demo-text",
      ].join(" ")}
    >
      <span className="text-base leading-none">{isDark ? "☀" : "◑"}</span>
      <span className="hidden sm:inline">{isDark ? "Light" : "Dark"}</span>
    </button>
  );
}

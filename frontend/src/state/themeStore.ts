import { create } from "zustand";

export type Theme = "light" | "dark";

interface ThemeState {
  theme: Theme;
  setTheme: (theme: Theme) => void;
  isDark: boolean;
}

function getInitialThemeState(): Pick<ThemeState, "theme" | "isDark"> {
  if (typeof document === "undefined") return { theme: "light", isDark: false };
  const isDark = document.documentElement.classList.contains("dark");
  return { theme: isDark ? "dark" : "light", isDark };
}

export const useThemeStore = create<ThemeState>((set) => ({
  ...getInitialThemeState(),
  setTheme: (theme) => set({ theme, isDark: theme === "dark" }),
}));

// Dual-theme hook (V4.2 final visual polish): light "Climate Light" default
// with the operator-specified palette, dark mode retained as an explicit
// switch. Persisted in localStorage; html[data-theme] drives the CSS token
// sets and the map basemap. 浅色为默认，深色为可切换主题；html[data-theme]
// 驱动 CSS 变量与地图底图。
import { useEffect, useState } from "react";

const STORAGE_KEY = "heatsafe-theme";
export type Theme = "light" | "dark";

function initialTheme(): Theme {
  if (typeof window === "undefined") return "light";
  return window.localStorage.getItem(STORAGE_KEY) === "dark" ? "dark" : "light";
}

export function useTheme() {
  const [theme, setTheme] = useState<Theme>(initialTheme);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem(STORAGE_KEY, theme);
  }, [theme]);
  const toggle = () => setTheme((t) => (t === "light" ? "dark" : "light"));
  return { theme, toggle };
}

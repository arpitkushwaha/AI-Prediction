import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        primary:   "#DD614C",
        secondary: "#DAA144",
        success:   "#16A34A",
        warning:   "#D97706",
        danger:    "#DC2626",
        surface:   "#FFFFFF",
        "surface-2": "#F9FAFB",
        text:      "#111827",
        muted:     "#6B7280",
        border:    "#111827",
        // keep compat aliases
        accent:    "#DD614C",
        bg:        "#FFFFFF",
        info:      "#2563EB",
      },
      fontFamily: {
        sans:    ["Darker Grotesque", "system-ui", "sans-serif"],
        display: ["Darker Grotesque", "system-ui", "sans-serif"],
        mono:    ["JetBrains Mono", "monospace"],
      },
      fontSize: {
        "display-xl": ["5rem",   { lineHeight: "1", fontWeight: "900" }],
        "display-lg": ["3.5rem", { lineHeight: "1.05", fontWeight: "900" }],
        "display-md": ["2.5rem", { lineHeight: "1.1", fontWeight: "800" }],
      },
      boxShadow: {
        brut:    "4px 4px 0px #111827",
        "brut-sm": "2px 2px 0px #111827",
        "brut-lg": "6px 6px 0px #111827",
        none:    "none",
      },
      borderRadius: {
        DEFAULT: "0px",
        sm: "4px",
        md: "4px",
        lg: "4px",
        xl: "4px",
        "2xl": "4px",
        full: "9999px",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4,0,0.6,1) infinite",
      },
    },
  },
  plugins: [],
};

export default config;

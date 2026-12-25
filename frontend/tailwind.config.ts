import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      colors: {
        obsidian: {
          950: "#080B10",
          900: "#0D1119",
          850: "#111723",
          800: "#171F2E",
          700: "#222D42",
        },
        hextech: {
          gold: "#D6B26E",
          goldSoft: "#E6CD9A",
          cyan: "#38BDF8",
        },
        debt: {
          crimson: "#F43F5E",
          deep: "#9F1239",
          amber: "#F59E0B",
        },
      },
      boxShadow: {
        "crimson-glow": "0 0 0 1px rgba(244, 63, 94, 0.28), 0 8px 30px -12px rgba(244, 63, 94, 0.35)",
        "panel": "0 1px 0 0 rgba(255, 255, 255, 0.04) inset, 0 12px 32px -16px rgba(0, 0, 0, 0.7)",
      },
    },
  },
  plugins: [],
} satisfies Config;

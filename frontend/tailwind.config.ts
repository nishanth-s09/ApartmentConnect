import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        "deep-teal": "#183B38",
        "warm-ivory": "#F7F7F2",
        sage: "#A9BDAA",
        "soft-grey": "#E8EAE5",
        charcoal: "#263238",
        muted: "#526066",
        lavender: "#A7A1C8",
        "ai-tint": "#F0EEF8",
        "ai-ink": "#463F6E",
        "status-success-bg": "#E6F1EA",
        "status-success-fg": "#1F5C3A",
        "status-warning-bg": "#F9F0DC",
        "status-warning-fg": "#7A4F08",
        "status-danger-bg": "#F9E4E4",
        "status-danger-fg": "#8A2626",
        "status-info-bg": "#E6EDF2",
        "status-info-fg": "#244C66",
      },
      fontFamily: {
        display: ["Manrope", "system-ui", "sans-serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      fontSize: {
        sm: ["14px", { lineHeight: "1.5" }],
        base: ["16px", { lineHeight: "1.6" }],
        lg: ["20px", { lineHeight: "1.4" }],
        xl: ["24px", { lineHeight: "1.3" }],
        "2xl": ["32px", { lineHeight: "1.2" }],
        hero: ["48px", { lineHeight: "1.1" }],
      },
      borderRadius: {
        control: "10px",
        card: "16px",
      },
      boxShadow: {
        soft: "0 8px 24px -8px rgba(24, 59, 56, 0.08), 0 1px 2px rgba(24, 59, 56, 0.04)",
      },
    },
  },
  plugins: [],
} satisfies Config;

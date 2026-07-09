import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        accent: {
          DEFAULT: "#4274D9",
          50: "#EBF0FC",
          100: "#D4E2F8",
          200: "#B5CFF0",
          300: "#95CCDD",
          400: "#6A9DE0",
          500: "#4274D9",
          600: "#3560C0",
          700: "#293681",
          800: "#1E2A6B",
          900: "#141E55",
        },
        ocean: {
          DEFAULT: "#D0E7E6",
          light: "#E8F4F3",
          dark: "#B0D5D4",
        },
        surface: {
          DEFAULT: "#FFFFFF",
          dark: "#0F0F0F",
          card: "#F8F8F8",
          "card-dark": "#1A1A1A",
        },
      },
      borderRadius: {
        "2xl": "16px",
        "3xl": "20px",
      },
      fontFamily: {
        sans: [
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
      },
      animation: {
        "fade-in": "fadeIn 0.3s ease-out",
        "slide-up": "slideUp 0.3s ease-out",
        "slide-in-left": "slideInLeft 0.25s ease-out",
        "pulse-soft": "pulseSoft 2s ease-in-out infinite",
        "bounce-in": "bounceIn 0.4s ease-out",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(12px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        slideInLeft: {
          "0%": { opacity: "0", transform: "translateX(-16px)" },
          "100%": { opacity: "1", transform: "translateX(0)" },
        },
        pulseSoft: {
          "0%, 100%": { opacity: "1" },
          "50%": { opacity: "0.6" },
        },
        bounceIn: {
          "0%": { opacity: "0", transform: "scale(0.92)" },
          "50%": { transform: "scale(1.02)" },
          "100%": { opacity: "1", transform: "scale(1)" },
        },
      },
    },
  },
  plugins: [],
};
export default config;

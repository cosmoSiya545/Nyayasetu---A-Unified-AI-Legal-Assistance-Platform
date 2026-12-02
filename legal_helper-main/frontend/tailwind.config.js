/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        serif: ["Fraunces", "ui-serif", "Georgia", "serif"],
      },
      colors: {
        ink: {
          DEFAULT: "#0E1B33",
          900: "#0A1428",
          800: "#0E1B33",
          700: "#152548",
          600: "#1D315E",
        },
        brand: {
          50: "#EEF2FB",
          100: "#DBE3F7",
          200: "#BAC9EE",
          300: "#8FA6E0",
          400: "#5C79CE",
          500: "#3457C5",
          600: "#2947A9",
          700: "#213A8C",
          800: "#1B2F70",
          900: "#162757",
        },
        brass: {
          50: "#FBF6EA",
          100: "#F3E7C8",
          200: "#EAD6A0",
          300: "#DFC079",
          400: "#D2A24A",
          500: "#C08A2D",
          600: "#A9761F",
          700: "#875D18",
        },
        parchment: "#FAF7F0",
      },
      boxShadow: {
        card: "0 1px 2px rgba(16, 27, 51, 0.04), 0 8px 24px rgba(16, 27, 51, 0.06)",
        soft: "0 1px 3px rgba(16, 27, 51, 0.06)",
      },
      borderRadius: {
        xl2: "1rem",
      },
    },
  },
  plugins: [],
};

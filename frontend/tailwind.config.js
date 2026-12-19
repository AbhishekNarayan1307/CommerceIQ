
/** @type {import('tailwindcss').Config} */

export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}"
  ],

  theme: {
    extend: {
      colors: {
        obsidian: {
          DEFAULT: "#0D0E10",
          sidebar: "#151619",
          card: "#202124",
          elevated: "#292B30",
          border: "#34363B"
        },

        platinum: {
          DEFAULT: "#BFC2C7",
          light: "#E2E4E8",
          muted: "#A1A1AA"
        },

        status: {
          success: "#34D399",
          warning: "#FBBF24",
          danger: "#F87171"
        }
      },

      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "sans-serif"
        ]
      },

      boxShadow: {
        panel: "0 4px 24px rgba(0, 0, 0, 0.20)"
      }
    }
  },

  plugins: []
};

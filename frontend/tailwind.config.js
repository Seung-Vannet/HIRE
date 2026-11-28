/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          DEFAULT: "#1F3A5F",
          light: "#2C4F7C",
          dark: "#142640",
          50: "#F0F4F8",
          100: "#D9E3ED",
        },
        teal: {
          DEFAULT: "#2A9D8F",
          light: "#E6F6F4",
          dark: "#217C71",
        },
        canvas: "#F1F3F5",
        accent: {
          DEFAULT: "#F4A261",
          light: "#FCE8D8",
          dark: "#E3863D",
        },
        coral: {
          DEFAULT: "#E76F51",
          light: "#FCEEEA",
          dark: "#CC5437",
        },
      },
    },
  },
  plugins: [],
}

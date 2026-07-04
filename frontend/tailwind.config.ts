import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bull: "#10b981",
        bear: "#f43f5e",
        neutral: "#94a3b8",
      },
    },
  },
  plugins: [],
};

export default config;

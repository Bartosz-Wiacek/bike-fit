import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17211b",
        paper: "#f6f1e8",
        moss: "#425b3b",
        clay: "#924927"
      }
    }
  },
  plugins: []
};

export default config;

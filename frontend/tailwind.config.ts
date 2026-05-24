import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#17211b",
        paper: "#f6f1e8",
        moss: "#62765a",
        clay: "#b66a45"
      }
    }
  },
  plugins: []
};

export default config;

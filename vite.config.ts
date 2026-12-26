import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";
import { execSync } from "child_process";
import { artList } from "./build/artList";

// Shown at the bottom of Settings (utils/buildInfo.ts). Netlify provides the
// commit as COMMIT_REF; a local build asks git; neither is required.
function buildInfo(): { commit: string; date: string } {
  let commit = (process.env.COMMIT_REF ?? "").slice(0, 7);
  if (!commit) {
    try {
      commit = execSync("git rev-parse --short=7 HEAD", { stdio: ["ignore", "pipe", "ignore"] })
        .toString()
        .trim();
    } catch {
      commit = "";
    }
  }
  const date = new Date().toLocaleDateString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
  return { commit, date };
}

export default defineConfig({
  plugins: [react(), artList(path.resolve(__dirname, "public"))],
  // Relative base so built asset URLs work whether the site is served from the
  // domain root or a subpath (avoids the common blank-page-after-deploy issue).
  base: "./",
  define: { __BUILD_INFO__: JSON.stringify(buildInfo()) },
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  // `host: true` binds to 0.0.0.0 so other devices on your LAN (e.g. your phone
  // on the same WiFi) can load the dev server at http://<your-PC-IP>:5173 — handy
  // for testing touch/mobile behavior without deploying. Dev-only; unused by build.
  // The art tools write thousands of working files under tools/; nothing the game
  // loads lives there, and watching them can bring the dev server to a crawl.
  server: { port: 5173, open: true, host: true, watch: { ignored: ["**/tools/**"] } },
});

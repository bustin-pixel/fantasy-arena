// ============================================================================
// Every picture the game can ask for, with its size: what the first-boot
// loading screen (src/boot) fetches. Written to art.json by the build, answered
// on the fly by the dev server.
//
// The version is a hash of the pictures themselves, so a deploy that only
// changes code never brings the loading screen back.
// ============================================================================

import { createHash } from "crypto";
import fs from "fs";
import path from "path";
import type { Plugin } from "vite";
import type { ArtList } from "../src/boot/plan";

const UNITS = "sprites/pixel/";
/** The rest, but for the units' sheets. */
const FOLDERS = ["sprites/keep", "sprites/shop", "sprites/shop/counter", "sprites/forge/smithy", "sprites/chests", "arenas/signs", "arenas/fx", "arenas"];

const sizeOf = (file: string) => fs.statSync(file).size;

function readArt(root: string): ArtList {
  const list: ArtList = { folders: {}, units: {} };
  for (const dir of FOLDERS) {
    const files: Record<string, number> = (list.folders[`${dir}/`] = {});
    for (const f of fs.readdirSync(path.join(root, dir), { withFileTypes: true })) if (f.isFile()) files[f.name] = sizeOf(path.join(root, dir, f.name));
  }
  const manifest = path.join(root, UNITS, "manifest.json");
  list.folders[UNITS] = { "manifest.json": sizeOf(manifest) };
  // Only the sheets the game knows of: older drawings lie beside them.
  const sheets = (v: unknown): string[] =>
    typeof v === "string" ? (v.endsWith(".png") ? [v] : []) : v && typeof v === "object" ? Object.values(v).flatMap(sheets) : [];
  for (const [id, unit] of Object.entries(JSON.parse(fs.readFileSync(manifest, "utf8")))) {
    // Letter for letter the address assets/imageSprites asks for, stamp and all:
    // to the browser's cache any other is another file.
    const { version } = unit as { version?: number };
    const stamp = version ? `?v=${version}` : "";
    list.units[id] = Object.fromEntries(sheets(unit).map((name) => [name + stamp, sizeOf(path.join(root, UNITS, name))]));
  }
  return list;
}

function versionOf(root: string, { folders, units }: ArtList, thorough: boolean): string {
  const h = createHash("sha256");
  const add = (dir: string, files: Record<string, number>) => {
    for (const name of Object.keys(files)) {
      const at = path.join(root, dir, name.split("?")[0]);
      h.update(dir + name);
      h.update(thorough ? fs.readFileSync(at) : String(fs.statSync(at).mtimeMs));
    }
  };
  for (const [dir, files] of Object.entries(folders)) add(dir, files);
  for (const files of Object.values(units)) add(UNITS, files);
  return h.digest("hex").slice(0, 12);
}

export function artList(root: string): Plugin {
  return {
    name: "art-list",
    config: (_config, { command }) => ({
      define: { __ART_VERSION__: JSON.stringify(versionOf(root, readArt(root), command === "build")) },
    }),
    configureServer(server) {
      server.middlewares.use("/art.json", (_req, res) => {
        res.setHeader("Content-Type", "application/json");
        res.end(JSON.stringify(readArt(root)));
      });
    },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "art.json", source: JSON.stringify(readArt(root)) });
    },
  };
}

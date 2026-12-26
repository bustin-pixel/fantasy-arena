// ============================================================================
// Every picture file the game can ask for, with its size: what the loading
// screen (src/boot) fetches. Written to art.json by the build, answered on the
// fly by the dev server; and so are the packs (./packs) most pictures come in.
//
// The version is a hash of the pictures themselves, so a deploy that only
// changes code never brings the long loading back.
// ============================================================================

import { createHash } from "crypto";
import fs from "fs";
import path from "path";
import type { Plugin } from "vite";
import type { ArtList } from "../src/boot/plan";
import { packBytes, packSize, packsOf } from "./packs";

const UNITS = "sprites/pixel/";
/** Pictures that are files of their own. */
const FOLDERS = ["sprites/keep", "sprites/shop", "sprites/shop/counter", "sprites/forge/smithy", "sprites/chests", "arenas/signs", "arenas"];

const filesIn = (root: string, dir: string) =>
  fs.readdirSync(path.join(root, dir), { withFileTypes: true }).filter((f) => f.isFile()).map((f) => f.name);

function readArt(root: string, version: string): ArtList {
  const list: ArtList = { folders: {}, units: {} };
  const sizeOf = (file: string) => fs.statSync(path.join(root, file)).size;
  for (const dir of FOLDERS) list.folders[`${dir}/`] = Object.fromEntries(filesIn(root, dir).map((f) => [f, sizeOf(`${dir}/${f}`)]));
  list.folders[UNITS] = { "manifest.json": sizeOf(`${UNITS}manifest.json`) };
  // Letter for letter the addresses the game asks for, stamp and all: to the
  // browser's cache any other is another file.
  for (const pack of packsOf(root, version)) {
    const cut = pack.path.lastIndexOf("/") + 1;
    const into = pack.unit ? (list.units[pack.unit] = {}) : list.folders[pack.path.slice(0, cut)];
    (into as Record<string, number>)[pack.path.slice(cut) + pack.stamp] = packSize(root, pack);
  }
  return list;
}

function versionOf(root: string, thorough: boolean): string {
  const h = createHash("sha256");
  const add = (file: string) => {
    const at = path.join(root, file);
    h.update(file);
    h.update(thorough ? fs.readFileSync(at) : String(fs.statSync(at).mtimeMs));
  };
  for (const dir of FOLDERS) filesIn(root, dir).forEach((f) => add(`${dir}/${f}`));
  add(`${UNITS}manifest.json`);
  for (const pack of packsOf(root, "")) pack.files.forEach((f) => add(f.from));
  return h.digest("hex").slice(0, 12);
}

export function artList(root: string): Plugin {
  let version = "";
  let out = "";
  return {
    name: "art-list",
    config: (_config, { command }) => {
      version = versionOf(root, command === "build");
      return { define: { __ART_VERSION__: JSON.stringify(version) } };
    },
    configResolved(config) {
      out = config.command === "build" ? path.resolve(config.root, config.build.outDir) : "";
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const asked = decodeURIComponent((req.url ?? "").split("?")[0]).slice(1);
        if (asked === "art.json") {
          res.setHeader("Content-Type", "application/json");
          return res.end(JSON.stringify(readArt(root, version)));
        }
        const pack = asked.endsWith(".pack") && packsOf(root, version).find((p) => p.path === asked);
        if (!pack) return next();
        res.setHeader("Content-Type", "application/octet-stream");
        // A picture may be drawn anew at any moment here.
        res.setHeader("Cache-Control", "no-cache");
        res.end(packBytes(root, pack));
      });
    },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "art.json", source: JSON.stringify(readArt(root, version)) });
      for (const pack of packsOf(root, version)) this.emitFile({ type: "asset", fileName: pack.path, source: packBytes(root, pack) });
    },
    // Vite copies public/ as it is: what went into a pack is there twice. Only
    // the copies go.
    closeBundle() {
      if (!out || out === path.resolve(root)) return;
      const dirs = new Set<string>();
      for (const { files } of packsOf(root, version)) {
        for (const { from } of files) {
          fs.rmSync(path.join(out, from), { force: true });
          dirs.add(path.dirname(path.join(out, from)));
        }
      }
      for (const dir of dirs) if (fs.existsSync(dir) && !fs.readdirSync(dir).length) fs.rmdirSync(dir);
    },
  };
}

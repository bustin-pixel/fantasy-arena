import { expect, it } from "vitest";

type Strip = { file: string; frames: number };
type Row = { cell?: number; idle?: Record<string, Strip>; attack?: Record<string, Strip> };
type Picture = { w: number; h: number; px: Uint8Array };

// Whoever strikes rarely stands between two blows (engine/Swing), so an attack has to begin
// in the very picture its owner stands in. Its last one may still be on the way back there.
it("every attack begins in the picture its owner stands in", async () => {
  const { readFileSync } = await import("node:fs" as string);
  const { read } = (await import("../../../tools/blender-sprites/check/squeeze.cjs" as string)).default as { read: (b: unknown) => Picture };
  const all = JSON.parse(readFileSync("public/sprites/pixel/manifest.json", "utf8")) as Record<string, Row>;
  const off: string[] = [];
  let looked = 0;
  for (const [id, row] of Object.entries(all)) {
    // (The Archer's falcon never stands: it folds its wings out of a glide, engine/FalconFx.)
    if (id === "falcon") continue;
    const cell = row.cell ?? 80;
    for (const [dir, attack] of Object.entries(row.attack ?? {})) {
      const idle = row.idle?.[dir];
      if (!idle) continue;
      const [a, b] = [idle, attack].map((s) => read(readFileSync(`public/sprites/pixel/${s.file}`)));
      const other = (at: number): number => {
        let [n, body] = [0, 0];
        for (let y = 0; y < cell; y++)
          for (let x = 0; x < cell; x++) {
            const [i, j] = [(y * a.w + x) * 4, (y * b.w + at * cell + x) * 4];
            const [p, q] = [a.px[i + 3] > 60, b.px[j + 3] > 60];
            if (p) body++;
            if (p !== q || (p && Math.abs(a.px[i] - b.px[j]) + Math.abs(a.px[i + 1] - b.px[j + 1]) + Math.abs(a.px[i + 2] - b.px[j + 2]) > 60)) n++;
          }
        return n / Math.max(1, body);
      };
      looked++;
      const [first, last] = [other(0), other(attack.frames - 1)];
      if (first > 0.1 || last > 0.35) off.push(`${id} ${dir}: first ${Math.round(first * 100)}%, last ${Math.round(last * 100)}%`);
    }
  }
  expect(looked).toBeGreaterThan(500);
  expect(off).toEqual([]);
});

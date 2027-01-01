// Music for the last fight: the throne room before it (k0), three pieces for the Fallen King, three for the Chained Giant.
// The user picked k2 for the King (2026-12-31). Played by tools/music/make.html, which writes the sound files the game
// ships (public/music): worked out live they would be far too much for a phone. All are made of the same tune (KING below): a proud leap up, then a fall step by step. Sines, triangles and
// soft voices only: no square leads, and nothing below 110 Hz but sines.
(() => {
  let ctx, noise, waves, off = null, began = 0, notes = null;
  const later = (f) => (t, ...a) => { if (!notes) return f(t, ...a); const b = began; notes.push({ t, began: b, go: () => f(t, ...a) }); };
  const hz = (m) => 440 * 2 ** ((m - 69) / 12);

  // ---- the game's own voices (src/audio/music.ts) -----------------------------------------------------------------
  function tone(t, midi, dur, type, vol, out, slideTo) {
    const o = ctx.createOscillator(); o.type = type; o.frequency.setValueAtTime(hz(midi), t);
    if (slideTo !== undefined) o.frequency.exponentialRampToValueAtTime(hz(slideTo), t + dur);
    const g = ctx.createGain(); g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur); o.connect(g); g.connect(out); o.start(t); o.stop(t + dur + 0.05);
  }
  function noiseHit(t, dur, vol, out, fType, fFreq, ramp = false, q = 1) {
    const s = ctx.createBufferSource(); s.buffer = noise; s.loop = true;
    const f = ctx.createBiquadFilter(); f.type = fType; f.frequency.value = fFreq; f.Q.value = q;
    const g = ctx.createGain();
    if (ramp) { g.gain.setValueAtTime(0.0015, t); g.gain.exponentialRampToValueAtTime(vol, t + dur * 0.9); g.gain.exponentialRampToValueAtTime(0.0001, t + dur); }
    else { g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur); }
    s.connect(f); f.connect(g); g.connect(out); s.start(t, ((t - began) * 7.31) % 1); // (the same breath every time round, or the loop would not close)
    s.stop(t + dur + 0.02);
  }

  // ---- new ones ---------------------------------------------------------------------------------------------------
  const env = (g, t, a, hold, r, vol) => {
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + a);
    g.gain.setValueAtTime(vol, t + Math.max(a, hold)); g.gain.linearRampToValueAtTime(0.0001, t + Math.max(a, hold) + r);
    return t + Math.max(a, hold) + r + 0.05;
  };
  const osc = (wave, f, cents, t, end, to) => {
    const o = ctx.createOscillator(); if (typeof wave === "string") o.type = wave; else o.setPeriodicWave(wave);
    o.frequency.value = f; o.detune.value = cents; o.connect(to); o.start(t); o.stop(end); return o;
  };
  /** A horn: two soft voices a hair apart, a filter that opens as it is blown. */
  function horn(t, m, d, vol, out, bright = 1) {
    if (off === "lead") return;
    const g = ctx.createGain(), f = ctx.createBiquadFilter(), h = hz(m); f.type = "lowpass"; f.Q.value = 0.4;
    f.frequency.setValueAtTime(h * 1.6, t); f.frequency.linearRampToValueAtTime(h * (3.2 + 2.2 * bright), t + 0.09); f.frequency.linearRampToValueAtTime(h * (2.4 + bright), t + 0.35);
    const end = env(g, t, 0.045, d * 0.9, 0.16, vol); f.connect(g); g.connect(out);
    osc(waves.horn, h, -4, t, end, f); osc(waves.horn, h, 5, t, end, f);
  }
  /** People singing: three voices through the shape of a mouth. `shout` for a short hard call. */
  const MOUTH = { ah: [[720, 1, 4], [1180, 0.55, 6], [2700, 0.16, 8]], oh: [[430, 1, 4], [820, 0.4, 6], [2600, 0.06, 8]] };
  function choir(t, m, d, vol, out, mouth = "ah", shout = false) {
    if (off && (off === "lead") === (mouth === "ah")) return;
    const g = ctx.createGain(), h = hz(m), end = env(g, t, shout ? 0.03 : Math.min(0.22, d * 0.3), shout ? d * 0.5 : d * 0.92, shout ? 0.2 : 0.35, vol); g.connect(out);
    const into = ctx.createGain(); into.gain.value = 0.5;
    const body = ctx.createBiquadFilter(); body.type = "lowpass"; body.frequency.value = h * 1.7; const bg = ctx.createGain(); bg.gain.value = 0.55; into.connect(body); body.connect(bg); bg.connect(g);
    for (const [f, v, q] of MOUTH[mouth]) { const b = ctx.createBiquadFilter(); b.type = "bandpass"; b.frequency.value = f; b.Q.value = q; const bv = ctx.createGain(); bv.gain.value = v * 1.5; into.connect(b); b.connect(bv); bv.connect(g); }
    const shake = ctx.createOscillator(), deep = ctx.createGain(); shake.frequency.value = 4.9 + (m % 5) * 0.13; deep.gain.setValueAtTime(0, t); deep.gain.linearRampToValueAtTime(7, t + Math.min(0.6, d)); shake.connect(deep); shake.start(t); shake.stop(end);
    for (const c of [-9, 1, 8]) deep.connect(osc(waves.voice, h, c, t, end, into).detune);
  }
  /** A church bell. */
  function bell(t, m, vol, out, long = 1) {
    for (const [r, v, d] of [[0.5, 0.35, 5], [1, 0.8, 3.6], [1.19, 0.4, 2.6], [1.5, 0.25, 2], [2, 0.5, 1.9], [2.68, 0.16, 1], [3.01, 0.12, 0.7]]) tone(t, m + 12 * Math.log2(r), d * long, "sine", vol * v, out);
    noiseHit(t, 0.03, vol * 0.5, out, "bandpass", 2600);
  }
  /** Short hard bow strokes. */
  function bow(t, m, d, vol, out) {
    const g = ctx.createGain(), f = ctx.createBiquadFilter(), h = hz(m); f.type = "lowpass"; f.Q.value = 0.5;
    f.frequency.setValueAtTime(Math.min(3400, h * 9), t); f.frequency.exponentialRampToValueAtTime(h * 2.2, t + d);
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + 0.012); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    f.connect(g); g.connect(out); osc(waves.bow, h, -5, t, t + d + 0.03, f); osc(waves.bow, h, 6, t, t + d + 0.03, f);
  }
  /** A bed of strings. */
  function strings(t, m, d, vol, out, cut = 1300) {
    const g = ctx.createGain(), f = ctx.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = cut; const end = env(g, t, Math.min(0.3, d * 0.3), d * 0.9, 0.4, vol);
    f.connect(g); g.connect(out); for (const c of [-8, 7]) osc(waves.bow, hz(m), c, t, end, f);
  }
  function organ(t, m, d, vol, out) {
    const g = ctx.createGain(), end = env(g, t, 0.05, d * 0.95, 0.14, vol); g.connect(out);
    for (const [r, v] of [[1, 1], [2, 0.5], [3, 0.24], [4, 0.2], [6, 0.07], [8, 0.05]]) { const q = ctx.createGain(); q.gain.value = v; q.connect(g); osc("sine", hz(m) * r, r % 2 ? 2 : -2, t, end, q); }
  }
  /** Bass: sines only, with their own overtones so that a phone can play it too. */
  function bass(t, m, d, vol, out) {
    const g = ctx.createGain(), end = env(g, t, 0.02, d * 0.85, 0.12, vol); g.connect(out);
    for (const [r, v] of [[1, 1], [2, 0.45], [3, 0.16], [4, 0.07]]) { const q = ctx.createGain(); q.gain.value = v; q.connect(g); osc("sine", hz(m) * r, 0, t, end, q); }
  }
  /** A war drum as big as a cart; `big` lets it ring and fall deeper. */
  function drum(t, vol, out, big = 1) {
    for (const [a, b, v, d] of [[135 / big, 44 / big, 1, 0.42 * big], [260, 118, 0.38, 0.16]]) {
      const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(a, t); o.frequency.exponentialRampToValueAtTime(b, t + d * 0.45);
      g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol * v, t + 0.004); g.gain.exponentialRampToValueAtTime(0.0001, t + d); o.connect(g); g.connect(out); o.start(t); o.stop(t + d + 0.03);
    }
    noiseHit(t, 0.05, vol * 0.4, out, "lowpass", 900);
  }
  const snare = (t, vol, out) => { noiseHit(t, 0.11, vol, out, "bandpass", 1900, false, 0.7); tone(t, 55, 0.08, "triangle", vol * 0.6, out, 50); };
  const tom = (t, vol, out, m = 45) => { tone(t, m + 7, 0.24, "sine", vol, out, m - 3); noiseHit(t, 0.03, vol * 0.3, out, "lowpass", 1400); };
  const tick = (t, vol, out, f = 5200) => noiseHit(t, 0.03, vol, out, "highpass", f);
  const some = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  /** Iron links falling over each other. */
  function links(t, vol, out, n = 8, span = 0.4) {
    for (let i = 0; i < n; i++) { const at = t + span * (i / n) ** 1.3 + some(i + n) * 0.02, v = vol * (1 - 0.6 * (i / n)) * (0.6 + 0.4 * some(i * 3));
      noiseHit(at, 0.035, v, out, "highpass", 3000); tone(at, 88 + some(i * 7) * 15, 0.13, "sine", v * 0.55, out); tone(at, 79 + some(i * 5) * 9, 0.1, "sine", v * 0.35, out); }
  }
  const drag = (t, d, vol, out) => { noiseHit(t, d, vol, out, "bandpass", 2300, true, 1.6); for (let i = 0; i < 6; i++) tone(t + (d * i) / 6, 84 + some(i * 11) * 8, 0.07, "sine", vol * 0.5, out); };
  const clang = (t, vol, out) => { noiseHit(t, 0.09, vol, out, "highpass", 2800); for (const [m, v, d] of [[69, 0.5, 0.9], [76.4, 0.45, 0.7], [83.3, 0.35, 0.5], [90.7, 0.25, 0.35]]) tone(t, m, d, "sine", vol * v, out); };
  const wind = later((t, d, vol, out, f = 420) => { const s = ctx.createBufferSource(), b = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise; s.loop = true; b.type = "lowpass"; b.frequency.value = f; env(g, t, d * 0.1, d * 0.9, d * 0.1, vol); s.connect(b); b.connect(g); g.connect(out); s.start(t); s.stop(t + d + 0.1); });

  tone = later(tone); noiseHit = later(noiseHit); horn = later(horn); choir = later(choir); bow = later(bow); strings = later(strings); organ = later(organ); bass = later(bass); drum = later(drum);

  // ---- the King's tune --------------------------------------------------------------------------------------------
  const KING = [
    [[0, 57, 3], [3, 59, 1], [4, 64, 8], [12, 63, 2], [14, 64, 2]], [[0, 60, 6], [6, 59, 2], [8, 57, 8]],
    [[0, 57, 3], [3, 60, 1], [4, 65, 8], [12, 64, 2], [14, 62, 2]], [[0, 59, 6], [6, 57, 2], [8, 56, 8]],
    [[0, 60, 3], [3, 62, 1], [4, 69, 8], [12, 67, 2], [14, 65, 2]], [[0, 64, 6], [6, 62, 2], [8, 60, 8]],
    [[0, 62, 4], [4, 65, 6], [10, 62, 2], [12, 58, 4]], [[0, 59, 4], [4, 64, 4], [8, 62, 2], [10, 59, 2], [12, 56, 4]],
  ];
  /** The chord under each bar of it: [bass, three voices]. */
  const Am = [45, [57, 60, 64]], F = [41, [53, 57, 60]], Dm = [38, [53, 57, 62]], E = [40, [52, 56, 59]], C = [36, [52, 55, 60]], Bb = [46, [53, 58, 62]];
  const UNDER = [Am, F, Dm, E, F, C, Bb, E];

  // ---- the pieces ----------------------------------------------------------------------------------------------------
  const TRACKS = {
    /** The band comes in, and there he sits. One blow and voices out of the floor; then a heart that beats too slowly, a bell,
     *  and a horn a long way off that still knows his tune. */
    k0: { name: "The Throne Below", bpm: 56, steps: 192, play(t0, { near, far }, st) {
      const at = (b, s = 0) => t0 + (b * 16 + s) * st;
      const heart = (b, v) => { drum(at(b), 0.3 * v, near, 1.2); drum(at(b, 2), 0.18 * v, near, 1.1); drum(at(b, 8), 0.26 * v, near, 1.2); drum(at(b, 10), 0.15 * v, near, 1.1); };
      wind(at(0), 192 * st, 0.05, far, 360);
      drum(at(0), 0.85, near, 1.7); drum(at(0, 1), 0.3, near, 1.4); bell(at(0), 45, 0.26, far, 1.5); noiseHit(at(0), 1.6, 0.07, far, "lowpass", 700);
      [[45, 52, 57, 60], [46, 53, 58, 62]].forEach((ch, b) => { for (const m of ch) { choir(at(b), m, 16 * st, 0.075 - b * 0.015, far, "oh"); strings(at(b), m + 12, 16 * st, 0.016, far, 1100); } bass(at(b), 45, 15 * st, 0.2, near); });
      drum(at(1), 0.5, near, 1.6); links(at(1, 8), 0.05, far, 10, 5 * st);
      for (let i = 0; i < 4; i++) { const b = 2 + i, [lo, ch] = UNDER[i]; heart(b, 1); bass(at(b), lo, 15 * st, 0.14, near); for (const m of ch) strings(at(b), m, 16 * st, 0.014, far, 900); for (const [s, m, d] of KING[i]) horn(at(b, s), m, d * st, 0.1, far, 0.5); if (i % 2 === 0) bell(at(b), 57, 0.13, far, 1.3); }
      // nobody breathes
      for (let i = 0; i < 2; i++) { const b = 6 + i; drum(at(b), 0.34, near, 1.5); bass(at(b), 45 + i, 15 * st, 0.13, near); choir(at(b), 69 + i, 16 * st, 0.05, far); choir(at(b), 64 + i, 16 * st, 0.035, far, "oh"); for (let s = 0; s < 16; s++) bow(at(b, s), 57 + i, st * 1.1, 0.012 + (i * 16 + s) * 0.0011, near); }
      drag(at(7, 8), 7 * st, 0.05, far);
      for (let i = 0; i < 4; i++) { const b = 8 + i, [lo, ch] = UNDER[4 + i]; heart(b, 1.25 + i * 0.15); bass(at(b), lo, 15 * st, 0.17, near); for (const m of ch) { strings(at(b), m, 16 * st, 0.018, far, 1200); choir(at(b), m, 16 * st, 0.026, far, "oh"); }
        for (const [s, m, d] of KING[4 + i]) { choir(at(b, s), m, d * st, 0.08 + i * 0.008, far); if (i > 1) horn(at(b, s), m - 12, d * st, 0.05, far, 0.6); } if (i % 2 === 0) bell(at(b), 57 - (i ? 0 : 4), 0.12, far, 1.3); }
      for (let i = 0; i < 12; i++) drum(at(11, 4 + i), 0.05 + i * 0.022, near); noiseHit(at(11, 4), 12 * st, 0.05, far, "highpass", 1700, true);
    } },

    /** A coronation march for nobody: dotted drums, horns with the tune, a choir under them. Then all falls silent but
     *  a bell and one voice; then everybody at once. */
    k1: { name: "The Hollow Crown", bpm: 76, steps: 320, play(t0, { near, far }, st) {
      const at = (b, s = 0) => t0 + (b * 16 + s) * st;
      const march = (b, v) => { drum(at(b), 0.5 * v, near); drum(at(b, 8), 0.42 * v, near); drum(at(b, 11), 0.2 * v, near); for (const [s, q] of [[4, 1], [6, 0.45], [7, 0.55], [12, 1], [14, 0.45], [15, 0.6]]) snare(at(b, s), 0.075 * q * v, near); };
      for (let i = 0; i < 8; i++) { const [lo, ch] = UNDER[i];
        march(i, 0.9); bass(at(i), lo, 7 * st, 0.2, near); bass(at(i, 8), lo, 4 * st, 0.17, near); bass(at(i, 12), lo + 7, 3 * st, 0.13, near);
        for (const m of ch) strings(at(i), m, 16 * st, 0.022, far);
        for (const [s, m, d] of KING[i]) horn(at(i, s), m, d * st, 0.13, far);
        if (i > 3) for (const m of ch) choir(at(i), m, 16 * st, 0.03, far, "oh");
      }
      bell(at(0), 57, 0.1, far); bell(at(4), 57, 0.08, far);
      for (let i = 0; i < 8; i++) snare(at(7, 8 + i), 0.02 + i * 0.008, near);
      // the empty hall
      wind(at(8), 64 * st, 0.05, far); bell(at(8), 57, 0.16, far, 1.3); bell(at(10), 53, 0.13, far, 1.3);
      for (let i = 0; i < 4; i++) { const b = 8 + i; for (const [s, m, d] of KING[i]) choir(at(b, s), m, d * st, 0.11, far, "ah"); bass(at(b), UNDER[i][0], 15 * st, 0.13, near); drum(at(b), 0.2, near); drum(at(b, 2), 0.12, near); }
      for (let i = 0; i < 12; i++) drum(at(11, 4 + i), 0.08 + i * 0.03, near);
      noiseHit(at(11, 4), 12 * st, 0.07, far, "highpass", 1800, true);
      // everybody
      for (let i = 0; i < 8; i++) { const b = 12 + i, [lo, ch] = UNDER[i];
        march(b, 1.15); drum(at(b, 14), 0.25, near);
        for (let s = 0; s < 16; s += 2) { bow(at(b, s), [lo + 12, ch[0], ch[1], ch[2], ch[1], ch[2], ch[0] + 12, ch[2]][s / 2], st * 1.9, 0.06, near); bass(at(b, s), lo, st * 1.7, s % 8 ? 0.12 : 0.2, near); }
        for (const m of ch) { strings(at(b), m + 12, 16 * st, 0.016, far, 1900); choir(at(b), m, 16 * st, 0.032, far, "oh"); }
        for (const [s, m, d] of KING[i]) { horn(at(b, s), m, d * st, 0.14, far, 1.5); choir(at(b, s), m + 12, d * st, 0.05, far); }
        if (i % 2 === 0) bell(at(b), 57 + (i === 4 ? -4 : 0), 0.12, far);
      }
      for (let i = 0; i < 8; i++) snare(at(19, 8 + i), 0.03 + i * 0.01, near);
    } },

    /** The usurper comes for you: bows sawing away without a breath, drums that lean forward (3+3+2), the tune thrown
     *  over them by the horns. */
    k2: { name: "No King But Me", bpm: 126, steps: 448, play(t0, { near, far }, st) {
      const at = (b, s = 0) => t0 + (b * 16 + s) * st;
      const LEAN = [0, 3, 6, 8, 11, 14];
      const saw = (b, lo, ch, v) => { const c = [lo + 12, lo + 12, ch[1], lo + 12, lo + 12, ch[2], lo + 12, ch[1]]; for (let s = 0; s < 16; s++) bow(at(b, s), c[s % 8], st * 1.25, (LEAN.includes(s) ? 0.1 : 0.052) * v, near); };
      const beat = (b, v) => { drum(at(b), 0.5 * v, near); drum(at(b, 6), 0.34 * v, near); drum(at(b, 11), 0.34 * v, near); for (const s of [4, 12]) snare(at(b, s), 0.1 * v, near); for (const s of [2, 10, 14]) tick(at(b, s), 0.02 * v, near); };
      const low = (b, lo, v) => { for (const s of LEAN) bass(at(b, s), lo, 2 * st, v, near); };
      const riff = [Am, Am, Bb, Am];
      riff.forEach(([lo, ch], b) => { saw(b, lo, ch, 0.9); beat(b, 0.9); low(b, lo, 0.17); for (const m of ch) horn(at(b), m, 3 * st, 0.05, far, 1.4); for (const m of ch) horn(at(b, 6), m, 2 * st, 0.045, far, 1.4); });
      for (let i = 0; i < 8; i++) { const b = 4 + i, [lo, ch] = UNDER[i]; saw(b, lo, ch, 0.8); beat(b, 1); low(b, lo, 0.17); for (const [s, m, d] of KING[i]) horn(at(b, s), m, d * st, 0.15, far, 1.3); for (const m of ch) strings(at(b), m, 16 * st, 0.018, far); }
      for (let i = 0; i < 6; i++) tom(at(11, 10 + i), 0.16, near, 50 - i * 2);
      // he draws breath: no drums, the bows creep up by half steps
      for (let i = 0; i < 4; i++) { const b = 12 + i; drum(at(b), 0.42, near, 1.3); bass(at(b), 45 + [0, 1, 3, -5][i], 15 * st, 0.16, near);
        for (let s = 0; s < 16; s++) bow(at(b, s), 57 + [0, 1, 3, 7][i] + (s % 4 === 3 ? 1 : 0), st * 1.1, 0.03 + (i * 16 + s) * 0.0009, near);
        for (const m of [[57, 60, 64], [58, 62, 65], [60, 64, 69], [59, 64, 68]][i]) choir(at(b), m, 16 * st, 0.028 + i * 0.009, far, "oh"); }
      for (let i = 0; i < 16; i++) drum(at(15, i), 0.07 + i * 0.022, near); noiseHit(at(14), 32 * st, 0.07, far, "highpass", 1700, true);
      for (let i = 0; i < 8; i++) { const b = 16 + i, [lo, ch] = UNDER[i]; saw(b, lo, ch, 0.95); beat(b, 1.15); drum(at(b, 14), 0.3, near); low(b, lo, 0.19);
        for (const [s, m, d] of KING[i]) { horn(at(b, s), m, d * st, 0.14, far, 1.6); horn(at(b, s), m + 12, d * st, 0.05, far, 1); choir(at(b, s), m + 12, d * st, 0.055, far); }
        for (const m of ch) choir(at(b), m, 16 * st, 0.026, far, "oh"); if (i % 4 === 0) bell(at(b), 57, 0.12, far); }
      riff.forEach(([lo, ch], i) => { const b = 24 + i; saw(b, lo, ch, 1); beat(b, 1.05); low(b, lo, 0.18); for (const s of [0, 3, 6]) for (const m of ch) choir(at(b, s), m, 2 * st, 0.05, far, "ah", true); });
      for (let i = 0; i < 8; i++) tom(at(27, 8 + i), 0.12 + i * 0.012, near, 52 - i * 2);
    } },

    /** A dance in an empty ballroom: three in a bar, an organ, a clock. The second time round the floor is on fire. */
    k3: { name: "The Last Dance", bpm: 144, steps: 480, play(t0, { near, far }, st) {
      const at = (b, s = 0) => t0 + (b * 12 + s) * st;
      const W = [[[0, 57, 8], [8, 59, 4]], [[0, 64, 12]], [[0, 63, 4], [4, 64, 4], [8, 60, 4]], [[0, 59, 4], [4, 57, 8]], [[0, 57, 8], [8, 60, 4]], [[0, 65, 12]], [[0, 64, 4], [4, 62, 4], [8, 60, 4]], [[0, 59, 8], [8, 56, 4]],
        [[0, 60, 8], [8, 62, 4]], [[0, 69, 12]], [[0, 67, 4], [4, 65, 4], [8, 64, 4]], [[0, 62, 4], [4, 60, 8]], [[0, 62, 8], [8, 65, 4]], [[0, 70, 12]], [[0, 68, 4], [4, 64, 4], [8, 62, 4]], [[0, 59, 8], [8, 56, 4]]];
      const H = [Am, Am, F, F, Dm, Dm, Dm, E, F, F, C, C, Bb, Bb, E, E];
      const pah = (b, ch, v, out) => { for (const s of [4, 8]) for (const m of ch) organ(at(b, s), m, 2.4 * st, v, out); };
      for (let b = 0; b < 16; b++) { const [lo, ch] = H[b]; bass(at(b), b % 2 && lo !== 40 ? lo + 7 - (lo > 44 ? 12 : 0) : lo, 5 * st, 0.2, near); pah(b, ch, 0.03, far); tick(at(b, 4), 0.022, near); tick(at(b, 8), 0.016, near); drum(at(b), b % 4 ? 0.16 : 0.28, near);
        for (const [s, m, d] of W[b]) { organ(at(b, s), m + 12, d * st, 0.04, far); tone(at(b, s), m + 24, d * st * 1.4, "sine", 0.03, far); horn(at(b, s), m, d * st, b > 7 ? 0.09 : 0.045, far, 0.5); } }
      // the music stops, the clock does not
      wind(at(16), 96 * st, 0.05, far); bell(at(16), 57, 0.16, far, 1.2); bell(at(20), 57, 0.16, far, 1.2);
      for (let i = 0; i < 8; i++) { const b = 16 + i; for (const s of [0, 4, 8]) tick(at(b, s), 0.03, far, 3800); drum(at(b), 0.16 + i * 0.03, near); const [m, n] = [[57, 64], [58, 65], [60, 67], [59, 68]][i >> 1]; choir(at(b), m, 12 * st, 0.05 + i * 0.007, far, "oh"); choir(at(b), n, 12 * st, 0.035 + i * 0.006, far, "oh"); bass(at(b), i > 5 ? 40 : 45, 11 * st, 0.12, near); }
      for (let i = 0; i < 12; i++) snare(at(23, i), 0.02 + i * 0.008, near); noiseHit(at(22), 24 * st, 0.07, far, "highpass", 1700, true);
      for (let i = 0; i < 16; i++) { const b = 24 + i, [lo, ch] = H[i]; drum(at(b), 0.52, near); drum(at(b, 10), 0.2, near); for (const s of [4, 8]) snare(at(b, s), 0.075, near); bass(at(b), lo, 5 * st, 0.22, near); bass(at(b, 6), lo + 7, 4 * st, 0.13, near); pah(b, ch, 0.03, far);
        const run = [ch[0], ch[1], ch[2], ch[0] + 12, ch[2], ch[1]]; for (let s = 0; s < 12; s++) bow(at(b, s), run[s % 6], st * 1.3, s % 4 ? 0.045 : 0.07, near);
        for (const [s, m, d] of W[i]) { horn(at(b, s), m, d * st, 0.13, far, 1.4); choir(at(b, s), m + 12, d * st, 0.055, far); organ(at(b, s), m + 12, d * st, 0.022, far); }
        if (i % 4 === 0) bell(at(b), 57, 0.11, far); }
    } },

    /** He climbs out with his chains still on: one step, one step, iron dragged between them. The tune at half the
     *  pace, as low as it goes, and a chain more on every line. */
    g1: { name: "Nine Chains", bpm: 66, steps: 256, play(t0, { near, far }, st) {
      const at = (b, s = 0) => t0 + (b * 16 + s) * st;
      wind(at(0), 256 * st, 0.03, far, 380);
      for (let b = 0; b < 16; b++) { const i = b >> 1, lo = UNDER[i][0], ch = i ? UNDER[i][1] : [57, 60, 69], grown = b / 15, v = 0.55 + 0.5 * grown;
        drum(at(b), 0.72 * v, near, 1.5); drum(at(b, 8), 0.58 * v, near, 1.5); drum(at(b, 14), 0.22 * v, near);
        drag(at(b, 2), 5 * st, 0.05 + 0.02 * grown, far); links(at(b, 8), 0.055 + 0.03 * grown, far, 7 + (b >> 1), 3 * st); if (b > 3) clang(at(b, 4), 0.05 + 0.03 * grown, far); if (b > 7) { clang(at(b, 12), 0.07, far); drum(at(b, 6), 0.3, near); } if (b > 11) for (const s of [2, 4, 10, 12]) tom(at(b, s), 0.16, near, 45);
        bass(at(b), lo, 7 * st, 0.16 + 0.07 * grown, near); bass(at(b, 8), lo, 7 * st, 0.13 + 0.06 * grown, near);
        for (const m of ch) { choir(at(b), m, 16 * st, 0.03 + 0.016 * grown, far, "oh"); if (b > 7) strings(at(b), m + 12, 16 * st, 0.018, far, 1500); }
        // the tune, twice as long
        for (const [s, m, d] of KING[i]) if (b % 2 === (s >= 8 ? 1 : 0)) { const a = at(i * 2, s * 2), L = d * 2 * st; horn(a, m, L, 0.08 + 0.06 * grown, far, 1); horn(a, m - 12, L, 0.08 + 0.05 * grown, far, 0.6); if (b > 3) choir(a, m, L, 0.03 + 0.05 * grown, far); if (b > 7) choir(a, m + 12, L, 0.035, far); }
        if (b > 11) for (let s = 0; s < 16; s += 2) bow(at(b, s), lo + 12 + (s % 4 ? 0 : 12), st * 1.8, 0.07, near);
      }
      bell(at(0), 45, 0.2, far, 1.4); bell(at(8), 45, 0.2, far, 1.4);
      for (let i = 0; i < 8; i++) drum(at(15, 8 + i), 0.16 + i * 0.045, near);
    } },

    /** The whole rift at once: drums without a pause, people shouting, the tune spread wide over all of it. */
    g2: { name: "Out of the Pit", bpm: 144, steps: 512, play(t0, { near, far }, st) {
      const at = (b, s = 0) => t0 + (b * 16 + s) * st;
      const pound = (b, v) => { for (const [s, q] of [[0, 1], [3, 0.5], [4, 0.6], [6, 0.7], [8, 0.95], [10, 0.5], [11, 0.55], [12, 0.7], [14, 0.75]]) drum(at(b, s), 0.46 * q * v, near, q > 0.9 ? 1.25 : 1); for (let s = 0; s < 16; s++) tom(at(b, s), (s % 4 ? 0.05 : 0.09) * v, near, 45 + (s % 3) * 3); for (const s of [4, 12]) { snare(at(b, s), 0.1 * v, near); } clang(at(b), 0.05 * v, far); };
      const growl = (b, lo, v, up = 1, down = -1) => { for (const [s, n, d] of [[0, 0, 3], [3, 0, 3], [6, up, 2], [8, 0, 3], [11, 0, 3], [14, down, 2]]) { bass(at(b, s), lo + n, d * st * 0.9, 0.2 * v, near); bow(at(b, s), lo + 12 + n, d * st, 0.1 * v, near); } };
      const shout = (b, ch, v, beats) => { for (const s of beats) for (const m of ch) { choir(at(b, s), m, 3 * st, 0.06 * v, far, "ah", true); horn(at(b, s), m, 2 * st, 0.04 * v, far, 1.6); } };
      const first = [Am, Am, Bb, Am, Am, Am, F, E];
      first.forEach(([lo, ch], b) => { pound(b, 0.95); growl(b, lo, 1); shout(b, ch, 1, b % 2 ? [0, 3, 6] : [0, 6]); });
      for (let b = 8; b < 24; b++) { const i = (b - 8) >> 1, lo = UNDER[i][0], ch = i ? UNDER[i][1] : [57, 60, 69], odd = b % 2; pound(b, 0.85); growl(b, lo, 0.7, 7, 0); for (const m of ch) { strings(at(b), m + 12, 16 * st, 0.018, far, 1900); choir(at(b), m, 16 * st, 0.022, far, "oh"); }
        for (const [s, m, d] of KING[i]) if (odd === (s >= 8 ? 1 : 0)) { const a = at(8 + i * 2, s * 2), L = d * 2 * st; horn(a, m, L, 0.15, far, 1.6); horn(a, m - 12, L, 0.08, far, 0.8); choir(a, m + 12, L, 0.07, far); }
        if (b % 4 === 0) bell(at(b), 57, 0.12, far); }
      // one breath, then it starts again
      for (let i = 0; i < 4; i++) { const b = 24 + i; drum(at(b), 0.7, near, 1.5); drum(at(b, 3), 0.3, near); links(at(b, 8), 0.07, far, 12, 6 * st); bass(at(b), 45, 14 * st, 0.2, near); for (const m of [45, 52, 57 + [0, 1, 3, 1][i]]) choir(at(b), m + 0, 16 * st, 0.06, far, "oh"); }
      for (let i = 0; i < 4; i++) { const b = 28 + i; for (let s = 0; s < 16; s += i < 2 ? 2 : 1) { drum(at(b, s), 0.14 + (i * 16 + s) * 0.005, near); bow(at(b, s), 57 + [0, 1, 3, 2][i], st * 1.2, 0.05 + i * 0.012, near); } bass(at(b), [45, 46, 48, 40][i], 15 * st, 0.18, near); for (const m of [[57, 60, 64], [58, 62, 65], [60, 64, 69], [59, 64, 68]][i]) choir(at(b), m, 16 * st, 0.035 + i * 0.012, far); }
      noiseHit(at(29), 48 * st, 0.08, far, "highpass", 1600, true);
    } },

    /** A mass for the man he was: the choir sings the tune, a bell strikes nine, and the drums bring the roof down. */
    g3: { name: "Requiem for a King", bpm: 66, steps: 240, play(t0, { near, far }, st) {
      const at = (b, s = 0) => t0 + (b * 12 + s) * st;
      const SUNG = [[[0, 57, 2], [2, 59, 1], [3, 64, 6], [9, 63, 2], [11, 64, 1]], [[0, 60, 5], [5, 59, 1], [6, 57, 6]], [[0, 57, 2], [2, 60, 1], [3, 65, 6], [9, 64, 2], [11, 62, 1]], [[0, 59, 5], [5, 57, 1], [6, 56, 6]],
        [[0, 60, 2], [2, 62, 1], [3, 69, 6], [9, 67, 2], [11, 65, 1]], [[0, 64, 5], [5, 62, 1], [6, 60, 6]], [[0, 62, 3], [3, 65, 5], [8, 62, 1], [9, 58, 3]], [[0, 59, 3], [3, 64, 3], [6, 62, 2], [8, 59, 1], [9, 56, 3]]];
      for (let i = 0; i < 8; i++) { const [lo, ch] = UNDER[i]; bass(at(i), lo, 11 * st, 0.2, near); for (const m of ch) organ(at(i), m, 12 * st, 0.02, far);
        const harp = [lo + 12, ch[0], ch[1], ch[2], ch[1], ch[0]]; for (let s = 0; s < 12; s++) tone(at(i, s), harp[s % 6] + (s > 5 ? 12 : 0), st * 2.4, "triangle", 0.03, far);
        for (const [s, m, d] of SUNG[i]) { choir(at(i, s), m + 12, d * st, 0.15, far); choir(at(i, s), m, d * st, 0.08, far, "oh"); }
        drum(at(i), 0.44, near, 1.4); drum(at(i, 6), 0.26, near, 1.2); if (i > 3) for (const s of [3, 9, 10, 11]) drum(at(i, s), 0.16, near); }
      for (let i = 0; i < 12; i++) drum(at(7, i), 0.08 + i * 0.03, near);
      for (let i = 0; i < 8; i++) { const b = 8 + i, [lo, ch] = UNDER[i];
        for (const [s, q] of [[0, 1], [2, 0.4], [3, 0.6], [5, 0.4], [6, 0.85], [8, 0.4], [9, 0.65], [10, 0.45], [11, 0.55]]) drum(at(b, s), 0.54 * q, near, q > 0.8 ? 1.4 : 1); snare(at(b, 3), 0.09, near); snare(at(b, 9), 0.1, near);
        for (const s of [0, 3, 6, 9]) bass(at(b, s), lo, 2.6 * st, 0.2, near); for (let s = 0; s < 12; s++) bow(at(b, s), [ch[0], ch[1], ch[2], ch[0] + 12, ch[2], ch[1]][s % 6], st * 1.3, s % 3 ? 0.05 : 0.08, near);
        for (const m of ch) { organ(at(b), m, 12 * st, 0.024, far); choir(at(b), m, 12 * st, 0.03, far, "oh"); }
        for (const [s, m, d] of SUNG[i]) { choir(at(b, s), m + 12, d * st, 0.095, far); horn(at(b, s), m, d * st, 0.14, far, 1.5); horn(at(b, s), m - 12, d * st, 0.06, far, 0.7); } }
      // and nine is struck
      [0, 2, 4, 6, 8, 10, 12, 14, 16].forEach((b) => bell(at(b), b > 15 ? 45 : 57, b > 15 ? 0.22 : 0.13, far, 1.2));
      for (let i = 0; i < 4; i++) { const b = 16 + i, ch = [Am, F, Bb, E][i]; wind(at(b), 12 * st, 0.03, far); for (const m of ch[1]) { choir(at(b), m, 12 * st, 0.05, far, "oh"); choir(at(b), m + 12, 12 * st, 0.022 + i * 0.012, far); } bass(at(b), ch[0], 11 * st, 0.17, near); drum(at(b), 0.34, near, 1.4); drum(at(b, 2), 0.18, near); }
      for (let i = 0; i < 9; i++) drum(at(19, 3 + i), 0.1 + i * 0.045, near); noiseHit(at(18), 24 * st, 0.07, far, "highpass", 1700, true);
    } },
  };

  // ---- the hall they are played in --------------------------------------------------------------------------------
  function open(c, dest) {
    ctx = c; let n = 1; const rnd = () => (n = (n * 48271) % 2147483647) / 2147483647 * 2 - 1;
    noise = c.createBuffer(1, c.sampleRate, c.sampleRate); const d = noise.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = rnd();
    const made = (amps) => c.createPeriodicWave(new Float32Array(amps.length + 1), new Float32Array([0, ...amps]));
    waves = { horn: made([1, 0.7, 0.45, 0.27, 0.16, 0.09, 0.05, 0.03]), voice: made(Array.from({ length: 22 }, (_, i) => 1 / (i + 1) ** 0.9)), bow: made(Array.from({ length: 16 }, (_, i) => (i % 3 === 2 ? 0.7 : 1) / (i + 1) ** 1.15)) };
    const L = Math.floor(c.sampleRate * 2.6), ir = c.createBuffer(2, L, c.sampleRate);
    for (let ch = 0; ch < 2; ch++) { const x = ir.getChannelData(ch); let y = 0; for (let i = 0; i < L; i++) { const s = i / c.sampleRate, k = 0.55 * Math.exp(-s * 1.1) + 0.08; y += k * (rnd() - y); x[i] = i < 0.018 * c.sampleRate ? 0 : y * Math.exp(-s * 2.5); } }
    const room = c.createConvolver(); room.buffer = ir; const high = c.createBiquadFilter(); high.type = "highpass"; high.frequency.value = 170; high.connect(room);
    const glue = c.createDynamicsCompressor(); glue.threshold.value = -12; glue.ratio.value = 2; glue.attack.value = 0.006; glue.release.value = 0.22; const level = c.createGain(); const pre = c.createGain(), mud = c.createBiquadFilter(), air = c.createBiquadFilter(); pre.gain.value = 0.5; mud.type = "peaking"; mud.frequency.value = 190; mud.Q.value = 0.8; mud.gain.value = -4.5; air.type = "highshelf"; air.frequency.value = 2200; air.gain.value = 6; pre.connect(mud); mud.connect(air); air.connect(glue); glue.connect(level); level.connect(dest); room.connect(pre);
    const bus = (dry, wet) => { const g = c.createGain(), a = c.createGain(), b = c.createGain(); a.gain.value = dry; b.gain.value = wet; g.connect(a); a.connect(pre); g.connect(b); b.connect(high); return g; };
    if (off === "rest") return { near: c.createGain(), far: bus(0.75, 0.5), level };
    return { near: bus(1, 0.1), far: bus(0.75, 0.5), level };
  }
  const length = (k) => (TRACKS[k].steps * 60) / TRACKS[k].bpm / 4;
  /** One loop (or `loops` of them) as samples. */
  async function render(k, loops = 1, tail = 3, rate = 44100, without = null) {
    off = without;
    const def = TRACKS[k], c = new OfflineAudioContext(2, Math.ceil((length(k) * loops + tail) * rate), rate), o = open(c, c.destination); o.level.gain.value = def.level ?? 1;
    // (Every note is only made shortly before it sounds: all of them at once would take for ever.)
    notes = []; for (let i = 0; i < loops; i++) { began = 0.05 + i * length(k); def.play(began, o, 60 / def.bpm / 4); }
    const all = notes.sort((a, b) => a.t - b.t); notes = null; let next = 0;
    const until = (s) => { ctx = c; for (; next < all.length && all[next].t < s; next++) { began = all[next].began; all[next].go(); } };
    until(2); for (let s = 1; s < length(k) * loops + tail - 0.1; s++) c.suspend((Math.floor((s * rate) / 128) * 128) / rate).then(() => { until(s + 2); c.resume(); });
    return c.startRendering();
  }
  window.BOSS_MUSIC = { TRACKS, render, length };
})();

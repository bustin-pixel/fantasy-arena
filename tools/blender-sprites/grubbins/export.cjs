// The Counter's art, from out/ into the game: public/sprites/shop/counter/. Run after items.sh, look1.sh and flip.sh.
//   room.png      195 x 170, the empty shop            flames.png  3 lamp phases side by side, only what differs from the room
//   grubbins.png  his 8 frames (116 x 94 each, drawn at 40,48): 0 rest 1 breath 2 blink 3 ear 4,5 tap 6,7 pleased
//   flip.png      the coin flip, 36 frames, 6 a row     goods.png  row 1: the 19 base items (items.py's order), row 2: the 6 packs
const fs = require("fs"), path = require("path"), K = require("../chests/sheet.cjs"), { enc, blank, put } = require("./png.cjs");
const f = n => path.join(__dirname, "out", n), OUT = path.join(__dirname, "../../../public/sprites/shop/counter"); fs.mkdirSync(OUT, { recursive: true });
const save = (n, m) => { const b = enc(m); fs.writeFileSync(path.join(OUT, n), b); console.log(n, m.w + "x" + m.h, Math.round(b.length / 102.4) / 10, "KB"); };
const room = K.decode(f("room1.png")), X0 = 40, Y0 = 48, W = 116, H = 94, LAST = 97; // past his ear tip (column 137) nothing may flicker
const only = (sheet, file, sx, sy) => { const a = K.decode(f(file)); for (let y = 0; y < H; y++) for (let x = 0; x <= LAST; x++) { const p = (y * W + x) * 4; if (a.data.readUInt32BE(p) !== room.data.readUInt32BE(((y + Y0) * room.w + x + X0) * 4)) a.data.copy(sheet.data, ((sy + y) * sheet.w + sx + x) * 4, p, p + 4); } };
save("room.png", room);
const gob = blank(W * 8, H); for (let i = 0; i < 8; i++) only(gob, `_r1f${i}.png`, i * W, 0); save("grubbins.png", gob);
const flip = blank(W * 6, H * 6); for (let i = 0; i < 36; i++) only(flip, `_flip${String(i).padStart(2, "0")}.png`, (i % 6) * W, (i / 6 | 0) * H); save("flip.png", flip);
const fl = blank(room.w * 3, room.h); for (let k = 0; k < 3; k++) { const a = K.decode(f(`_l1p${k + 1}.png`)); for (let y = 0; y < room.h; y++) for (let x = 0; x < room.w; x++) { const p = (y * room.w + x) * 4; if (a.data.readUInt32BE(p) !== room.data.readUInt32BE(p)) a.data.copy(fl.data, (y * fl.w + k * room.w + x) * 4, p, p + 4); } } save("flames.png", fl);
const items = K.decode(f("items.png")), g = K.decode(f("goods.png")), goods = blank(items.w, 80); put(goods, items, 0, 0); for (let i = 0; i < 6; i++) for (let y = 0; y < 40; y++) g.data.copy(goods.data, ((40 + y) * goods.w + i * 40) * 4, (y * g.w + (14 + i) * 40) * 4, (y * g.w + (15 + i) * 40) * 4); save("goods.png", goods);

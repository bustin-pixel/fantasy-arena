// a big sheet of the relics to look at, next to four of the shop's: out/_relics.png
const path = require("path"), K = require("../chests/sheet.cjs"), f = n => path.join(__dirname, "out", n), G = K.decode(path.join(__dirname, "../grubbins/out/items.png"));
const ids = ["gravewhisper_blade", "forgemasters_hammer", "guildmasters_dirk", "alphas_pelt", "heartwood_bark", "runeward_talisman", "eclipse_pendant", "fallen_halo"], Z = 7, C = 40 * Z + 6, o = K.canvas(4 * C, 3 * C, "2b3648");
ids.forEach((n, i) => { const X = (i % 4) * C, Y = (i / 4 | 0) * C; K.rect(o, X, Y, 40 * Z, 40 * Z, "1a2230"); K.blit(o, K.decode(f(`_it_${n}.png`)), 0, 0, 40, 40, X, Y, Z); K.blit(o, K.decode(f(`_sm_${n}.png`)), 0, 0, 40, 40, X + 30 * Z - 10, Y, 2); });
[0, 6, 11, 15].forEach((k, i) => { K.rect(o, i * C, 2 * C, 40 * Z, 40 * Z, "1a2230"); K.blit(o, G, k * 40, 0, 40, 40, i * C, 2 * C, Z); }); K.png(f("_relics.png"), o);

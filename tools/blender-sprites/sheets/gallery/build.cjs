// Builds index.html for the sprite gallery page from the list below.
//   node tools/blender-sprites/sheets/gallery/build.cjs
// The GIFs beside it are made from the game's files with ../gif-all.cjs.
const fs = require("fs");
const path = require("path");

// status: "saved" = committed to the branch; "local" = on this PC only; "review" = built, not in the game yet.
const GROUPS = [
  { id: "knights", title: "Knights and fighters", units: [
    ["knight", "Knight", "saved"],
    ["aegis_knight", "Aegis Knight", "saved"],
    ["holy_knight", "Holy Knight", "saved"],
    ["warrior", "Warrior", "saved"],
    ["berserker", "Berserker", "saved", "Axe carried close at his side; scaled up to the knights' size"],
    ["slime_knight", "Slime Knight", "saved"],
    ["slime_squire", "Slime blob", "saved", "Spills out of the Slime Knight"],
    ["orc", "Orc", "saved"],
    ["ogre", "Ogre", "saved"],
  ]},
  { id: "rogues", title: "Rogues", units: [
    ["rogue", "Rogue", "saved", "Brought down to the roster's height"],
    ["outlaw", "Outlaw", "saved", "Brought down to the roster's height"],
    ["assassin", "Assassin", "saved", "Brought down to the roster's height"],
    ["trickster", "Trickster", "saved"],
  ]},
  { id: "archers", title: "Archers", units: [
    ["archer", "Archer", "saved", "Brought down to the roster's height"],
    ["ranger", "Ranger", "saved", "Brought down to the roster's height"],
    ["hunter", "Hunter", "saved", "Fur mantle and cape; brought down to the roster's height"],
    ["boar", "Boar", "saved", "Summoned by the Hunter"],
    ["mystic_archer", "Mystic Archer", "saved", "Brought down to the roster's height"],
  ]},
  { id: "casters", title: "Casters", units: [
    ["mage", "Mage", "saved"],
    ["fire_mage", "Fire Mage", "saved"],
    ["ice_mage", "Ice Mage", "saved"],
    ["electric_mage", "Electric Mage", "saved"],
    ["arcane_mage", "Arcane Mage", "saved"],
    ["archmage", "Archmage", "saved"],
    ["necromancer", "Necromancer", "saved", "Staff held in front when facing up-left"],
    ["skeleton", "Skeleton", "saved", "Raised by the Necromancer"],
    ["warlock", "Warlock", "saved", "Staff held in front when facing up-left"],
    ["void_imp", "Void Imp", "saved", "Summoned by the Warlock"],
    ["summoner", "Druid", "saved"],
    ["summoner_bear", "Bear form", "saved", "The Druid, shapeshifted"],
    ["wolf", "Spirit Wolf", "saved", "Summoned by the Druid"],
  ]},
  { id: "healers", title: "Healers", units: [
    ["healer", "Cleric", "saved"],
    ["priest", "Priest", "saved"],
    ["seraph", "Seraph", "saved"],
  ]},
  { id: "engineer", title: "Engineer", units: [
    ["engineer", "Engineer", "saved"],
    ["turret", "Turret", "saved", "Deployed by the Engineer"],
  ]},
  { id: "depths", title: "Monsters: The Depths", units: [
    ["giant_rat", "Giant Rat", "saved", "Fodder"],
    ["zombie_shambler", "Zombie Shambler", "saved", "Fodder"],
    ["bloater", "Bloater", "saved", "The boss. Drawn in a double-size frame"],
    ["bloatling", "Bloatling", "saved", "Shed by the Bloater"],
    ["slime", "Slime", "saved", "Rare spawn"],
    ["slime_clone", "Slimeling", "saved", "What the Slime splits into"],
  ]},
  { id: "bonefields", title: "Monsters: The Bonefields", units: [
    ["skeleton_archer", "Skeleton Archer", "local"],
    ["ghoul", "Ghoul", "local"],
    ["bonecaller", "Bonecaller", "local"],
    ["abomination", "Abomination", "local", "The boss. Drawn in a double-size frame"],
    ["lich", "Lich", "local", "Rare spawn"],
  ]},
  { id: "wilds", title: "Monsters: The Wilds", units: [
    ["dire_wolf", "Dire Wolf", "local", "The Druid's wolf in darker colours"],
    ["grizzly", "Grizzly", "local"],
    ["razorback", "Razorback", "local"],
    ["dire_alpha", "Dire Alpha", "local", "The boss. Drawn in a double-size frame"],
    ["apex_beast", "Apex Beast", "local", "Rare spawn"],
  ]},
  { id: "overgrowth", title: "Monsters: The Overgrowth", units: [
    ["thornbeast", "Thornbeast", "local"],
    ["spore_pod", "Spore Pod", "local"],
    ["dryad", "Dryad", "local"],
    ["elder_treant", "Elder Treant", "local", "The boss. Drawn in a double-size frame"],
    ["wildheart", "Wildheart", "local", "Rare spawn"],
  ]},
  { id: "sealed_vault", title: "Monsters: The Sealed Vault", units: [
    ["arcane_wisp", "Arcane Wisp", "local"],
    ["imp", "Imp", "local", "Blue, so nobody takes it for the Warlock's"],
    ["cultist", "Vault Cultist", "local"],
    ["rune_golem", "Rune Golem", "local", "The boss. Drawn in a double-size frame"],
  ]},
];

// Units with a walking attack (attack beside walk_attack, built with --anims=attack,walk_attack).
const WALKERS = [
  ["engineer", "Engineer"], ["mage", "Mage"], ["fire_mage", "Fire Mage"], ["ice_mage", "Ice Mage"],
  ["electric_mage", "Electric Mage"], ["arcane_mage", "Arcane Mage"], ["archmage", "Archmage"],
  ["necromancer", "Necromancer"], ["warlock", "Warlock"], ["summoner", "Druid"], ["healer", "Cleric"], ["priest", "Priest"],
  ["skeleton_archer", "Skeleton Archer", "local"], ["bonecaller", "Bonecaller", "local"], ["lich", "Lich", "local"],
  ["dryad", "Dryad", "local"], ["cultist", "Vault Cultist", "local"],
];

// Moments in the arena, shown wide under a group's cards: [file, title, note, width, height].
const SCENES = { bonefields: [
  ["bonefields_monsters.gif", "Coming in: Skeleton Archer, Bonecaller, Ghoul", "The archer digs himself out, the Bonecaller appears inside a ring of circling bones, the Ghoul bursts out and leaps clear.", 600, 420],
  ["abomination_entrance.gif", "Coming in: the Abomination", "The boss comes up in pieces, stitches himself together and puts his own head on.", 600, 420],
  ["lich_entrance.gif", "Coming in: the Lich", "A rune circle burns itself into the floor and he rises through it.", 480, 320],
  ["room_to_room.gif", "From one room to the next", "The gate swings open, the band walks out and into the crossroads.", 390, 844],
  ["bonefields_rooms.png", "The four rooms, every way open", "Graveyard, crypt, crossroads, and the boss's lair.", 1560, 682],
], wilds: [
  ["wilds_monsters.gif", "Coming in: Dire Wolf, Razorback, Grizzly", "The trees rustle first. Then the wolves leap out, the Razorback charges in and skids, and the Grizzly pushes through and roars.", 675, 420],
  ["dire_alpha_entrance.gif", "Coming in: the Dire Alpha", "Red eyes in the dark of the den, then the boss stalks out and howls.", 540, 360],
  ["apex_beast_entrance.gif", "Coming in: the Apex Beast", "What looked like a mossy mound wakes up.", 540, 360],
], overgrowth: [
  ["overgrowth_monsters.gif", "Coming in: Thornbeast, Spore Pod, Dryad", "The Thornbeast rolls in as a ball of thorns, the Spore Pod sprouts and swells, the Dryad shoots up out of the ground.", 600, 420],
  ["elder_treant_entrance.gif", "Coming in: the Elder Treant", "Roots creep in from every side and weave themselves into the boss.", 660, 630],
  ["wildheart_entrance.gif", "Coming in: the Wildheart", "Golden light runs together under the floor, a heart rises, and the body grows round it.", 540, 450],
], sealed_vault: [
  ["imp_entrance.gif", "Coming in: the Imp", "A ring of blue fire tears open and an Imp climbs out of it.", 666, 334],
  ["arcane_wisp_entrance.gif", "Coming in: the Arcane Wisp", "Sparks gather, spin faster and snap together.", 512, 312],
  ["cultist_entrance.gif", "Coming in: the Vault Cultist", "A shadow with nobody in it slides in, and the Cultist stands up out of it.", 800, 312],
  ["rune_golem_entrance.gif", "Coming in: the Rune Golem", "The boss drops from the ceiling, breaks the floor and straightens up.", 666, 478],
  ["archmage_entrance.gif", "Coming in: the Archmage", "The rare. Two wrong spots, a pale copy left at each, then the right one.", 666, 422],
  ["warlock_portal.gif", "The Warlock's new ring of fire", "The same ring in red, for the imps the Warlock calls.", 560, 420],
] };

const here = __dirname;
const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const TAGS = { saved: "Saved", local: "This PC only", review: "For review" };
const inGame = (u) => u[2] !== "review";
const total = GROUPS.reduce((a, g) => a + g.units.filter(inGame).length, 0);
const review = GROUPS.reduce((a, g) => a + g.units.length, 0) - total;
const saved = GROUPS.reduce((a, g) => a + g.units.filter((u) => u[2] === "saved").length, 0);
const stamp = process.argv[2] || "";

const card = ([id, name, status, note]) => {
  if (!fs.existsSync(path.join(here, id + ".gif"))) throw new Error("missing " + id + ".gif");
  return `      <article class="card">
        <header>
          <h3>${esc(name)}</h3>
          <span class="tag ${status}">${TAGS[status]}</span>
        </header>
        ${note ? `<p class="note">${esc(note)}</p>` : `<p class="note empty">&nbsp;</p>`}
        <div class="sheet">
          <div class="cols" aria-hidden="true"><span>Idle</span><span>Walk</span><span>Attack</span><span>Death</span></div>
          <img src="${id}.gif" alt="${esc(name)}: idle, walk, attack and death in all eight facings" width="960" height="1920" loading="lazy" decoding="async">
        </div>
      </article>`;
};

const scenes = (id) => !SCENES[id] ? "" : `    <div class="scenes">
${SCENES[id].map(([file, title, note, w, h]) => {
  if (!fs.existsSync(path.join(here, file))) throw new Error("missing " + file);
  return `      <figure${w > 1000 ? ' class="full"' : ""}>
        <img src="${file}" alt="${esc(title)}" width="${w}" height="${h}" decoding="async">
        <figcaption><b>${esc(title)}</b> ${esc(note)}</figcaption>
      </figure>`; }).join("\n")}
    </div>
`;

const walkCard = ([id, name, status = "saved"]) => {
  if (!fs.existsSync(path.join(here, id + "_walk_attack.gif"))) throw new Error("missing " + id + "_walk_attack.gif");
  return `      <article class="card">
        <header>
          <h3>${esc(name)}</h3>
          <span class="tag ${status}">${TAGS[status]}</span>
        </header>
        <div class="sheet">
          <div class="cols two" aria-hidden="true"><span>Attack</span><span>Walking attack</span></div>
          <img src="${id}_walk_attack.gif" alt="${esc(name)}: attack beside walking attack in all eight facings" width="480" height="1920" loading="lazy" decoding="async">
        </div>
      </article>`;
};

const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Unit sprite gallery</title>
<meta name="claude:search" content="A gallery of animated pixel-art unit sprites for a fantasy auto-battler. Each card shows one unit's idle, walk, attack and death animations in all eight facings as a looping GIF, grouped by family: knights, rogues, archers, casters, healers, the engineer and dungeon monsters, with short clips of monsters entering the arena. Dark stone page with a jump bar; each card is tagged as saved or on this PC only. Also called a sprite sheet viewer or animation preview board.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Pixelify+Sans:wght@500;700&family=Atkinson+Hyperlegible:wght@400;700&display=swap" rel="stylesheet">
<style>
/* One dark world on purpose: the sprites are judged on the same slate the build sheets use.
   Layout: sticky jump bar, then one grid of tall cards per family. */
:root {
  color-scheme: dark;
  --stone: #1d1c22;      /* page */
  --slab: #2a2930;       /* card */
  --pit: #3a3a40;        /* the GIFs' own background, so they sit flush */
  --bone: #e9e3d2;       /* text */
  --ash: #9c97a6;        /* quiet text */
  --ember: #e0913a;      /* accent */
  --moss: #7fb069;       /* saved */
  --display: "Pixelify Sans", "Trebuchet MS", system-ui, sans-serif;
  --body: "Atkinson Hyperlegible", "Segoe UI", system-ui, sans-serif;
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; scroll-padding-top: 4rem; }
body { margin: 0; background: var(--stone); color: var(--bone); font: 400 1rem/1.5 var(--body); }
a { color: inherit; }
.wrap { max-width: 1500px; margin: 0 auto; padding: 0 16px; }
.top { padding: 28px 0 8px; }
h1 { font: 700 clamp(1.7rem, 5vw, 2.6rem)/1.1 var(--display); margin: 0 0 .4rem; text-wrap: balance; letter-spacing: .01em; }
.lede { color: var(--ash); max-width: 65ch; margin: 0; }
.lede b { color: var(--bone); font-weight: 700; }
.key { display: flex; flex-wrap: wrap; gap: 8px 18px; margin: 14px 0 0; padding: 0; list-style: none; color: var(--ash); font-size: .9rem; }
.key li { display: flex; align-items: center; gap: 8px; }
nav { position: sticky; top: 0; z-index: 2; background: color-mix(in srgb, var(--stone) 92%, transparent); backdrop-filter: blur(6px); border-bottom: 1px solid #38363f; }
nav .wrap { display: flex; gap: 6px; overflow-x: auto; padding-top: 8px; padding-bottom: 8px; }
nav a { flex: none; text-decoration: none; font: 500 .95rem/1 var(--display); padding: 9px 12px; border-radius: 6px; color: var(--ash); border: 1px solid transparent; }
nav a:hover, nav a:focus-visible { color: var(--bone); border-color: var(--ember); outline: none; }
section { padding: 26px 0 6px; }
h2 { font: 700 1.5rem/1.2 var(--display); margin: 0 0 14px; color: var(--ember); display: flex; align-items: baseline; gap: 10px; }
h2 small { font: 400 .85rem/1 var(--body); color: var(--ash); }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 300px), 1fr)); gap: 16px; }
.card { background: var(--slab); border-radius: 10px; padding: 12px; min-width: 0; display: flex; flex-direction: column; gap: 6px; }
.card header { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
h3 { font: 700 1.15rem/1.2 var(--display); margin: 0; overflow-wrap: anywhere; }
.tag { flex: none; font-size: .72rem; font-weight: 700; letter-spacing: .04em; text-transform: uppercase; padding: 4px 8px; border-radius: 999px; border: 1px solid currentColor; }
.tag.saved { color: var(--moss); }
.tag.local { color: var(--ember); }
.tag.review { color: #7fb4d8; }
.note { margin: 0; color: var(--ash); font-size: .88rem; min-height: 1.35em; }
.sheet { background: var(--pit); border-radius: 6px; overflow: hidden; }
.cols { display: grid; grid-template-columns: repeat(4, 1fr); text-align: center; font: 500 .78rem/1 var(--display); color: var(--ash); padding: 8px 0 2px; }
.cols.two { grid-template-columns: repeat(2, 1fr); }
.lede.sub { margin-bottom: 14px; }
.sheet img { display: block; width: 100%; height: auto; image-rendering: pixelated; }
.wide { background: var(--slab); border-radius: 10px; padding: 12px; margin-top: 16px; }
.wide h3 { margin-bottom: 4px; }
.wide .sheet { margin-top: 8px; max-width: 900px; }
.wide .sheet.wider { max-width: 1326px; }
.scenes { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr)); gap: 16px; margin-bottom: 16px; align-items: start; }
.scenes figure { margin: 0; background: var(--slab); border-radius: 10px; padding: 12px; min-width: 0; }
.scenes .full { grid-column: 1 / -1; }
@media (min-width: 800px) { .scenes .full { grid-column: 2 / -1; } }
.scenes img { display: block; width: 100%; max-height: 640px; height: auto; object-fit: contain; border-radius: 6px; background: var(--stone); image-rendering: pixelated; }
.scenes figcaption { color: var(--ash); font-size: .9rem; margin-top: 8px; }
.scenes b { display: block; color: var(--bone); font: 700 1.05rem/1.3 var(--display); }
footer { color: var(--ash); font-size: .85rem; padding: 26px 0 40px; }
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
</style>
</head>
<body>
<nav aria-label="Families"><div class="wrap">
${GROUPS.map((g) => `  <a href="#${g.id}">${esc(g.title)}</a>`).join("\n")}
  <a href="#walking">Walking attacks</a>
</div></nav>
<div class="wrap">
  <div class="top">
    <h1>Unit sprite gallery</h1>
    <p class="lede"><b>${total} reworked units and summons</b>, each looping through its idle, walk, attack and death. Every picture is built from the files the local game is using right now.</p>
    <ul class="key">
      <li>Rows, top to bottom: toward you, down-right, right, up-right, away, up-left, left, down-left</li>
      <li><span class="tag saved">Saved</span> committed to the branch (${saved})</li>
      <li><span class="tag local">This PC only</span> not committed yet (${total - saved})</li>
      <li><span class="tag review">For review</span> built, not in the game yet (${review})</li>
    </ul>
  </div>
${GROUPS.map((g) => `  <section id="${g.id}">
    <h2>${esc(g.title)} <small>${g.units.length}</small></h2>
${scenes(g.id)}    <div class="grid">
${g.units.map(card).join("\n")}
    </div>${g.id === "archers" ? `
    <div class="wide">
      <h3>Shooting while walking</h3>
      <p class="note">The four archers' walking shot, used when they move and shoot at once.</p>
      <div class="sheet"><img src="archers_walk_attack.gif" alt="The four archers shooting while walking, in all facings" loading="lazy" decoding="async"></div>
    </div>` : ""}${g.id === "depths" ? `
    <div class="wide">
      <h3>Size beside the roster</h3>
      <p class="note">Left to right: Outlaw, Skeleton, Giant Rat, Zombie Shambler, Bloatling, Bloater, Slime, Slimeling, Ogre.</p>
      <div class="sheet wider"><img src="depths_lineup.png" alt="The Depths' monsters standing beside the Outlaw, Skeleton and Ogre at one scale" loading="lazy" decoding="async"></div>
    </div>` : ""}
  </section>`).join("\n")}
  <section id="walking">
    <h2>Walking attacks <small>${WALKERS.length}</small></h2>
    <p class="lede sub">Used when a ranged unit attacks while it moves. Left column is the normal attack, right column is the walking attack. The four archers' are shown in their own section. The Seraph and the void imp fly, so they have none.</p>
    <div class="grid">
${WALKERS.map(walkCard).join("\n")}
    </div>
  </section>
  <footer>${stamp ? `Updated ${esc(stamp)}. ` : ""}Not yet reworked: the monsters and bosses of the other dungeons.</footer>
</div>
</body>
</html>
`;
fs.writeFileSync(path.join(here, "index.html"), html);
console.log("index.html", html.length, "bytes,", total, "cards");

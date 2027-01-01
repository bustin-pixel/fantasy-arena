// ============================================================================
// New-player guides — pure rules and wording (no React, no DOM).
//
// Three kinds of thing live here:
//   · INTROS  — one card + one ring on Home, at most one per battle. It never
//               blocks, and it only counts as seen once the player opens the
//               place it points at.
//   · GUIDES  — the how-to that plays inside a place the first time it opens.
//               It dims and blocks everything but the ringed control, has no
//               Skip, and is at most five steps.
//   · DELVE   — the between-floor cards of a dungeon run (drawn by
//               components/guide/DelveGuide, which reads the ids below).
//
// components/guide/GuideLayer is the only thing that touches the page: it
// looks the selectors up, draws the card, and feeds guideStep() the events.
// Everything it decides is decided here so Vitest can check it headlessly.
// How to add a guide: NOTES.md, "Adding a guide".
// ============================================================================

import {
  BASE_LINES_BY_SLOT,
  ITEM_SLOTS,
  makeItemKey,
  parseItemKey,
} from "@/data/items";
import {
  commanderLevelFromXp,
  pointsSpent,
  talentPointsForLevel,
  type TalentAllocation,
} from "./commander";
import { COMMISSION_PRICE } from "./economy";
import {
  WELCOME_QUEST_ID,
  type ActiveQuest,
  type QuestSaveState,
} from "./quests";
import { promotable, type PromotionSlice } from "./promotion";
import { deskCalls, knocking, lampWaits, roundOver, strangerWaits, type SealSave, type SealSlice } from "./seals";
import { smithPoints, smithPointsSpent, type SmithSave } from "./smith";
import { getUnitDef } from "@/data/units";

// ---------------------------------------------------------------------------
// Save state (save v20)
// ---------------------------------------------------------------------------

export interface GuideGifts {
  /** Grubbins' welcome quest has not been pinned yet. */
  quest: boolean;
  /** The first piece off Today's Shelf is still free. */
  shop: boolean;
  /** The smith has not handed over the free pair yet. */
  forge: boolean;
}

export interface GuideSaveState {
  /** Ids of introductions, guides and dungeon cards the player has had. */
  seen: string[];
  /** Times the player has come back to Home from a battle (any mode, any
   *  result). "After battle N" in the journey means this reaching N. */
  battles: number;
  /** `battles` when the last introduction was used up; -1 = none yet. The
   *  next one waits for another battle ("one new thing per battle"). */
  introAt: number;
  /** Gifts still OWED — true until given. Existing saves start all false. */
  gifts: GuideGifts;
  /** The item key whose next merge at the Forge is free (the gifted pair), or
   *  null. Stored so a reload shows the same pair. */
  forgeGift: string | null;
}

/** What the rules read from a save — PlayerSave satisfies it. */
export interface GuideSaveSlice {
  guides: GuideSaveState;
  gold: number;
  items: Record<string, number>;
  commanderXp: number;
  talents: TalentAllocation;
  dungeons: SealSlice["dungeons"];
  quests: QuestSaveState;
  /** Optional so plain slices and tests need not carry it; PlayerSave does. */
  smith?: SmithSave;
  seals?: SealSave;
  deck?: readonly string[];
  unlockedUnits?: readonly string[];
  deeds?: PromotionSlice["deeds"];
  hearts?: PromotionSlice["hearts"];
  unitQuality?: PromotionSlice["unitQuality"];
}

/** Endless opens at Depths floor 5 (useHomeStatus.ENDLESS_GATE_FLOOR twin —
 *  meta/ cannot import screens/; keep in sync). */
const ENDLESS_GATE_FLOOR = 5;

// ---------------------------------------------------------------------------
// The welcome quest (the quest board's gift)
// ---------------------------------------------------------------------------

/** Already complete, so the first Claim is free. Pays what an easy daily pays. */
export function welcomeQuest(): ActiveQuest {
  return {
    id: WELCOME_QUEST_ID,
    kind: "depths_clears",
    goal: 1,
    difficulty: "easy",
    gold: 60,
    chestTier: "wooden",
    progress: 1,
  };
}

/** Every basic (commissionable) line — what the free forge pair is drawn from.
 *  Never a dungeon relic: BASE_LINES_BY_SLOT excludes them by construction. */
export const FORGE_GIFT_LINES: readonly string[] = [
  ...BASE_LINES_BY_SLOT.weapon,
  ...BASE_LINES_BY_SLOT.armor,
  ...BASE_LINES_BY_SLOT.trinket,
];

// ---------------------------------------------------------------------------
// Steps
// ---------------------------------------------------------------------------

export interface GuideStep {
  /** The card's wording. `<b>…</b>` marks a name; nothing else is parsed. */
  text: string;
  /** CSS selector of the control to ring. None = the card alone. */
  anchor?: string;
  /** Tried when `anchor` matches nothing (a screen in an unusual state). */
  fallback?: string;
  /** Ring the box around EVERY match instead of the first. */
  all?: boolean;
  /** A try-it step: the ringed control is live and the player taps it. */
  tap?: boolean;
  /** Selectors clicked (when present) before the step shows — closing a
   *  ceremony, turning a page. */
  pre?: string[];
  /** Clicked over and over, `settle` apart, until `anchor` is on screen:
   *  how many pages on a thing stands depends on the window. */
  seek?: string;
  /** What shows that the tap before this step has landed, when `anchor` only
   *  comes up after this step's own `pre`. */
  arrive?: string;
  /** Ms to wait after `pre` / the previous tap before the card shows. */
  settle?: number;
  /** Ms a tapped try-it step waits for the next step's control. */
  wait?: number;
  /** A step with nothing to tap that moves on with a tap anywhere. */
  anyTap?: boolean;
}

/** Somebody of the warband who could go up a quality this very moment, where the player has never
 *  yet sent anybody up (whoever carries the lamp does not count: a seal did that). */
function risesNow(s: GuideSaveSlice): string | null {
  const { seals, unlockedUnits, deeds, hearts, unitQuality } = s;
  if (!seals || !unlockedUnits || !deeds || !hearts || !unitQuality) return null;
  if (Object.keys(unitQuality).some((id) => id !== seals.hero && !seals.before.includes(id))) return null;
  const can = promotable({ gold: s.gold, seals, unlockedUnits, deeds, hearts, unitQuality });
  return s.deck?.find((id) => can.includes(id)) ?? null;
}

/** The story has been told since the last battle: that is the one new thing of this visit, and the
 *  library behind it can wait. */
const justTold = (s: GuideSaveSlice): boolean =>
  !!s.seals && (deskCalls({ seals: s.seals, dungeons: s.dungeons }) || (seen(s, "i-knock") && !seen(s, "i-comp") && s.guides.introAt === s.guides.battles));

const totalItems = (s: GuideSaveSlice) =>
  Object.values(s.items).reduce((n, c) => n + c, 0);

const freeTalentPoints = (s: GuideSaveSlice) =>
  talentPointsForLevel(commanderLevelFromXp(s.commanderXp)) -
  pointsSpent(s.talents);

const hasWelcomeQuest = (s: GuideSaveSlice) =>
  s.quests.active.some(
    (q) => q.id === WELCOME_QUEST_ID && q.progress >= q.goal
  );

/** The pair the smith set aside, while both copies are still there. */
function forgePair(s: GuideSaveSlice): string | null {
  const key = s.guides.forgeGift;
  return key && (s.items[key] ?? 0) >= 2 ? key : null;
}

/** `key` one star up ("ember_charm:rare:1" → "ember_charm:rare:2"). */
function starUp(key: string): string {
  const p = parseItemKey(key);
  return p ? makeItemKey(p.lineId, p.quality, p.star + 1) : key;
}

// ---------------------------------------------------------------------------
// Guides
// ---------------------------------------------------------------------------

/** A Legendary the player has just tapped in the grid, while it is still a
 *  rumor (locked, with a padlock and no price). KeepArmoury sets data-rarity. */
const TAPPED_LEGENDARY =
  '.armoury-card.locked.big[data-rarity="legendary"]:has(.lock-only)';

/** Where a visit starts and ends, for "one guide per visit": once a guide has
 *  finished in a place, no other starts there until this selector has gone
 *  away and come back. */
export const PLACES: Record<string, string> = {
  home: ".pager-tab:nth-child(2).active",
  atlas: ".dungeon-atlas",
  collection: ".pager-tab:nth-child(1).active",
  unit: ".detail-stats",
  legendary: TAPPED_LEGENDARY,
  quests: ".quest-board",
  shop: ".shop-screen, .shop-card",
  forge: ".smith-screen",
  compendium: ".pager-tab:nth-child(3).active",
  book: ".book-tome",
  lamp: ".nine-lamp",
  commander: ".cmd-head",
};

/** Who is talking: the one who keeps the place. */
export type Speaker = "archivist" | "grubbins" | "smith";

export interface GuideDef {
  id: string;
  /** Name in the Settings replay list. */
  title: string;
  /** Who gives it (default the Archivist, who keeps everything else). */
  speaker?: Speaker;
  /** Key into PLACES. */
  place: string;
  /** Selector that means "the player is looking at this right now". */
  root: string;
  /** Ms `root` must stay on screen before the guide starts (default 500). */
  settle?: number;
  /** The Home introduction this guide makes redundant. */
  intro?: string;
  /** A gift handed over when the guide starts, if still owed. */
  gift?: "quest" | "forge";
  /** Extra condition on the save. */
  when?: (s: GuideSaveSlice) => boolean;
  /** Guides this one runs straight on from: when one of them was the last
   *  guide to finish, this one may start even in a place that has already had
   *  its guide this visit. The one exception to "one guide per visit". */
  follows?: string[];
  /** The steps for this player right now (gifts change them). */
  steps: (s: GuideSaveSlice) => GuideStep[];
  /** First launch: starts on a plain Home, and is not in the replay list. */
  firstLaunch?: boolean;
  /** Nothing in it worth seeing twice: not offered in Settings. */
  noReplay?: boolean;
}

const seen = (s: GuideSaveSlice, id: string) => s.guides.seen.includes(id);

const DUNGEON_BOOK =
  '.book-tome:not([aria-label^="Heroes"]):not([aria-label^="The Book of"]):not([aria-label^="Arms"]):not([aria-label="The Nine Seals"])';
const NEXT_PAGES = '.book-nav button[aria-label="Next pages"]';
/** Equip on the bar under a selected pedestal unit (always its first button). */
const EQUIP_BUTTON = ".armoury-bar-anchor .armoury-bar-row > button:first-child";
/** Info on the bar under a tapped grid card (always its first button;
 *  on a pedestal the same button is called Equip). */
const CARD_INFO_BUTTON = ".armoury-card.big .armoury-bar-row > button:first-child";
/** The Home tab on the page bar. */
const HOME_TAB = ".pager-tab:nth-child(2)";
/** The ✕ of an open unit panel. */
const UNIT_PANEL_CLOSE = ".detail-modal:has(.detail-stats) > .detail-close";

/** In start order: when two could start at once the earlier wins, so the
 *  panels that open OVER a place come before the place itself. */
export const GUIDES: readonly GuideDef[] = [
  {
    id: "welcome",
    title: "Welcome",
    place: "home",
    root: ".pager",
    firstLaunch: true,
    // Ends on the Depths tap: its panel opens and "Reading the atlas" takes
    // over (another place, so it may follow at once) and sends the player in.
    steps: () => [
      {
        text: "Welcome, Champion. I am the <b>Archivist</b>. I write down how it all ends. Your warband is ready, and the Depths are waiting.",
        anyTap: true,
      },
      {
        text: "Tap the <b>gate</b> to head down.",
        anchor: ".gatehouse-hit.gate",
        tap: true,
        wait: 5000,
      },
      {
        text: "Tap <b>The Depths</b>. Everyone's story starts there.",
        anchor: '.dungeon-atlas.phase-open .atlas-node[data-node-id="depths"]',
        tap: true,
        settle: 500,
        wait: 4000,
      },
    ],
  },
  {
    id: "unit",
    title: "Unit details",
    place: "unit",
    // The panel of a unit the player owns: the only one with gear slots on
    // the portrait. The same panel shows a Compendium creature or an
    // unrecruited hero, where "three gear slots" would be untrue.
    root: ".art-slot",
    steps: () => [
      {
        text: "Beside its role is its <b>tendency</b>: who it chooses to fight. The line under it says how. Every unit has one.",
        anchor: ".detail-role, .detail-tendency-blurb",
        all: true,
        fallback: ".detail-head",
      },
      {
        text: "Every battle earns your units <b>XP</b>. Each level adds health and damage.",
        anchor: ".detail-xp",
        fallback: ".detail-head",
      },
      {
        text: "Health, damage, speed and reach. What its gear adds is written beside each number.",
        anchor: ".detail-stats",
      },
      {
        text: "<b>Active</b> abilities fire by themselves in battle. <b>Passives</b> never sleep. Neither do I.",
        anchor: ".detail-section",
      },
      {
        text: "Three gear slots: weapon, armor, trinket. Tap one to fill it.",
        anchor: ".art-slot",
        all: true,
      },
    ],
  },
  {
    // The first time somebody of the warband has all it takes for the next quality: from the
    // pedestal to its second page. What it costs is the player's to spend: the guide stops there.
    id: "rise",
    title: "Going up a quality",
    place: "collection",
    root: PLACES.collection,
    settle: 650,
    intro: "i-rise",
    when: (s) => seen(s, "unit") && risesNow(s) !== null,
    noReplay: true,
    steps: (s) => {
      const id = risesNow(s) ?? s.deck?.[0] ?? "knight";
      const name = getUnitDef(id).name;
      return [
        {
          text: `The mark over your <b>${name}</b> means it can go up a quality. Tap it.`,
          anchor: `.armoury-stand[data-unit="${id}"]`,
          tap: true,
        },
        {
          text: "<b>Equip</b> opens its page.",
          anchor: EQUIP_BUTTON,
          tap: true,
          settle: 250,
        },
        {
          text: "Its <b>Milestones</b> are on the second page.",
          anchor: '.detail-pages button[aria-label^="Milestones"]',
          tap: true,
          settle: 350,
        },
        {
          text: "Three things to do in battle, won or lost. They count by themselves. These three are full.",
          anchor: ".detail-deed",
          all: true,
          settle: 250,
        },
        {
          text: "For the gold it goes up: stronger, with a <b>new move</b>. The button shows you first. Paying is up to you.",
          anchor: ".detail-rise",
        },
      ];
    },
  },
  {
    // Starts when the player taps a Legendary that is still a rumor, whichever
    // one it is. Its own place (the tapped card), so it can play in a
    // Collection visit that has already had its guide.
    id: "legend",
    title: "Legendaries",
    place: "legendary",
    root: TAPPED_LEGENDARY,
    settle: 350,
    steps: () => [
      {
        text: "A <b>Legendary</b>: the rarest of units. Gold alone won't buy it. Each must be earned first.",
        anchor: TAPPED_LEGENDARY,
      },
      {
        text: "Every Legendary has a rumor like this at the foot of its panel: a hint at how it is earned. I know the rest. I won't tell.",
        anchor: ".detail-lockhint",
        // Open the tapped unit's panel, where its rumor is.
        pre: [CARD_INFO_BUTTON],
        settle: 350,
      },
    ],
  },
  {
    id: "lessons",
    title: "What the smith learns",
    speaker: "smith",
    place: "forge",
    root: ".smith-badge",
    // Told when there is something to do about it: his first point.
    when: (s) => seen(s, "forge") && !!s.smith && smithPoints(s.smith.xp) > smithPointsSpent(s.smith.talents),
    steps: () => [
      {
        text: "I've picked something up. <b>Every merge</b> teaches me, a failed one twice as much. Tap here.",
        anchor: ".smith-badge",
        tap: true,
      },
      {
        text: "Each level is a point, and <b>you</b> choose what I get better at: failing less, failures that hurt less, or finer work.",
        anchor: ".smith-talent-branches",
        settle: 350,
      },
      {
        text: "Tap one to read it, then <b>Teach</b>. I've points for about two of the three. Starting over costs a little gold.",
        anchor: ".smith-talent-node",
      },
    ],
  },
  {
    id: "anvil",
    title: "At the anvil",
    speaker: "smith",
    place: "forge",
    root: ".smith-detail",
    when: (s) => seen(s, "forge"),
    steps: () => [
      {
        text: "What you've got: how many you own, how many are free, and who's wearing the rest.",
        anchor: ".smith-detail-counts",
      },
      {
        text: "<b>Forge</b> turns two into one. My price is on the button. Worn copies count; the wearer keeps the better piece.",
        anchor: ".smith-forge-btn",
      },
      {
        text: "<b>Salvage</b>: one spare goes back in the fire, and you get gold for it.",
        anchor: ".smith-salvage-btn",
      },
    ],
  },
  {
    id: "book",
    title: "A dungeon book",
    place: "book",
    root: DUNGEON_BOOK,
    settle: 1900,
    steps: () => [
      {
        text: "Turn my pages with the arrows, or swipe. A dungeon's book opens on its lore and its <b>Denizens</b>.",
        anchor: ".book-nav",
      },
      {
        text: "<b>???</b> is unmet. <b>Sighted</b> means you've faced it. Slay it and I fill in its page: tap it then for its stats and abilities.",
        anchor: ".book-page .book-cards",
      },
      {
        text: "Keep slaying a creature to earn <b>Slayer</b> ranks: +2% damage against it per rank, up to +10%.",
        anchor: ".book-page .book-slayer",
        fallback: ".book-page .comp-card",
      },
      {
        text: "Last come the <b>Rare Sighting</b> and the <b>Boss</b>. The rare one's page names the unit it unlocks.",
        anchor: ".book-page .book-bossbox",
        all: true,
        seek: NEXT_PAGES,
        settle: 1100,
      },
    ],
  },
  {
    id: "book-heroes",
    title: "Heroes of the Arena",
    place: "book",
    root: '.book-tome[aria-label^="Heroes"]',
    settle: 1900,
    steps: () => [
      {
        text: "Every hero in the game, from Uncommon to Legend. You meet them as rivals in the <b>Arena</b>.",
        anchor: ".book-page .book-cards",
      },
      {
        text: "Defeat one there and I record its page. Tap it then to read its stats and abilities before you recruit it.",
        anchor: ".book-page .comp-card",
      },
    ],
  },
  {
    id: "book-tend",
    title: "The Book of Tendencies",
    place: "book",
    root: '.book-tome[aria-label*="Tendencies"]',
    settle: 1900,
    steps: () => [
      {
        text: "Every unit picks its target by instinct: its <b>tendency</b>. Most are <b>Brawlers</b> and fight whatever is in front of them.",
        anchor: ".book-page.right",
      },
      {
        text: "One rule beats every instinct: a <b>taunt</b> pulls enemies onto the taunter.",
        anchor: ".book-page .book-page-note",
      },
      {
        text: "Each page after is one instinct and who has it. I show those you own or have slain. The rest stay <b>???</b>.",
        anchor: ".book-page .book-cards",
        fallback: ".book-page.left",
        all: true,
        seek: NEXT_PAGES,
        settle: 1100,
      },
    ],
  },
  {
    id: "book-boons",
    title: "The Book of Boons",
    place: "book",
    root: '.book-tome[aria-label*="Boons"]',
    settle: 1900,
    steps: () => [
      {
        text: "Boons belong to <b>Endless</b>. After each wave you're offered three. Keep one for the rest of the run.",
        anchor: ".book-page .book-page-note",
      },
      {
        text: "They're listed by rarity. The small tags are the limits: how many ranks, once per run, or from which wave.",
        anchor: ".book-page .book-boon",
        seek: NEXT_PAGES,
        settle: 1100,
      },
    ],
  },
  {
    id: "book-items",
    title: "Arms & Relics",
    place: "book",
    root: '.book-tome[aria-label^="Arms"]',
    settle: 1900,
    steps: () => [
      {
        text: "Every weapon, armor and trinket in the game. <b>Owned</b> marks the ones you have.",
        anchor: ".book-page .book-cards",
      },
      {
        text: "Tap any piece. The dark ones you have yet to find.",
        anchor: ".book-page .comp-card.item",
        tap: true,
      },
      {
        text: "How it grows as the smith merges it. A quality shows what it does once you've had one that good. The last line is how many are in your Bag.",
        anchor: ".item-pane-ladder",
        settle: 350,
      },
    ],
  },
  {
    // The lamp's page of the black book, the first time it lies open: what the one who takes it
    // gets out of it, and how. (The user, 2027-01-01: "doesn't explain or guide the player to the
    // selection of the lamp, maybe it should explain how the unit can become a legendary hero but
    // nothing about any legendary item".)
    id: "lamp",
    title: "The lamp",
    place: "lamp",
    root: PLACES.lamp,
    settle: 700,
    when: (s) => !!s.seals && s.seals.round === "normal" && !s.seals.hero && knocking({ seals: s.seals, dungeons: s.dungeons }),
    noReplay: true,
    steps: () => [
      {
        text: "This is the <b>lamp</b>. One of your first four has to carry it down to the seals.",
        anchor: ".nine-hero",
        all: true,
      },
      {
        text: "What a seal held goes into your hero. One makes them <b>Rare</b>. All nine make them <b>Legendary</b>.",
        anchor: ".nine-hero",
        all: true,
      },
      {
        text: "They only have to be in your <b>warband</b> when a dungeon's boss falls. Any place will do.",
        anchor: ".nine-hero",
        all: true,
      },
      {
        text: "So, who goes? Tap one of them, then <b>Give the lamp</b>. It is for good.",
        anchor: ".nine-hero",
        all: true,
        tap: true,
      },
    ],
  },
  {
    id: "atlas2",
    title: "Reading the atlas",
    place: "atlas",
    root: ".atlas-enter",
    settle: 700,
    // Plays the first time a dungeon's panel opens, which on a new save is
    // straight after Welcome's Depths tap.
    steps: (s) => [
      {
        text: "A <b>dungeon</b> is a run of battles, one floor after another. Win a floor and you may go deeper. Its boss waits somewhere below.",
        anchor: ".atlas-info-title",
      },
      {
        text: "<b>Normal</b> first. Hard opens once every dungeon is beaten, and what waits behind them. The level is advice, not a lock.",
        anchor: ".atlas-tier-pills, .atlas-info-sub",
        all: true,
      },
      {
        text: "Who lives down there, and what they drop. Shadows are the ones you haven't met yet. The last two are a rare find and the boss.",
        anchor: ".atlas-enemies",
      },
      {
        text: "What the boss is worth: its chest, and new recruits the first time. The last line is a rumor: a secret this dungeon keeps.",
        anchor: ".atlas-rewards, .atlas-quest-hint",
        all: true,
      },
      // Before the first battle the guide sends the player in. Later (a
      // replay from Settings) it must not force a descent.
      ...(s.guides.battles === 0
        ? [
            {
              text: "<b>Enter Dungeon</b> when you're ready. I'll sharpen a quill.",
              anchor: ".atlas-enter",
              tap: true,
            },
          ]
        : []),
    ],
  },
  {
    id: "warband",
    title: "Your warband",
    place: "collection",
    root: PLACES.collection,
    settle: 650,
    intro: "i-warband",
    // Two taps and out: the Equip tap opens the unit's panel, where "Unit
    // details" takes over (its own place, so it may follow at once).
    steps: () => [
      {
        text: "These four are your warband, the ones who fight. <b>Tap one.</b>",
        anchor: ".armoury-stand",
        tap: true,
      },
      {
        text: "<b>Equip</b> opens its page: its gear, and all I know about it. Tap <b>Equip</b>.",
        anchor: EQUIP_BUTTON,
        tap: true,
        settle: 250,
      },
    ],
  },
  {
    id: "gear",
    title: "Gear",
    place: "collection",
    root: PLACES.collection,
    settle: 650,
    intro: "i-gear",
    when: (s) => totalItems(s) > 0,
    // Straight on from the unit's panel, whose last card is about its gear
    // slots: a player who already owns a piece learns where to put it next.
    // Listed before "roster" so that it goes first when both could follow.
    follows: ["unit"],
    steps: (s) => [
      {
        text: "This is your <b>Bag</b>. Everything you find lands here. Open it.",
        anchor: ".armoury-satchel",
        tap: true,
        // Arriving with a unit's panel still open: put it away first.
        pre: [UNIT_PANEL_CLOSE],
        settle: 350,
      },
      {
        text: "Weapons, Armor and Trinkets. Each piece shows how many you own and how many are <b>unworn</b>: free to hand out.",
        anchor: ".armoury-sheet-tabs",
        settle: 350,
      },
      {
        text: "Tap a piece to hand it out.",
        anchor: ".armoury-tile",
        tap: true,
        // The Bag opens on Weapons; turn to the first tab that holds a piece.
        ...bagTabPre(s),
      },
      {
        text: "Tap a unit to equip it. The numbers show what changes.",
        anchor: ".armoury-urow:not(.worn)",
        tap: true,
        settle: 350,
      },
      {
        text: "It's on. The three pips under a unit are its weapon, armor and trinket. Gear stays on a unit in every warband.",
        anchor: '.armoury-plaque:has(.gear-pip:not([title^="Empty"]))',
        fallback: ".armoury-plaque",
        // The pedestals are not on screen while a piece is being handed out.
        arrive: ".armoury-urow.worn",
        pre: [".armoury-hold-done"],
        settle: 450,
      },
    ],
  },
  {
    // The end of the Collection's run: back to Home for the next battle. It runs
    // straight on from Gear, or from the unit's panel when the player has
    // nothing to equip yet. (Its cards on Remove, the three warbands and the All
    // chip went on 2026-12-28: asked for.)
    id: "roster",
    title: "Back to Home",
    noReplay: true,
    place: "collection",
    root: PLACES.collection,
    settle: 650,
    follows: ["gear", "unit"],
    steps: () => [
      {
        // Arriving from "Unit details" its panel is still open: put it away.
        pre: [UNIT_PANEL_CLOSE],
        text: "That's your Collection. Tap <b>Home</b> and start your next battle. I have pages to fill.",
        anchor: HOME_TAB,
        tap: true,
        settle: 350,
      },
    ],
  },
  {
    id: "quests",
    title: "Bulletin Board",
    place: "quests",
    root: ".quest-board",
    intro: "i-quests",
    gift: "quest",
    steps: (s) => {
      const board: GuideStep[] = [
        {
          text: "These are today's notices. <b>Accept</b> up to three. A quest only counts once you've accepted it.",
          anchor: ".quest-btn.accept",
          fallback: ".quest-card",
          pre: [".quest-ceremony-inner", ".quest-ceremony"],
          settle: 300,
        },
        {
          text: "<b>Weekly</b> contracts and the <b>Monthly</b> saga need no accepting. They fill in as you play.",
          anchor: ".quest-tab:nth-child(n+2)",
          all: true,
        },
      ];
      if (!hasWelcomeQuest(s)) return board;
      return [
        {
          text: "<b>Grubbins</b> pinned this one for you, and it's already done. Tap <b>Claim</b>.",
          anchor: ".quest-card.complete .quest-btn.claim",
          tap: true,
        },
        {
          text: "Every quest pays gold and a chest. <b>Tap the chest</b> to open it.",
          anchor: ".quest-ceremony .reward-chest:not(.opened)",
          tap: true,
          settle: 400,
          wait: 7000,
        },
        {
          text: "All yours. Gold goes in your purse, and any gear goes to your Bag.",
          anchor: ".quest-ceremony .chest-loot",
          fallback: ".quest-ceremony-inner",
          settle: 500,
        },
        ...board,
      ];
    },
  },
  {
    id: "shop",
    title: "Grubbins' Pawn-Den",
    speaker: "grubbins",
    place: "shop",
    root: ".shop-card",
    settle: 700,
    intro: "i-shop",
    steps: (s) => {
      const shelf = ".shop-grid:not(.shop-premium-grid)";
      const tour: GuideStep[] = [
        {
          text: "<b>Today's Shelf</b>! Four pieces, sold for gold. Grubbins puts out fresh stock at midnight.",
          anchor: shelf,
        },
        {
          text: "Don't like the shelf? <b>Reroll</b> swaps all four. Once a day, and only before ya buy.",
          anchor: ".shop-reroll",
        },
      ];
      if (!s.guides.gifts.shop) {
        return [
          ...tour,
          {
            text: "Tap a piece and have a squint before ya buy. Lookin's free. It goes straight to your Bag.",
            anchor: shelf,
          },
        ];
      }
      return [
        ...tour,
        {
          text: "Your first piece is <b>free</b>. Don't make Grubbins say it twice. Pick any one.",
          anchor: shelf,
          tap: true,
        },
        {
          text: "Aha, an eye for quality! Here's what it does. <b>Take it</b>: not one coin, and it goes straight to your Bag.",
          anchor: ".shop-detail-buy",
          tap: true,
          settle: 300,
        },
      ];
    },
  },
  {
    id: "forge",
    title: "The Forge",
    speaker: "smith",
    place: "forge",
    root: ".smith-screen",
    intro: "i-forge",
    gift: "forge",
    // No gear, nothing to explain: the Forge just opens, and the guide plays
    // on the first visit once the player owns a piece.
    when: (s) => totalItems(s) > 0,
    steps: (s) => {
      const services: GuideStep[] = [
        {
          text: "<b>Forge All</b>: every merge your gold can pay for, one after the other. I ask before I start.",
          anchor: ".smith-actions > .smith-service:first-child",
        },
        {
          text: `<b>Commission</b>: pick any basic piece you've found and I'll make you another, Uncommon. ${COMMISSION_PRICE.toLocaleString("en-US")} gold.`,
          anchor: ".smith-actions > .smith-service:last-child",
        },
      ];
      const pair = forgePair(s);
      if (!pair) {
        return [
          {
            text: "Your gear, by kind. <b>Two of the same</b> and a fee make one better: one star, two, three, then the next quality.",
            anchor: ".smith-section",
          },
          ...services,
        ];
      }
      return [
        {
          text: "Your gear, by kind. I've set aside <b>two of the same piece</b> for you. Tap it.",
          anchor: `.smith-cell[data-key="${pair}"]`,
          tap: true,
        },
        {
          text: "<b>Two of the same</b> and a fee make one better. This first one's on the house. Tap <b>Forge</b>.",
          anchor: ".smith-forge-btn",
          tap: true,
          settle: 350,
          wait: 6000,
        },
        {
          text: "One star became two. After three comes the next quality. Worn gear stays worn. From now on it can <b>fail</b>: the odds are under the next piece's stats.",
          anchor: `.smith-cell[data-key="${starUp(pair)}"]`,
          fallback: ".smith-section",
          settle: 900,
        },
        ...services,
      ];
    },
  },
  {
    id: "shelf",
    title: "The Compendium",
    place: "compendium",
    root: PLACES.compendium,
    when: (s) => !justTold(s),
    settle: 650,
    intro: "i-comp",
    steps: () => [
      {
        text: "My <b>Compendium</b>: a library that fills itself as you play. I only hold the quill.",
        anchor: ".athenaeum",
      },
      {
        text: "One book for each <b>dungeon</b>, and how many of its creatures I've recorded. Chained books open when you clear the dungeon before.",
        anchor: ".athenaeum-row:first-child .athenaeum-books",
      },
      {
        text: "I keep these four <b>close at hand</b>, always open to you: Heroes, Tendencies, Boons, and Arms & Relics.",
        anchor: ".athenaeum-row:last-child .shelf-book:nth-last-child(-n+4)",
        all: true,
      },
      {
        text: "Face a creature to sight it; slay it to record it. New pages pay gold after the battle. A finished dungeon book pays <b>250 gold and 2 shards</b>.",
        anchor: ".athenaeum-hint",
      },
    ],
  },
  {
    id: "cmd",
    title: "The War Table",
    place: "commander",
    root: ".cmd-head",
    intro: "i-cmd",
    steps: () => [
      {
        text: "This one is about you. Every battle earns Commander XP, and each level gives one talent point.",
        anchor: ".cmd-head",
      },
      {
        text: "Three branches: <b>Warlord</b> for offence, <b>Guardian</b> for defence, <b>Arcanist</b> for abilities.",
        anchor: ".cmd-branches",
      },
      {
        text: "Tap a talent to read it, then <b>Learn</b>. It helps every unit you own.",
        anchor: ".cmd-node",
        tap: true,
      },
      {
        text: "Put eight points in one branch to unlock its <b>battle spell</b>.",
        anchor: ".cmd-detail",
        settle: 250,
      },
    ],
  },
];

export const GUIDE_BY_ID: Record<string, GuideDef> = Object.fromEntries(
  GUIDES.map((g) => [g.id, g])
);

/** Who says a card, by its id: Grubbins at his counter, the smith at his
 *  forge, the Archivist everywhere else (the introductions on Home and the
 *  cards in a dungeon too). */
export const speakerOf = (id: string): Speaker =>
  GUIDE_BY_ID[id]?.speaker ?? "archivist";

// ---------------------------------------------------------------------------
// Introductions on Home
// ---------------------------------------------------------------------------

export interface IntroDef {
  id: string;
  /** The control on Home to ring. */
  anchor: string;
  text: (s: GuideSaveSlice) => string;
  ready: (s: GuideSaveSlice) => boolean;
  /** The guide it leads to. Absent (Arena, Endless) = seen when its control
   *  is tapped. */
  guide?: string;
}

/** In priority order: when several are ready the earliest goes first and the
 *  rest wait for later battles. */
export const INTROS: readonly IntroDef[] = [
  // The Nine Seals (meta/seals): the story goes before everything else.
  {
    id: "i-knock",
    anchor: ".pager-tab:nth-child(3)",
    text: () => "Wait. What have you got there? Bring that to my desk, in the <b>Compendium</b>. Now.",
    ready: (s) => !!s.seals && s.seals.round === "normal" && !s.seals.hero && knocking({ seals: s.seals, dungeons: s.dungeons }),
  },
  {
    // The story is told, and the book was shut again with nobody chosen.
    id: "i-lamp",
    anchor: ".pager-tab:nth-child(3)",
    text: () => "The <b>lamp</b> is still on my desk, and somebody has to carry it. Come to the <b>Compendium</b>.",
    ready: (s) => !!s.seals && s.seals.round === "normal" && !s.seals.hero && lampWaits({ seals: s.seals, dungeons: s.dungeons }),
  },
  {
    id: "i-back",
    anchor: ".pager-tab:nth-child(3)",
    text: () => "You came back up! Come to my desk in the <b>Compendium</b>. I want to hear all of it.",
    ready: (s) => !!s.seals && s.seals.round === "normal" && roundOver(s.seals),
  },
  {
    id: "i-knock-again",
    anchor: ".pager-tab:nth-child(3)",
    text: () => "The <b>knocking</b> is back. Come to my desk in the <b>Compendium</b>, and bring somebody else.",
    ready: (s) => !!s.seals && s.seals.round !== "normal" && !s.seals.hero,
  },
  {
    id: "i-stranger",
    anchor: ".gatehouse-hit.stranger",
    text: () => "There is a man leaning beside our <b>gate</b>. He was not there this morning.",
    ready: (s) => !!s.seals && strangerWaits(s.seals),
  },
  {
    id: "i-rise",
    anchor: ".pager-tab:nth-child(1)",
    guide: "rise",
    text: (s) => `Your <b>${getUnitDef(risesNow(s) ?? "knight").name}</b> has earned something. Open <b>Collection</b>.`,
    ready: (s) => seen(s, "unit") && risesNow(s) !== null,
  },
  {
    id: "i-warband",
    anchor: ".pager-tab:nth-child(1)",
    guide: "warband",
    text: () => "A good fight. I wrote it down. Open <b>Collection</b> to meet your warband.",
    ready: (s) => s.guides.battles >= 1,
  },
  {
    id: "i-gear",
    anchor: ".pager-tab:nth-child(1)",
    guide: "gear",
    text: () => "You have gear now. Open <b>Collection</b> and put it on someone.",
    ready: (s) => totalItems(s) > 0,
  },
  {
    id: "i-shop",
    anchor: ".gatehouse-hit.shop",
    guide: "shop",
    text: (s) =>
      s.guides.gifts.shop
        ? "<b>Grubbins</b> has a gift for you at his stall: your first piece is free."
        : "<b>Grubbins</b> sells gear at his stall. Take a look.",
    // With the gift it is worth a visit at once; without it, wait until the
    // player can afford the cheapest piece.
    ready: (s) =>
      s.guides.battles >= 2 && (s.guides.gifts.shop || s.gold >= 250),
  },
  {
    id: "i-forge",
    anchor: ".gatehouse-hit.forge",
    guide: "forge",
    text: (s) =>
      s.guides.gifts.forge
        ? "That gear can be made better. The <b>smith</b> will do your first forge for free."
        : "That gear can be made better. Pay the <b>smith</b> a visit.",
    ready: (s) => seen(s, "gear") && totalItems(s) > 0,
  },
  {
    id: "i-quests",
    anchor: ".gatehouse-hit.quests",
    guide: "quests",
    text: () => "There's work posted on the <b>board</b>. Take a look.",
    ready: (s) => s.guides.battles >= 3,
  },
  {
    id: "i-comp",
    anchor: ".pager-tab:nth-child(3)",
    guide: "shelf",
    text: () => "I have been writing down everything you fight. Come and read it in the <b>Compendium</b>.",
    ready: (s) => s.guides.battles >= 6,
  },
  {
    id: "i-cmd",
    anchor: ".profile-crest",
    guide: "cmd",
    text: () => "You've earned a <b>talent point</b>. Tap your crest to spend it.",
    ready: (s) => freeTalentPoints(s) > 0,
  },
  {
    id: "i-arena",
    anchor: ".gatehouse-hit.arena",
    text: () =>
      "Care for a rival? The <b>Arena</b> sets you against another warband for gold and a chest.",
    ready: (s) => s.guides.battles >= 7,
  },
  {
    id: "i-endless",
    anchor: ".gatehouse-hit.endless",
    text: () =>
      "The seal is broken. The <b>Endless</b> pit goes down as far as you can last. I never found the bottom.",
    ready: (s) =>
      (s.dungeons["depths"]?.highestClearedFloor ?? 0) >= ENDLESS_GATE_FLOOR,
  },
];

// ---------------------------------------------------------------------------
// Down the dungeon (the between-floor cards)
// ---------------------------------------------------------------------------

/** (The goblin's map speaks for itself: whoever holds it has just been told.) */
export type OmenSign = "safe" | "ominous" | "treasure";

export const DELVE = {
  floor: "delve-floor",
  chest: "delve-chest",
  paths: "delve-paths",
  lair: "delve-lair",
  hoard: "delve-hoard",
  sign: (o: OmenSign) => `sign-${o}`,
} as const;

export const DELVE_TEXT = {
  floor:
    "Floor cleared. <b>Continue Deeper</b> for the next one, or Return to Hub to stop. Your winnings are safe either way.",
  chest: "Your reward for the floor. <b>Tap the chest.</b>",
  pathsFirst:
    "Your warband heals at the fire. Now pick a way down: each sign shows what's that way.",
  pathsNew: "A sign you haven't met:",
  lair: "The boss is next. When <b>TAP</b> lights up over somebody, tap there, fast: it spoils the boss's move. Lose, and I still have ink.",
} as const;

/** One line per sign. Never mentions the hidden rare quarry: the signs are
 *  built so it cannot be seen coming. */
export const OMEN_TEXT: Record<OmenSign, string> = {
  safe: "<b>Safe road</b>: an ordinary floor.",
  ominous: "<b>Ominous path</b>: a tougher horde, a better chest.",
  treasure:
    "<b>Glinting treasure</b>: a better chest, or a room with no fight and three chests.",
};

const OMEN_ORDER: readonly OmenSign[] = ["safe", "ominous", "treasure"];

/** What the paths card says for the signs on screen: the first time, every
 *  sign shown; later, only a sign the player has not met. Null = no card. */
export function pathsCard(
  seenIds: readonly string[],
  onScreen: readonly string[]
): { head: string; signs: OmenSign[]; marks: string[] } | null {
  const fresh = OMEN_ORDER.filter(
    (o) => onScreen.includes(o) && !seenIds.includes(DELVE.sign(o))
  );
  if (fresh.length === 0) return null;
  const first = !seenIds.includes(DELVE.paths);
  return {
    head: first ? DELVE_TEXT.pathsFirst : DELVE_TEXT.pathsNew,
    signs: fresh,
    marks: [...(first ? [DELVE.paths] : []), ...fresh.map(DELVE.sign)],
  };
}

/** A new player's first choice of path offers one of each kind (data/
 *  encounters.showcaseOmens): true until the paths card has been shown. A
 *  save from before the guides has it seen, so veterans are never scripted. */
export const firstPathsOwed = (s: GuideSaveSlice): boolean =>
  !seen(s, DELVE.paths);

/** So many battles, and nobody is new to treasure rooms any more, whatever the save says
 *  (it only began to say so with the mimic). */
const HOARD_VETERAN = 10;
/** The first treasure room anybody walks into is what its sign says it is: no mimic, no
 *  goblin (data/roomSecrets). */
export const firstHoardOwed = (s: GuideSaveSlice): boolean =>
  !seen(s, DELVE.hoard) && s.guides.battles < HOARD_VETERAN;

/** A new player's chests always hold a piece of gear until they own one, so
 *  the Bag guide has something to equip (rollChest's forceItem). Stops with
 *  the first piece, or once Gear has been seen (every veteran). */
export const firstItemOwed = (s: GuideSaveSlice): boolean =>
  !seen(s, "gear") && totalItems(s) === 0;

const DELVE_IDS: readonly string[] = [
  DELVE.floor,
  DELVE.chest,
  DELVE.paths,
  DELVE.lair,
  DELVE.hoard,
  ...OMEN_ORDER.map(DELVE.sign),
];

/** What belongs to the story: nobody has had it before it happens to them. */
const STORY_IDS: readonly string[] = ["i-knock", "i-lamp", "lamp", "i-back", "i-knock-again", "i-stranger"];

/** Every id the save may hold. */
export const ALL_GUIDE_IDS: readonly string[] = [
  ...GUIDES.map((g) => g.id),
  ...INTROS.map((i) => i.id),
  ...DELVE_IDS,
];

// ---------------------------------------------------------------------------
// What to show
// ---------------------------------------------------------------------------

/** The one introduction to show on this visit to Home, or null. */
export function nextIntro(s: GuideSaveSlice): IntroDef | null {
  // First launch belongs to the Welcome pointers.
  if (!seen(s, "welcome")) return null;
  // One new thing per battle.
  if (s.guides.battles <= s.guides.introAt) return null;
  for (const intro of INTROS) {
    if (seen(s, intro.id)) continue;
    // Walked in by themselves: nothing left to introduce.
    if (intro.guide && seen(s, intro.guide)) continue;
    if (intro.ready(s)) return intro;
  }
  return null;
}

/** The guide to start now, or null. `present` answers "is this selector on
 *  screen"; `blocked` holds the places a guide already finished in this
 *  visit (one guide per visit); `lastDone` is the guide that finished most
 *  recently, which lets a guide that `follows` it start in a blocked place. */
export function nextGuide(
  s: GuideSaveSlice,
  present: (selector: string) => boolean,
  blocked: ReadonlySet<string>,
  lastDone: string | null = null
): GuideDef | null {
  const firstLaunch = !seen(s, "welcome");
  for (const g of GUIDES) {
    if (seen(s, g.id)) continue;
    // Until the first battle starts, nothing but the Welcome pointers.
    if (firstLaunch !== (g.firstLaunch === true)) continue;
    const runsOn = lastDone != null && g.follows?.includes(lastDone) === true;
    if (blocked.has(g.place) && !runsOn) continue;
    if (!present(g.root)) continue;
    if (g.when && !g.when(s)) continue;
    return g;
  }
  return null;
}

// ---------------------------------------------------------------------------
// Walking a guide (pure state machine)
// ---------------------------------------------------------------------------

export interface GuideRun {
  id: string;
  steps: GuideStep[];
  index: number;
  /** show = the card is up; wait = a try-it tap landed and the next step's
   *  control has not appeared yet. */
  phase: "show" | "wait";
  /** Taps on this step that led nowhere. */
  misses: number;
}

export type GuideEvent =
  | { kind: "next" } // the Next / Got it button (or a tap anywhere on an anyTap step)
  | { kind: "tapped" } // the ringed control was tapped
  | { kind: "arrived" } // the next step's control is on screen
  | { kind: "timeout"; anchorPresent: boolean } // waited long enough
  | { kind: "lost" }; // the place closed under the guide

export type GuideOutcome =
  | { run: GuideRun }
  | { done: "finished" | "aborted" };

export function startGuide(def: GuideDef, s: GuideSaveSlice): GuideOutcome {
  const steps = def.steps(s);
  if (steps.length === 0) return { done: "finished" };
  return { run: { id: def.id, steps, index: 0, phase: "show", misses: 0 } };
}

const advance = (run: GuideRun): GuideOutcome =>
  run.index >= run.steps.length - 1
    ? { done: "finished" }
    : { run: { ...run, index: run.index + 1, phase: "show", misses: 0 } };

/** A tap that leads nowhere is forgiven once; after that the guide moves on
 *  by itself, so a screen in an odd state can never trap the player in a
 *  guide that has no Skip. */
const MAX_MISSES = 1;

/** The most pages a step's `seek` turns to find what it talks about. */
export const MAX_SEEK = 9;

/** One event in, the next state out. Events that do not apply to the current
 *  state are no-ops (the same run comes back). There is no skip event. */
export function guideStep(run: GuideRun, event: GuideEvent): GuideOutcome {
  if (event.kind === "lost") return { done: "aborted" };
  const step = run.steps[run.index];
  if (run.phase === "show") {
    if (event.kind === "next") return advance(run);
    if (event.kind === "tapped" && step.tap) {
      // The last step's tap is the end of the guide.
      if (run.index >= run.steps.length - 1) return { done: "finished" };
      return { run: { ...run, phase: "wait" } };
    }
    return { run };
  }
  if (event.kind === "arrived") return advance(run);
  if (event.kind === "timeout") {
    if (event.anchorPresent && run.misses < MAX_MISSES) {
      return { run: { ...run, phase: "show", misses: run.misses + 1 } };
    }
    return advance(run);
  }
  return { run };
}

// ---------------------------------------------------------------------------
// Save folds (pure; GameStateContext binds them to setSave)
// ---------------------------------------------------------------------------

/** The Bag opens on its Weapons tab. When the player owns no weapon, the
 *  step that points at a piece first turns to the first tab that has one. */
function bagTabPre(s: GuideSaveSlice): Pick<GuideStep, "pre" | "settle"> {
  const held = new Set<string>();
  for (const [key, n] of Object.entries(s.items)) {
    const p = n > 0 ? parseItemKey(key) : null;
    if (p) held.add(p.line.slot);
  }
  const i = ITEM_SLOTS.findIndex((slot) => held.has(slot));
  if (i <= 0) return {};
  return { pre: [`.armoury-sheet-tabs > :nth-child(${i + 1})`], settle: 300 };
}

/** A brand-new player: nothing seen, every gift owed. */
export function freshGuides(): GuideSaveState {
  return {
    seen: [],
    battles: 0,
    introAt: -1,
    gifts: { quest: true, shop: true, forge: true },
    forgeGift: null,
  };
}

/** A save from before the guides existed: everything seen, nothing owed, so
 *  an existing player is never interrupted. */
export function veteranGuides(battles: number): GuideSaveState {
  const n = Number.isFinite(battles) ? Math.max(0, Math.floor(battles)) : 0;
  return {
    seen: ALL_GUIDE_IDS.filter((id) => !STORY_IDS.includes(id)),
    battles: n,
    introAt: n,
    gifts: { quest: false, shop: false, forge: false },
    forgeGift: null,
  };
}

/** Rebuild from untrusted data. Anything that is not an object reads as a
 *  veteran (never re-run the tutorial on a damaged save). */
export function sanitizeGuides(raw: unknown, battlesFallback = 0): GuideSaveState {
  if (!raw || typeof raw !== "object") return veteranGuides(battlesFallback);
  const r = raw as Partial<GuideSaveState>;
  const seenIds = Array.isArray(r.seen)
    ? ALL_GUIDE_IDS.filter((id) => (r.seen as unknown[]).includes(id))
    : [];
  const num = (v: unknown, min: number, fallback: number) => {
    const n = Number(v);
    return Number.isFinite(n) ? Math.max(min, Math.floor(n)) : fallback;
  };
  const battles = num(r.battles, 0, 0);
  const g = (r.gifts ?? {}) as Partial<GuideGifts>;
  const gift = parseItemKey(typeof r.forgeGift === "string" ? r.forgeGift : "");
  return {
    seen: seenIds,
    battles,
    introAt: Math.min(battles, num(r.introAt, -1, -1)),
    gifts: {
      quest: g.quest === true,
      shop: g.shop === true,
      forge: g.forge === true,
    },
    // Only ever a basic Rare ★ piece: the free merge can never be an Epic.
    forgeGift:
      gift &&
      gift.quality === "rare" &&
      gift.star === 1 &&
      FORGE_GIFT_LINES.includes(gift.lineId)
        ? (r.forgeGift as string)
        : null,
  };
}

/** Mark ids seen. Using up the CURRENT introduction (directly, or by its
 *  guide starting) spends this battle's slot. Same object back when nothing
 *  changes. */
export function withGuidesSeen<S extends GuideSaveSlice>(
  s: S,
  ids: readonly string[]
): S {
  const add = [...new Set(ids)].filter(
    (id) => ALL_GUIDE_IDS.includes(id) && !s.guides.seen.includes(id)
  );
  if (add.length === 0) return s;
  const current = nextIntro(s);
  const used =
    current != null &&
    (add.includes(current.id) ||
      (current.guide != null && add.includes(current.guide)));
  return {
    ...s,
    guides: {
      ...s.guides,
      seen: [...s.guides.seen, ...add],
      introAt: used ? s.guides.battles : s.guides.introAt,
    },
  };
}

/** The player came back to Home from a battle. */
export function withBattlePlayed<S extends GuideSaveSlice>(s: S): S {
  return { ...s, guides: { ...s.guides, battles: s.guides.battles + 1 } };
}

/** Pin Grubbins' already-finished welcome quest (once). */
export function withWelcomeQuest<S extends GuideSaveSlice>(s: S): S {
  if (!s.guides.gifts.quest) return s;
  const active = s.quests.active.some((q) => q.id === WELCOME_QUEST_ID)
    ? s.quests.active
    : [welcomeQuest(), ...s.quests.active];
  return {
    ...s,
    quests: { ...s.quests, active },
    guides: { ...s.guides, gifts: { ...s.guides.gifts, quest: false } },
  };
}

/** The smith hands over two copies of `lineId` at Rare ★ and waives the fee
 *  for merging them (once). The caller rolls `lineId` (RNG before the fold);
 *  anything but a basic line is refused. */
export function withForgeGift<S extends GuideSaveSlice>(s: S, lineId: string): S {
  if (!s.guides.gifts.forge || !FORGE_GIFT_LINES.includes(lineId)) return s;
  const key = makeItemKey(lineId, "rare", 1);
  return {
    ...s,
    items: { ...s.items, [key]: (s.items[key] ?? 0) + 2 },
    guides: {
      ...s.guides,
      forgeGift: key,
      gifts: { ...s.guides.gifts, forge: false },
    },
  };
}

/** Settings → Guides → Replay. Forgets that a guide (or all of them) was
 *  seen so it plays again on the next visit. Gifts are never re-armed, and
 *  the first-launch lock never comes back. */
export function withGuideReplay<S extends GuideSaveSlice>(
  s: S,
  id: string | "all"
): S {
  if (id === "all") {
    return {
      ...s,
      guides: {
        ...s.guides,
        seen: s.guides.seen.filter((x) => x === "welcome"),
        // Free this battle's slot so the first introduction shows at once.
        introAt: Math.min(s.guides.introAt, s.guides.battles - 1),
      },
    };
  }
  const def = GUIDE_BY_ID[id];
  if (!def || def.firstLaunch || !s.guides.seen.includes(id)) return s;
  return {
    ...s,
    guides: { ...s.guides, seen: s.guides.seen.filter((x) => x !== id) },
  };
}

/** The order Settings lists the guides in: the order a new player meets
 *  them, each place followed by its deeper guides. (GUIDES itself is in
 *  START order, which puts the deep ones first.) */
const REPLAY_ORDER = [
  "atlas2",
  "warband",
  "unit",
  "roster",
  "legend",
  "quests",
  "shop",
  "gear",
  "forge",
  "anvil",
  "lessons",
  "shelf",
  "book",
  "book-heroes",
  "book-tend",
  "book-boons",
  "book-items",
  "cmd",
];

/** The guides offered in Settings (everything but the first launch). */
export const REPLAYABLE_GUIDES: readonly GuideDef[] = GUIDES.filter(
  (g) => !g.firstLaunch && !g.noReplay
).sort((a, b) => {
  const at = (id: string) => {
    const i = REPLAY_ORDER.indexOf(id);
    return i < 0 ? REPLAY_ORDER.length : i;
  };
  return at(a.id) - at(b.id);
});

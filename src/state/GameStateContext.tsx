// ============================================================================
// GameStateContext
// React Context wrapping the persistent player save. This is the ONLY place
// React holds long-lived game data; the combat simulation deliberately lives
// outside React (see useBattleEngine) so re-renders never touch the sim.
// ============================================================================

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { wear } from "@/assets/wardrobe";
import type { Qualities } from "@/data/promotions";
import { addDeeds, promotable, promoteFold, roadOf } from "@/meta/promotion";
import { trialQualities } from "./trial";
import { withFound } from "@/meta/inventory";
import { withEverHeld } from "@/meta/materials";
import { canTeach, SMITH_RESPEC_GOLD, smithPoints, smithPointsSpent, tidyCracks } from "@/meta/smith";
import {
  DEFAULT_SAVE,
  loadSave,
  sanitizeUsername,
  withActiveDeck,
  withActiveWarband,
  writeSave,
  type PlayerSave,
} from "./persistence";
import { isAvatarUnlocked } from "@/meta/avatars";
import { earnedTitleIds } from "@/meta/bestiaryRewards";
import { UNLOCK_PRICES } from "@/meta/economy";
import { canEquip, giveItem } from "@/meta/inventory";
import {
  commissionFold,
  commissionManyFold,
  buyStarmetalFold,
  forgeAllFold,
  forgeFold,
  mendFold,
  salvageFold,
  type ForgeOutcome,
} from "@/meta/blacksmith";
import {
  applyShopPurchase,
  applyShopReroll,
  normalizeShopDay,
} from "@/meta/shop";
import {
  applyAbandonQuest,
  applyAcceptQuest,
  applyBoardRefresh,
  normalizeQuestBoard,
} from "@/meta/quests";
import {
  applyClaimDaily,
  applyClaimSagaStage,
  applyClaimWeekly,
  applyClaimWeeklySweep,
  normalizeSaga,
  normalizeWeekly,
  weeklyCtx,
  type CycleIdx,
} from "@/meta/questCycles";
import { resolvePendingPick } from "@/meta/rewards";
import {
  freshGuides,
  withBattlePlayed,
  withForgeGift,
  withGuideReplay,
  withGuidesSeen,
  withWelcomeQuest,
} from "@/meta/guides";
import {
  questForUnlock,
  QUEST_LOCKED_UNITS,
  DUNGEON_IDS,
} from "@/data/dungeons";
import {
  ITEM_LINES,
  ITEM_QUALITIES,
  MAX_STARS,
  makeItemKey,
  parseItemKey,
  type ItemKey,
} from "@/data/items";
import type { ItemSlot } from "@/types";
import { type BattleRewards, type ChestContent } from "@/meta/rewards";
import {
  applyBattleGrant,
  applyChestGrant,
  type BattleGrantCtx,
  turnKey,
} from "@/meta/battleGrant";
import { RIFT } from "@/data/rift";
import type { TierId } from "@/data/tiers";
import { chooseHero as chooseHeroFold, NINTH, payStranger as payStrangerFold, readBook as readBookFold, endRound as endRoundFold, takeLoot as takeLootFold, refuseStranger as refuseStrangerFold, risen } from "@/meta/seals";
import { applyStone, buyStone as buyStoneFold } from "@/meta/stones";
import type { StoneId } from "@/meta/economy";
import { keyAfterLoss } from "@/data/keys";
import { UNITS, DECKABLE_UNIT_IDS } from "@/data/units";
import {
  buyTalent,
  canBuyTalent,
  commanderLevelFromXp,
  pointsSpent,
  RESPEC_GOLD,
  spellsUnlocked,
  talentPointsForLevel,
  TALENTS_SHUT,
  type SpellId,
} from "@/meta/commander";

/** Local-only playtest cheats, exposed on the context as `dev`. This whole object
 *  is `undefined` in production builds (see the provider — the `import.meta.env.DEV`
 *  gate compiles to `false`, so Vite drops the body and DevPanel tree-shakes out),
 *  so the deployed site never carries a usable cheat. */
export interface DevCheats {
  /** Own every deckable unit and mark every quest-locked one buyable. */
  unlockAllUnits: () => void;
  addGold: (amount: number) => void;
  addShards: (amount: number) => void;
  addStarmetal: (amount: number) => void;
  /** Mark every dungeon fully cleared (unlocks themed dungeons + Endless). */
  unlockAllDungeons: () => void;
  /** Every dungeon open on Normal, Hard, Elite and with a key (marked beaten on all of them), and the
   *  Burning Rift open on all three, unbeaten: its story is still to come. */
  unlockAllModes: () => void;
  /** Mark every unit/monster defeated in the Compendium (full bestiary pages). */
  revealBestiary: () => void;
  /** Fill the Bag with a stack of every item (each line at every quality+star). */
  grantAllItems: () => void;
  /** A share of the way to its next quality (1: all of its milestones are there). */
  addDeeds: (unitId: string, share: number) => void;
  addHeart: () => void;
  /** So many of the nine seals broken, by the hero who carries the lamp or else the Knight:
   *  at 8 the stranger waits at the gate, at 9 the mountain is open. */
  breakSeals: (n: number) => void;
  /** Wipe back to a brand-new account (to retest the first-run flow). */
  resetSave: () => void;
  /** Forget every guide and re-arm the three gifts, keeping the rest of the
   *  save (to retest the new-player guides on a played account). */
  resetGuides: () => void;
}

interface GameStateValue {
  save: PlayerSave;
  /** Whom the player has promoted (and whom the dev panel tries out so). */
  qualities: Qualities;
  /** Whoever could go up a quality right now: a mark says so. */
  rising: string[];
  /** Up a quality, for its gold. No-op unless everything is done: meta/promotion. */
  promoteUnit: (unitId: string) => void;
  /** The Nine Seals (meta/seals): who carries the lamp, for good; the ninth seal bought from
   *  the stranger, for gold (null) or for a piece of gear; the black book read to its end. */
  chooseHero: (unitId: string) => void;
  payStranger: () => void;
  refuseStranger: () => void;
  /** The Archivist's piece for a difficulty that is done: any line there is, Legendary, one star. */
  takeLoot: (lineId: string) => void;
  endRound: () => void;
  readBook: () => void;
  /** The Fallen King has told his story on this difficulty. */
  hearKing: (tier: TierId, what: "kingHeard" | "kingLast") => void;
  /** Replace the ACTIVE warband (sanitized; `save.deck` mirrors it). */
  setDeck: (deck: string[]) => void;
  /** Switch to saved warband `index` (0..WARBAND_COUNT-1); no-op otherwise. */
  setActiveWarband: (index: number) => void;
  setUsername: (name: string) => void;
  /** Change the profile icon. No-op unless the avatar is unlocked. */
  setAvatar: (avatarId: string) => void;
  recordResult: (won: boolean) => void;
  /** Equip an earned title (or null to wear none). No-op unless the title is
   *  in the derived earned set — titles are never stored, only the choice is. */
  setTitle: (titleId: string | null) => void;
  /** Apply an already-computed reward bundle (gold, chest contents, Depths
   *  progress + milestone unlock on a first clear) in ONE atomic save write.
   *  Idempotence is the caller's job (BattleScreen's recordedRef); rolling
   *  happens before this call so the updater stays pure under StrictMode. */
  grantBattleRewards: (rewards: BattleRewards, ctx: BattleGrantCtx) => void;
  /** One chest of a treasure room, as it is opened. */
  grantChest: (contents: readonly ChestContent[], opts: { first: boolean; cycles: CycleIdx }) => void;
  /** Buy a locked unit with gold. No-op unless locked and affordable. */
  purchaseUnit: (unitId: string) => void;
  /** Equip an item on a unit (the key's slot type picks the slot; a same-slot
   *  swap frees its own reference first). No-op unless a copy is free. */
  equipItem: (defId: string, key: ItemKey) => void;
  /** Clear one of a unit's item slots. */
  unequipItem: (defId: string, slot: ItemSlot) => void;
  /** The Armoury bag: give `key` to an owned unit — a free copy, or MOVE it
   *  off its wearer when every copy is worn (meta/inventory.giveItem). */
  giveItemTo: (defId: string, key: ItemKey) => void;
  /** Forge two copies of `key` into the next star/quality, paying the
   *  gold/shard fee; `outcome` was rolled by the caller (rollForge), and
   *  `starmetal` spends a lump to be sure of it. No-op when blocked
   *  (copies/fee/cap) — the Forge disables the button with the reason, this is
   *  belt-and-braces. */
  forgeItems: (key: ItemKey, outcome: ForgeOutcome, starmetal?: boolean) => void;
  /** Melt one FREE (unequipped) copy of `key` into gold. No-op when blocked
   *  (invalid/none/equipped) — meta/blacksmith.salvageFold. */
  salvageItem: (key: ItemKey) => void;
  /** Pay gold to forge a chosen BASE-pool line at rare 1★ (no RNG; signature
   *  lines refused). No-op when blocked — meta/blacksmith.commissionFold. */
  commissionItem: (lineId: string) => void;
  /** Bulk-commission `qty` copies of a base line at once (qty clamped to what
   *  gold affords, atomic) — meta/blacksmith.commissionManyFold. */
  commissionItems: (lineId: string, qty: number, fine?: number) => void;
  /** Lift one cracked copy of `key` back up a step, for gold. No-op when blocked. */
  mendItem: (key: ItemKey) => void;
  /** Teach the smith one rank of a talent. No-op without a free point or an open row. */
  teachSmith: (talentId: string) => void;
  /** Take all his points back for SMITH_RESPEC_GOLD gold. */
  respecSmith: () => void;
  /** Chain every GOLD-only merge to fixpoint (shards never auto-spent). The
   *  Forge previews via planForgeAll first — meta/blacksmith.forgeAllFold. */
  forgeAll: (outcomes: readonly ForgeOutcome[]) => void;
  /** Buy one lump of Starmetal for STARMETAL_PRICE shards. No-op when short. */
  buyStarmetal: () => void;
  /** Buy one XP Stone (always in stock). No-op when short: meta/stones.buyStone. */
  buyStone: (stone: StoneId) => void;
  /** A run at a key has been left before its end: the key drops (data/keys). */
  dropKey: (dungeonId: string, from: number) => void;
  /** Use an XP Stone on a unit. No-op when it would do nothing: meta/stones.applyStone. */
  spendStone: (stone: StoneId, unitId: string) => void;
  /** Roll the shop's day forward (clears the Home FAB's "new stock" dot).
   *  Callers pass dayIndexLocal() — the impure edge stays outside the fold. */
  visitShop: (todayIdx: number) => void;
  /** Buy one shelf slot: gate → deduct gold → grant the item at 1★ → mark the
   *  slot sold. No-op when blocked (bought/broke) — meta/shop.applyShopPurchase. */
  purchaseShopItem: (todayIdx: number, slotIdx: number) => void;
  /** Pay to re-roll today's shelf (once, and only before the first buy). */
  rerollShop: (todayIdx: number) => void;
  /** Roll the quest board's day forward (clears the Home FAB's "new day" pip).
   *  Accepted quests always carry across the rollover. */
  visitQuestBoard: (todayIdx: number) => void;
  /** Accept a pinned notice into an active slot (max QUEST_ACTIVE_MAX). */
  acceptQuest: (todayIdx: number, noticeId: string) => void;
  /** Drop an accepted quest — no refund (the sheet confirms first). */
  abandonQuest: (questId: string) => void;
  /** Re-pin the un-accepted notices: first refresh of the day free, then
   *  QUEST_REFRESH_COST gold each. */
  refreshQuestBoard: (todayIdx: number) => void;
  /** Claim a completed quest: pays its gold + the pre-rolled chest contents
   *  (rolled in the sheet, RNG-before-fold like battle rewards) in one atomic
   *  write, steps the item-pity counter, and retires the quest. */
  claimQuest: (
    questId: string,
    chestContents: ChestContent[],
    cycles: CycleIdx
  ) => void;
  /** Roll the weekly contracts and the monthly saga forward (clears their
   *  "new period" pips). Rolling over discards unclaimed contract rewards. */
  visitQuestCycles: (weekIdx: number, monthIdx: number) => void;
  /** Claim a finished weekly contract: gold + the pre-rolled chest, and credit
   *  the saga's weekly_clears stage. */
  claimWeeklyQuest: (
    questId: string,
    chestContents: ChestContent[],
    cycles: CycleIdx
  ) => void;
  /** Collect the all-contracts-cleared sweep bonus (a Dragon's Hoard). */
  claimWeeklySweep: (chestContents: ChestContent[], cycles: CycleIdx) => void;
  /** Claim the saga's current stage. Non-final stages pay fixed gold/shards and
   *  ignore `chestContents`; the finale folds the pre-rolled Reliquary. */
  claimSagaStage: (cycles: CycleIdx, chestContents: ChestContent[]) => void;
  /** Keep `lineId` from the oldest pending Reliquary relic choice. */
  resolveRelicPick: (lineId: string) => void;
  /** Spend one commander talent point on a talent rank. No-op unless the
   *  point exists and the talent's tier gate is met — meta/commander. */
  spendTalentPoint: (talentId: string) => void;
  /** Refund every spent talent point for RESPEC_GOLD. No-op when nothing is
   *  spent or gold is short. Clears the equipped spell (nothing stays
   *  unlocked with zero points in). */
  respecTalents: () => void;
  /** Equip a commander spell (or null for none). No-op unless unlocked. */
  setEquippedSpell: (spellId: SpellId | null) => void;
  /** New-player guides (meta/guides): mark introductions / guides / dungeon
   *  cards as seen. Ids already seen (or unknown) are ignored. */
  markGuidesSeen: (ids: readonly string[]) => void;
  /** The player came back to Home from a battle — paces the introductions. */
  noteBattlePlayed: () => void;
  /** Settings → Guides: play a guide (or "all") again on the next visit.
   *  Never re-arms a gift. */
  replayGuide: (id: string) => void;
  /** The quest board guide's gift: pin Grubbins' finished welcome quest.
   *  No-op once given. */
  grantWelcomeQuest: () => void;
  /** The Forge guide's gift: two copies of `lineId` at Rare ★ whose merge is
   *  free. The caller rolls the line. No-op once given. */
  grantForgeGift: (lineId: string) => void;
  /** Local-only playtest cheats — `undefined` in production builds, so the live
   *  site never exposes them (see DevCheats + the DevPanel mount gate). */
  dev?: DevCheats;
}

const GameStateContext = createContext<GameStateValue | null>(null);

export function GameStateProvider({ children }: { children: ReactNode }) {
  const [save, setSaveRaw] = useState<PlayerSave>(() => loadSave());
  // Whatever a change brings into the bag is written down as found, or as held.
  const setSave = useCallback(
    (change: (s: PlayerSave) => PlayerSave) => setSaveRaw((s) => tidyCracks(withEverHeld(withFound(change(s))))),
    []
  );

  useEffect(() => {
    writeSave(save);
  }, [save]);

  // Before anything under here draws one of them.
  const qualities = useMemo<Qualities>(() => ({ ...save.unitQuality, ...trialQualities }), [save.unitQuality]);
  wear(qualities);
  const rising = useMemo(() => promotable({ ...save, unitQuality: qualities }), [save, qualities]);
  const promoteUnit = (unitId: string) => setSave((s) => promoteFold(s, unitId));
  const chooseHero = (unitId: string) => setSave((s) => chooseHeroFold(s, unitId));
  const payStranger = () => setSave((s) => payStrangerFold(s));
  const refuseStranger = () => setSave(refuseStrangerFold);
  const takeLoot = (lineId: string) => setSave((s) => takeLootFold(s, lineId));
  const endRound = () => setSave(endRoundFold);
  const readBook = () => setSave(readBookFold);
  const hearKing = (tier: TierId, what: "kingHeard" | "kingLast") => setSave((s) => (s[what].includes(tier) ? s : { ...s, [what]: [...s[what], tier] }));

  // Belt-and-braces: the deck ⊆ unlocked invariant is enforced at the state
  // boundary, not just in the UI.
  // `deck` mirrors the active warband; both helpers write the two together.
  const setDeck = (deck: string[]) => setSave((s) => withActiveDeck(s, deck));
  const setActiveWarband = (index: number) =>
    setSave((s) => withActiveWarband(s, index));
  // Commit point for name edits: the sheet passes raw input; sanitize lives
  // here (and in migrateSave) so no unclean name can reach the save file.
  // Empty/whitespace input keeps the current name.
  const setUsername = (username: string) =>
    setSave((s) => ({ ...s, username: sanitizeUsername(username, s.username) }));
  const setAvatar = (avatarId: string) =>
    setSave((s) =>
      isAvatarUnlocked(avatarId, s.unlockedUnits) ? { ...s, avatarId } : s
    );
  const recordResult = (won: boolean) =>
    setSave((s) => ({
      ...s,
      wins: s.wins + (won ? 1 : 0),
      losses: s.losses + (won ? 0 : 1),
    }));
  // Compendium reveals are NOT recorded here — they fold inside
  // grantBattleRewards, so a reveal and the discovery gold it pays land in one
  // atomic write (meta/battleGrant).
  const setTitle = (titleId: string | null) =>
    setSave((s) =>
      titleId === null || earnedTitleIds(s.bestiary, s.monsterKills).includes(titleId)
        ? { ...s, title: titleId }
        : s
    );

  // One atomic fold per battle: gold + chest gold + unlock drops + Depths
  // progress + milestone all land in a single setSave, so a crash can never
  // persist half a grant. The fold is pure (StrictMode runs it twice in dev) —
  // every random roll already happened in computeBattleRewards.
  const grantBattleRewards = (rewards: BattleRewards, ctx: BattleGrantCtx) =>
    setSave((s) => applyBattleGrant(s, rewards, ctx));

  const grantChest: GameStateValue["grantChest"] = (contents, opts) =>
    setSave((s) => applyChestGrant(s, contents, opts));

  const purchaseUnit = (unitId: string) =>
    setSave((s) => {
      const def = UNITS[unitId];
      if (!def || s.unlockedUnits.includes(unitId)) return s;
      // Quest-locked units can't be bought until their rare-spawn quest is done,
      // and then only at the quest's discounted price. Everything else uses the
      // standard rarity price.
      const quest = questForUnlock(unitId);
      if (quest && !s.questUnlocks.includes(unitId)) return s;
      const price = quest ? quest.price : UNLOCK_PRICES[def.rarity];
      if (s.gold < price) return s;
      return {
        ...s,
        gold: s.gold - price,
        unlockedUnits: [...s.unlockedUnits, unitId],
      };
    });

  // ---- items — every fold is pure (StrictMode-safe) and preserves the
  // references ≤ counts invariant via meta/inventory. ------------------------
  const equipItem = (defId: string, key: ItemKey) =>
    setSave((s) => {
      const p = parseItemKey(key);
      if (!p || !UNITS[defId]) return s;
      if (!s.unlockedUnits.includes(defId)) return s;
      if (!canEquip(s, defId, key)) return s;
      return {
        ...s,
        loadouts: {
          ...s.loadouts,
          [defId]: { ...s.loadouts[defId], [p.line.slot]: key },
        },
      };
    });

  // The Armoury bag's item-first equip: a free copy if there is one, else the
  // copy MOVES off its current wearer in the same write (meta/inventory).
  const giveItemTo = (defId: string, key: ItemKey) =>
    setSave((s) => {
      if (!UNITS[defId] || !s.unlockedUnits.includes(defId)) return s;
      const out = giveItem(s, defId, key);
      return out ? { ...s, loadouts: out.loadouts } : s;
    });

  const unequipItem = (defId: string, slot: ItemSlot) =>
    setSave((s) => {
      const current = s.loadouts[defId];
      if (!current?.[slot]) return s;
      const next = { ...current };
      delete next[slot];
      const loadouts = { ...s.loadouts };
      if (next.weapon || next.armor || next.trinket) loadouts[defId] = next;
      else delete loadouts[defId];
      return { ...s, loadouts };
    });

  const forgeItems = (key: ItemKey, outcome: ForgeOutcome, starmetal = false) =>
    setSave((s) => {
      const folded = forgeFold(s, key, outcome, starmetal);
      if (folded === (s as typeof folded)) return s;
      return {
        ...s,
        items: folded.items,
        loadouts: folded.loadouts,
        gold: folded.gold,
        soulShards: folded.soulShards,
        starmetal: folded.starmetal ?? s.starmetal,
        smith: folded.smith ?? s.smith,
        // The guides' free first forge is spent by this merge.
        guides:
          s.guides.forgeGift === key
            ? { ...s.guides, forgeGift: null }
            : s.guides,
      };
    });
  const buyStarmetal = () => setSave((s) => buyStarmetalFold(s));
  const buyStone = (stone: StoneId) => setSave((s) => buyStoneFold(s, stone));
  const dropKey = (dungeonId: string, from: number) => setSave((s) => ({ ...s, dungeons: turnKey(s.dungeons, dungeonId, keyAfterLoss(from)) }));
  const spendStone = (stone: StoneId, unitId: string) => setSave((s) => applyStone(s, stone, unitId));

  // ---- blacksmith — folds live in meta/blacksmith (pure, StrictMode-safe,
  // luck is rolled by the screen and passed in); these wrappers only bind them.
  const salvageItem = (key: ItemKey) => setSave((s) => salvageFold(s, key));
  const commissionItem = (lineId: string) =>
    setSave((s) => commissionFold(s, lineId));
  const commissionItems = (lineId: string, qty: number, fine = 0) =>
    setSave((s) => commissionManyFold(s, lineId, qty, fine));
  const mendItem = (key: ItemKey) => setSave((s) => mendFold(s, key));
  const teachSmith = (talentId: string) =>
    setSave((s) => (canTeach(s.smith.talents, talentId, smithPoints(s.smith.xp)) ? { ...s, smith: { ...s.smith, talents: { ...s.smith.talents, [talentId]: (s.smith.talents[talentId] ?? 0) + 1 } } } : s));
  const respecSmith = () =>
    setSave((s) => (smithPointsSpent(s.smith.talents) === 0 || s.gold < SMITH_RESPEC_GOLD ? s : { ...s, gold: s.gold - SMITH_RESPEC_GOLD, smith: { ...s.smith, talents: {} } }));
  const forgeAll = (outcomes: readonly ForgeOutcome[]) => setSave((s) => forgeAllFold(s, outcomes));

  // ---- shop — the folds live in meta/shop (pure, StrictMode-safe); these
  // wrappers only bind them to setSave. ------------------------------------
  const visitShop = (todayIdx: number) =>
    setSave((s) => {
      const shop = normalizeShopDay(s.shop, todayIdx);
      return shop === s.shop ? s : { ...s, shop };
    });
  const purchaseShopItem = (todayIdx: number, slotIdx: number) =>
    setSave((s) => applyShopPurchase(s, todayIdx, slotIdx));
  const rerollShop = (todayIdx: number) =>
    setSave((s) => applyShopReroll(s, todayIdx));

  // ---- quest board — folds live in meta/quests (pure, StrictMode-safe);
  // these wrappers only bind them to setSave. ------------------------------
  const visitQuestBoard = (todayIdx: number) =>
    setSave((s) => {
      const quests = normalizeQuestBoard(s.quests, todayIdx);
      return quests === s.quests ? s : { ...s, quests };
    });
  const acceptQuest = (todayIdx: number, noticeId: string) =>
    setSave((s) => applyAcceptQuest(s, todayIdx, noticeId));
  const abandonQuest = (questId: string) =>
    setSave((s) => applyAbandonQuest(s, questId));
  const refreshQuestBoard = (todayIdx: number) =>
    setSave((s) => applyBoardRefresh(s, todayIdx));
  // The chest was rolled in the sheet BEFORE this fold (grant-then-reveal),
  // so the updater stays pure; the active-quest gate makes re-runs no-op.
  const claimQuest = (
    questId: string,
    chestContents: ChestContent[],
    cycles: CycleIdx
  ) => setSave((s) => applyClaimDaily(s, questId, chestContents, cycles));

  // ---- weekly contracts + monthly saga — folds live in meta/questCycles.
  // Same discipline: chests are rolled in the sheet before the fold, and every
  // fold re-derives its gate from the normalized state.
  const visitQuestCycles = (weekIdx: number, monthIdx: number) =>
    setSave((s) => {
      const weeklyQuests = normalizeWeekly(
        s.weeklyQuests,
        weekIdx,
        weeklyCtx(s)
      );
      const monthlySaga = normalizeSaga(s.monthlySaga, monthIdx);
      return weeklyQuests === s.weeklyQuests && monthlySaga === s.monthlySaga
        ? s
        : { ...s, weeklyQuests, monthlySaga };
    });
  const claimWeeklyQuest = (
    questId: string,
    chestContents: ChestContent[],
    cycles: CycleIdx
  ) => setSave((s) => applyClaimWeekly(s, questId, chestContents, cycles));
  const claimWeeklySweep = (
    chestContents: ChestContent[],
    cycles: CycleIdx
  ) => setSave((s) => applyClaimWeeklySweep(s, chestContents, cycles));
  const claimSagaStage = (cycles: CycleIdx, chestContents: ChestContent[]) =>
    setSave((s) => applyClaimSagaStage(s, cycles, chestContents));
  const resolveRelicPick = (lineId: string) =>
    setSave((s) => resolvePendingPick(s, lineId));

  // ---- commander — the tree rules live in meta/commander (pure); these
  // wrappers bind them to setSave. Points are always DERIVED from the level.
  // While the talents are shut (TALENTS_SHUT) none of the three does anything.
  const spendTalentPoint = (talentId: string) =>
    setSave((s) => {
      const points = talentPointsForLevel(commanderLevelFromXp(s.commanderXp));
      if (TALENTS_SHUT || !canBuyTalent(s.talents, talentId, points)) return s;
      return { ...s, talents: buyTalent(s.talents, talentId) };
    });
  const respecTalents = () =>
    setSave((s) => {
      if (TALENTS_SHUT || pointsSpent(s.talents) === 0 || s.gold < RESPEC_GOLD) return s;
      return { ...s, gold: s.gold - RESPEC_GOLD, talents: {}, equippedSpell: null };
    });
  const setEquippedSpell = (spellId: SpellId | null) =>
    setSave((s) =>
      !TALENTS_SHUT && (spellId === null || spellsUnlocked(s.talents).includes(spellId))
        ? { ...s, equippedSpell: spellId }
        : s
    );

  // ---- new-player guides — folds live in meta/guides (pure, StrictMode-
  // safe: each is a no-op from the already-applied state, except the battle
  // counter, which its caller fires from an event handler, never a render).
  // useCallback because GuideLayer keeps these in effect dependencies.
  const markGuidesSeen = useCallback(
    (ids: readonly string[]) => setSave((s) => withGuidesSeen(s, ids)),
    []
  );
  const noteBattlePlayed = useCallback(
    () => setSave((s) => withBattlePlayed(s)),
    []
  );
  const replayGuide = useCallback(
    (id: string) => setSave((s) => withGuideReplay(s, id)),
    []
  );
  const grantWelcomeQuest = useCallback(
    () => setSave((s) => withWelcomeQuest(s)),
    []
  );
  const grantForgeGift = useCallback(
    (lineId: string) => setSave((s) => withForgeGift(s, lineId)),
    []
  );

  // ---- dev cheats (LOCAL ONLY) — the entire object is undefined in production.
  // `import.meta.env.DEV` is statically `false` in `vite build`, so this ternary
  // folds to `undefined`, the closures below are dropped, and DevPanel (mounted
  // behind the same gate) tree-shakes out. Nothing here reaches the live site.
  const dev: DevCheats | undefined = import.meta.env.DEV
    ? {
        unlockAllUnits: () =>
          setSave((s) => ({
            ...s,
            unlockedUnits: [...new Set([...s.unlockedUnits, ...DECKABLE_UNIT_IDS])],
            questUnlocks: [...new Set([...s.questUnlocks, ...QUEST_LOCKED_UNITS])],
          })),
        addGold: (amount) =>
          setSave((s) => ({ ...s, gold: Math.max(0, s.gold + amount) })),
        addShards: (amount) =>
          setSave((s) => ({ ...s, soulShards: Math.max(0, s.soulShards + amount) })),
        addStarmetal: (amount) =>
          setSave((s) => ({ ...s, starmetal: Math.max(0, s.starmetal + amount) })),
        unlockAllDungeons: () =>
          setSave((s) => {
            const dungeons = { ...s.dungeons };
            for (const id of DUNGEON_IDS) dungeons[id] = { ...dungeons[id], highestClearedFloor: 99 };
            return { ...s, dungeons };
          }),
        unlockAllModes: () =>
          setSave((s) => {
            const dungeons = { ...s.dungeons };
            for (const id of DUNGEON_IDS) dungeons[id] = { ...dungeons[id], highestClearedFloor: 99, clearedTiers: { hard: true, elite: true } };
            dungeons[RIFT.id] = { ...(dungeons[RIFT.id] ?? { highestClearedFloor: 0 }), open: "elite" };
            return { ...s, dungeons };
          }),
        revealBestiary: () =>
          setSave((s) => ({
            ...s,
            bestiary: Object.fromEntries(
              Object.keys(UNITS).map((id) => [
                id,
                { encountered: true, defeated: true },
              ])
            ),
          })),
        grantAllItems: () =>
          setSave((s) => {
            // A stack of every (line, quality, star) triple. `max` keeps it
            // idempotent (re-clicking never shrinks a stack you built by play)
            // and can't break the references-<=-count invariant, since it only
            // ever raises counts. 9 is plenty to equip across a deck + merge.
            const COPIES = 9;
            const items = { ...s.items };
            for (const lineId of Object.keys(ITEM_LINES)) {
              for (const quality of ITEM_QUALITIES) {
                for (let star = 1; star <= MAX_STARS; star++) {
                  const key = makeItemKey(lineId, quality, star);
                  items[key] = Math.max(items[key] ?? 0, COPIES);
                }
              }
            }
            return { ...s, items };
          }),
        addDeeds: (id, share) => setSave((s) => ({
          ...s, deeds: addDeeds(s.deeds, { [id]: Object.fromEntries((roadOf(s, id)?.deeds ?? []).map((d) => [d.deed, Math.ceil(d.need * share)])) }),
        })),
        addHeart: () => setSave((s) => ({ ...s, hearts: { ...s.hearts, held: s.hearts.held + 1 } })),
        breakSeals: (n) => setSave((s) => risen({
          ...s,
          seals: { ...s.seals, hero: s.seals.hero ?? "knight", broken: [...DUNGEON_IDS.filter((id) => id !== NINTH), NINTH].slice(0, n), sold: n >= 8, ninth: n > 8 ? "won" : null, kingFell: false, done: false, taken: s.seals.before.length },
        })),
        resetSave: () => setSave(() => structuredClone(DEFAULT_SAVE)),
        resetGuides: () =>
          setSave((s) => ({ ...s, guides: freshGuides() })),
      }
    : undefined;

  return (
    <GameStateContext.Provider
      value={{
        save,
        qualities,
        rising,
        promoteUnit,
        chooseHero,
        payStranger,
        refuseStranger,
        takeLoot,
        endRound,
        readBook,
        hearKing,
        setDeck,
        setActiveWarband,
        setUsername,
        setAvatar,
        recordResult,
        setTitle,
        grantBattleRewards,
        grantChest,
        purchaseUnit,
        equipItem,
        unequipItem,
        giveItemTo,
        forgeItems,
        buyStarmetal,
        buyStone,
        spendStone,
        dropKey,
        salvageItem,
        commissionItem,
        commissionItems,
        mendItem,
        teachSmith,
        respecSmith,
        forgeAll,
        visitShop,
        purchaseShopItem,
        rerollShop,
        visitQuestBoard,
        acceptQuest,
        abandonQuest,
        refreshQuestBoard,
        claimQuest,
        visitQuestCycles,
        claimWeeklyQuest,
        claimWeeklySweep,
        claimSagaStage,
        resolveRelicPick,
        spendTalentPoint,
        respecTalents,
        setEquippedSpell,
        markGuidesSeen,
        noteBattlePlayed,
        replayGuide,
        grantWelcomeQuest,
        grantForgeGift,
        dev,
      }}
    >
      {children}
    </GameStateContext.Provider>
  );
}

export function useGameState(): GameStateValue {
  const ctx = useContext(GameStateContext);
  if (!ctx)
    throw new Error("useGameState must be used within GameStateProvider");
  return ctx;
}

export { DEFAULT_SAVE };

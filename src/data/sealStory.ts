// ============================================================================
// The Nine Seals, in words (docs/road-to-legendary-plan.md): what every boss says to
// the hero who has come for the seal under him, as he comes in and as he falls, what
// the man at the gate says, and the chapters of the black book. It is told once on every
// difficulty, and each time it goes on: on Normal the King falls into his own fire, on Hard
// he climbs back out of it as big as he ever was, on Elite all of it waits. No rules here: those are
// meta/seals; how a chapter is laid out, components/compendium/blackBook.
// ============================================================================
import type { TierId } from "./tiers";

/** Under the Rogue's Den there is no seal any more: its king has sold it. */
export const NINTH = "rogues_den";

interface Lines {
  /** On his banner, while his seal is whole and the hero is there. */
  meets: string;
  /** As he falls and it breaks. */
  falls: string;
}
const FIRST_LINES: Readonly<Record<string, Lines>> = {
  depths: { meets: "So hungry. But I ate a thing that will not go down.", falls: "I swallowed it, so nobody would find it. Now you have cut me open." },
  bonefields: { meets: "We are many. We are the lock.", falls: "Many hands hold this door. You cut them all." },
  wilds: { meets: "Go back, little lamp. We only bite to warn.", falls: "The pack did not hunt you. The pack kept you away." },
  overgrowth: { meets: "I have slept on it for an age. Let it lie.", falls: "My roots went deep for a reason. Do you feel it pull?" },
  sealed_vault: { meets: "WARD HOLDS. YOUR NAME IS NOT ON THE LIST.", falls: "WARD FAILING. WARDEN FAILING. RUN." },
  deep_forge: { meets: "The fire must not go out. Not for you. Not for anybody.", falls: "The fire was never for swords. It was to keep the iron hot on his chains." },
  eclipse_spire: { meets: "I hold the dark up here, so that he stays asleep down there.", falls: "I took the sun from you so he would sleep. Now he wakes." },
  fallen_cathedral: { meets: "They call me fallen. Nobody asks what I am standing in front of.", falls: "I fell so that I could stand in front of this door. Who will stand here now?" },
  [NINTH]: { meets: "A seal? You came all this way for my old paperweight?", falls: "The seal? Ha. I sold it... to a man with half a face." },
};
/** They know you by now. */
const SECOND_LINES: Readonly<Record<string, Lines>> = {
  depths: { meets: "You again. I was only just full.", falls: "It came back into my belly by itself. Do you see what that means?" },
  bonefields: { meets: "They sewed us together again. Tighter.", falls: "Every hand was holding on. Every one." },
  wilds: { meets: "We bit to warn you once. We do not warn twice.", falls: "The pack can smell him now. So will you." },
  overgrowth: { meets: "You woke me. I cannot get back to sleep.", falls: "Something is pulling at my roots. From below." },
  sealed_vault: { meets: "WARD REPAIRED. YOUR NAME IS ON THE LIST NOW.", falls: "LIST EMPTY. NOBODY LEFT TO CALL." },
  deep_forge: { meets: "His chains are cooling. You did that.", falls: "Cold iron breaks. Remember that I said it." },
  eclipse_spire: { meets: "He woke. I had to begin the night all over again.", falls: "Twice you have let the sun in. He likes it." },
  fallen_cathedral: { meets: "I have stood up again. Somebody has to.", falls: "He did not die when he fell. I should know about falling." },
  [NINTH]: { meets: "Still looking for that paperweight?", falls: "Sold it. Again! Same man. He paid me twice." },
};
/** …and they know that this is the last time. */
const LAST_LINES: Readonly<Record<string, Lines>> = {
  depths: { meets: "No more hunger. Only him.", falls: "It is so quiet in me now. Thank you." },
  bonefields: { meets: "We are many. We are tired. We are still the lock.", falls: "Let go, he says. So we let go." },
  wilds: { meets: "There is no pack left. Only teeth.", falls: "Run, little lamp. We would have." },
  overgrowth: { meets: "I have no leaves left to lose.", falls: "I was a forest once. In the end I was only in his way." },
  sealed_vault: { meets: "LAST WARD. LAST WARNING.", falls: "NO WARDS LEFT. GOOD LUCK." },
  deep_forge: { meets: "One fire left. It is in me.", falls: "Then let it go out. I am so tired of the heat." },
  eclipse_spire: { meets: "This is the last darkness I have.", falls: "No sun and no shadow will help you down there." },
  fallen_cathedral: { meets: "Heaven will not come. I asked.", falls: "Now you stand in front of the door. You will see." },
  [NINTH]: { meets: "You do know that he always comes back for it?", falls: "Of course I sold it. What would I want with the end of the world?" },
};
export const BOSS_LINES: Readonly<Record<TierId, Readonly<Record<string, Lines>>>> = { normal: FIRST_LINES, hard: SECOND_LINES, elite: LAST_LINES };

/** What the Fallen King's own servant says. Nobody knows who he is before he throws his cloak
 *  open: until then he is a stranger. */
export const HAND_NAME = "The King's Hand";
const AT_FIRST = {
  /** While other seals are still whole: he is early. */
  early: "You are looking for this. Break the others first. I can wait. I am very good at it.",
  /** All eight are broken. */
  deal: "Eight down. And the ninth is in my pocket. Pay me, or take it from me.",
  /** Paid: he goes. */
  paid: "A pleasure. Do not be late. He hates to be kept waiting.",
  /** Refused: he comes away from the wall. */
  refused: "I hoped you would say that.",
  meets: "He is my king. You are only the key.",
  falls: "Good. Open it. He has been counting the days.",
  /** The next time, after he has won. */
  again: "Back on your feet? Good. Once more.",
  /** He is refused by a band without the hero. */
  lamp: "I only fight the one with the lamp. Bring me the {hero}.",
};
export const STRANGER: Readonly<Record<TierId, typeof AT_FIRST>> = {
  normal: AT_FIRST,
  hard: {
    ...AT_FIRST,
    early: "You know how this goes. Eight first. Then we talk.",
    deal: "Eight down, and here we are again. My price has not changed.",
    paid: "You are learning. He will be so pleased to see you.",
    refused: "I was hoping for that. I have been practising.",
    meets: "He fell. I came to pick up the pieces.",
    falls: "He is bigger now. You will see.",
  },
  elite: {
    ...AT_FIRST,
    early: "Eight more. I will miss these little talks.",
    deal: "The last time, I promise. You know my price.",
    paid: "Goodbye, then. One of us will not see the morning.",
    refused: "At last. I never liked taking gold.",
    meets: "No more games. Well. One more.",
    falls: "He has been counting the days. So have I.",
  },
};

/** The first seal lies on the Archivist's desk (keep/KeepSeal), and he had not seen that coming. One
 *  card each; after the last of them the black book opens. Nobody has told the player anything
 *  before this, and nobody says a word of it here (the user, 2027-01-01). That the one with the lamp becomes
 *  Legendary is told when it is given (LAMP, and the guide `lamp`); that there is a Legendary piece
 *  of gear at the end of it is told nowhere before he holds it out. */
export const FOUND = [
  "Put that down. Slowly. Where did you get it?",
  "Out of the Bloater? All this time, it was in his belly?",
  "That is a seal. There were nine of them. I was there when they were made, and I was told that nothing on earth could break one.",
  "You don't know what they were holding shut, do you? No. I made sure that nobody would.",
  "Sit down. I have not opened this book in a hundred years. Turn the pages, and I will tell you all of it. Then I need one of your four.",
] as const;
/** …and on the card of the boss it came out of. */
export const FOUND_SAYS = { stamp: "Found: a broken seal", note: "The Archivist will want to see this." } as const;

/** The black book, chapter by chapter. `art` is its picture (components/keep/sceneSheet).
 *  `{hero}` is whoever carries the lamp, `{last}` whoever did the time before, `{first}` on
 *  Normal. */
export interface Chapter {
  id: string;
  heading: string;
  art: string;
  text: string;
}
export const CHAPTERS = {
  // What the Archivist has to tell before anybody goes: the King, and how it went wrong. Once, on
  // Normal. (The King tells it too, from his side: data/kingStory.)
  king: {
    id: "king", heading: "The King", art: "nine_king",
    text: "This keep had a king once, and a good one. He knew every soldier by name. Then the war came and took the names, one after the other. In the last winter it took the queen.",
  },
  fire: {
    id: "fire", heading: "The Fire", art: "nine_fire",
    text: "We were losing. So he took a lamp, went down under the mountain alone, and asked the fire for help. It said yes. By morning there was no enemy left, only ash, and we rang every bell.",
  },
  burns: {
    id: "burns", heading: "What Came Back", art: "nine_burns",
    text: "But the fire had come up with him, and it would not go back down. Whatever he touched, burned. His son ran to him and took his hand. I still hear it.",
  },
  chain: {
    id: "chain", heading: "The Chain", art: "nine_chain",
    text: "So we chained him to his own throne, deep under the mountain, and called it mercy. He did not fight us. He only asked when we would come back for him. That was a hundred years ago.",
  },
  names: {
    id: "names", heading: "Nine Names", art: "nine_names",
    text: "Nine seals hold that chain shut. Here stood nine names, whoever was to keep them, and somebody has scratched out every one with a knife. Under them, in my own hand: do not look for them.",
  },
  knock: {
    id: "knock", heading: "The Knocking", art: "nine_knock",
    text: "Now one seal is broken. Be quiet for a moment. Nine slow knocks, far down, then nothing. Monsters are sitting on the other eight. Somebody has to go down with a lamp and clear them out.",
  },
  jailers: {
    id: "jailers", heading: "The Jailers", art: "nine_jailers",
    text: "I can read three of the names again. They were jailers. Each one held a link of the same chain, and on the end of it sat our king.",
  },
  guards: {
    id: "guards", heading: "What We Did", art: "nine_guards",
    text: "Those things in the dungeons were never the monsters. They were the guards. I sent the {hero} down to kill them one by one, and there is nobody left to put back.",
  },
  stranger: {
    id: "stranger", heading: "Half a Face", art: "nine_stranger",
    text: "There is a man leaning beside our gate. He throws a stone into the air and catches it. I know that stone. I wish I did not know the man.",
  },
  rift: {
    id: "rift", heading: "The Mountain", art: "nine_rift",
    text: "The last lock is open, and what was in it has gone into the {hero}. The mountain is open too. The Fallen King is awake. Everything that ever crawled out of a dungeon crawled out for him. Go in, and end it.",
  },
  throne: {
    id: "throne", heading: "The Empty Throne", art: "nine_throne",
    text: "It is quiet under the dungeons. I sat up all night to be sure. No knocking.",
  },
  hero: {
    id: "hero", heading: "The Tenth Name", art: "nine_hero",
    text: "I have written a new name under the nine. {hero}. This one stays.",
  },
} as const satisfies Record<string, Chapter>;
export type ChapterId = keyof typeof CHAPTERS;
/** Told once, before anybody goes. */
export const TALE = ["king", "fire", "burns", "chain"] as const satisfies readonly ChapterId[];
type TaleId = (typeof TALE)[number];
const isTale = (id: ChapterId): id is TaleId => (TALE as readonly string[]).includes(id);
/** What stands there on the other difficulties. */
const LATER: Readonly<Record<Exclude<TierId, "normal">, Readonly<Record<Exclude<ChapterId, TaleId>, string>>>> = {
  hard: {
    names: "The names are back, all nine, written over the scratches. Under them is the one I wrote myself: {last}. It has gone pale.",
    knock: "It was quiet for three nights. Then it began again, slower, and from much deeper. The locks have shut themselves. He fell a long way, and he is climbing.",
    jailers: "Three locks are open. The jailers were back at their posts, as if you had never been there. They say he was lighter when he fell.",
    guards: "Eight of them dead a second time, and not one of them looked surprised. I asked the {hero} what that means. I got no answer.",
    stranger: "He is back at our gate, leaning where he leaned before, throwing the same stone. Whatever you did to him the last time, he does not seem to mind.",
    rift: "The ninth lock is open, and the {hero} has what was in it. Beat the King again. Then do not put your sword away. That chain was the only thing that kept him small, and it will not hold another fall.",
    throne: "I went to look at the hole myself. It is full of ash, and in the ash lies a chain. I counted its links. Most of them are missing.",
    hero: "Two names under the nine now. {last}, and {hero}. I have left room for one more. I hope I never need it.",
  },
  elite: {
    names: "Nine names, cut so deep that they go through the page. Under them stand my own two, {first} and {last}. Nobody has touched those.",
    knock: "It is not knocking any more. It is pulling, and the whole keep moves with it. What you burned down there was only as much of him as fitted through the door.",
    jailers: "Three locks are open. The jailers fight like people who know that nobody will stand there after them.",
    guards: "The guards are dead for good this time. I can feel the floor lean towards the hole.",
    stranger: "He waved to me this morning, as if we were old friends. He says it is the last time he sells it. I believe him.",
    rift: "The last lock of all is open, and what was in it has gone into the {hero}. He waits with everything he has. Nobody has ever won that fight. Go and win it.",
    throne: "It is quiet under the dungeons. I have sat up a hundred nights by now. I think I can sleep.",
    hero: "Three names. {first}, {last}, {hero}. I have shut the book, and thrown the key into the rift.",
  },
};
export const chapterText = (id: ChapterId, round: TierId): string => (round === "normal" || isTale(id) ? CHAPTERS[id].text : LATER[round][id]);

/** The page on which the lamp is given, and what is said across from it. */
export const LAMP = {
  who: "Who Goes?",
  ask: {
    normal: "I am too old, and I am made of bones. One of the first four must carry the lamp down to the other seals. Whatever a seal held goes into them. One seal makes them Rare. All nine make them Legendary. Choose well. The lamp cannot change hands.",
    hard: "The {last} has done enough. Another of the first four must carry the lamp down to the seals. Choose well. The lamp cannot change hands.",
    elite: "Two of the first four have gone down there and come back as legends. Now a third must go. Choose well. There is no fourth time.",
  },
  /** …once it is settled. */
  gone: {
    normal: "The {hero} took it without a word. What was left in the broken seal went into the flame, and from the flame into the {hero}. That was one. Eight more, always with the {hero} in the warband, and a Legendary will be standing here.",
    hard: "The {hero} took it without a word and went down the stairs. I have sent people down there who were better prepared. None of them came back up.",
    elite: "The {hero} took it without a word and went down the stairs. I have sent people down there who were better prepared. None of them came back up.",
  },
  heading: "The Lamp",
} as const;

/** A page for every seal: what the Archivist can read there once its lock is open. */
export const SEAL_PAGES: Readonly<Record<string, string>> = {
  depths: "The Bloater ate the first seal so that nobody would find it. It lay in his belly for a hundred years, and he was hungry the whole time.",
  bonefields: "The dead of the last war were asked to hold this one. They were asked only once. They had themselves sewn together, so that nobody could let go.",
  wilds: "The wolves never hunted travellers. They chased them off, night after night, away from what lies under the den.",
  overgrowth: "The old tree grew over the seal on purpose. It has not moved since, and it has not slept well.",
  sealed_vault: "The mages trusted nobody with this one, so they built a guard that could not be talked to. It worked.",
  deep_forge: "This one keeps his chains hot. The golem has fed that fire every hour since the doors were shut.",
  eclipse_spire: "The Warden put out the sun over his own tower. A king sleeps longer in the dark.",
  fallen_cathedral: "The Seraph left heaven to stand in front of a door. Nobody ever came to say thank you.",
  [NINTH]: "The last one was given to a thief, because nobody would look for it there. He used it as a paperweight. Then he sold it.",
};
/** …and of the ninth, while the stranger has it. */
export const SEAL_SOLD = "The lock is empty. He has sold the seal to a man with half a face.";

/** What the Archivist says of his oldest book before there is a reason to open it. */
export const BOOK_SHUT = "Nobody has opened that one in a hundred years. Hands off.";

/** The last boss of a difficulty is dead, and the Archivist has the last word (meta/seals endRound). */
export const LAST_WORD: Readonly<Record<TierId, string>> = {
  normal: "You came back. Nobody ever comes back. Hard stands open now, in every dungeon. But be quiet for a moment. Do you hear that?",
  hard: "Twice. I had already written the letter to your people. Elite stands open now, in every dungeon. And something down there is pulling.",
  elite: "So it is over. I own ten thousand books, and I cannot find a word for it. Go and sleep. You have earned it.",
};

/** The card on the chest of the King's Hand: what he took from everybody who came for the ninth seal
 *  before (the user, 2027-01-01), and one piece of it is the player's. */
export const LOOT: Readonly<Record<TierId, string>> = {
  normal: "Many warbands came for the ninth seal before you. None of them got it, and he kept what they carried. Take one piece.",
  hard: "More warbands have come for the ninth seal since the last time. He robbed every one of them. Take one piece.",
  elite: "This is all that is left of the last warbands who came for the ninth seal. Take one piece. He will not need it.",
};
export const LOOT_TAKEN = "It is yours. You will find it in the Collection.";

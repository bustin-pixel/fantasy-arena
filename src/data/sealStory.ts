// ============================================================================
// The Nine Seals, in words (docs/road-to-legendary-plan.md): what every boss says to
// the hero who has come for the seal under him, as he comes in and as he falls, what
// the man at the gate says, and the chapters of the black book. No rules here: those
// are meta/seals; how a chapter is laid out, components/compendium/blackBook.
// ============================================================================

/** Under the Rogue's Den there is no seal any more: its king has sold it. */
export const NINTH = "rogues_den";

interface Lines {
  /** On his banner, while his seal is whole and the hero is in front. */
  meets: string;
  /** As he falls and it breaks. */
  falls: string;
}
export const BOSS_LINES: Readonly<Record<string, Lines>> = {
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

/** What the Fallen King's own servant says. Nobody knows who he is before he throws his cloak
 *  open: until then he is a stranger. */
export const STRANGER = {
  name: "The King's Hand",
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
  /** He is refused by a band whose hero stands somewhere behind. */
  lamp: "I only fight the one with the lamp. Put the {hero} first.",
} as const;

/** The black book, chapter by chapter. `art` is its picture (components/keep/sceneSheet).
 *  `{hero}` is whoever carries the lamp. */
export interface Chapter {
  id: string;
  heading: string;
  art: string;
  text: string;
}
export const CHAPTERS = {
  names: {
    id: "names", heading: "Nine Names", art: "nine_names",
    text: "Nine names, and somebody has scratched out every one with a knife. Under them, in my own hand: do not look for them.",
  },
  knock: {
    id: "knock", heading: "The Knocking", art: "nine_knock",
    text: "Since you won on Hard I hear it at night. Nine slow knocks under the dungeons, then nothing. Somebody has to go down with a lamp and look.",
  },
  jailers: {
    id: "jailers", heading: "The Jailers", art: "nine_jailers",
    text: "I can read three of the names again. They were jailers. Each one held a link of the same chain, and on the end of it sat a king.",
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

/** The page on which the lamp is given, and what is said across from it. */
export const LAMP = {
  who: "Who Goes?",
  ask: "Nobody left alive can say what is down there. One of the first four must carry the lamp and walk in front of the others. Choose well. The lamp cannot change hands.",
  /** …once it is settled. */
  gone: "The {hero} took it without a word and went down the stairs. I have sent people down there who were better prepared. None of them came back up.",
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
export const BOOK_SHUT = "Nobody has opened that one in a hundred years. Win a dungeon on Hard, and we will see.";

/** Grubbins' canned lines, cycled per kind so repeat visits vary a little. */
export const BARKS = {
  greet: [
    "Grubbins acquires. Grubbins provides.",
    "Fresh stock! Barely cursed.",
    "Ahh… a customer with pockets.",
  ],
  purchase: [
    "Pleasure doin' business.",
    "Sold! No refunds. Ever.",
    "A fine choice… for one of us.",
  ],
  broke: [
    "Your purse says otherwise, friend.",
    "Come back with more shine.",
  ],
  soldOut: ["Already sold ya that one."],
  inspect: [
    "Aha, an eye for quality!",
    "That one? Barely haunted.",
    "Genuine! Mostly.",
    "Go on, have a squint. Lookin's free.",
  ],
  mint: [
    "Mint's closed, friend. Come back when the smelter's lit.",
    "Real coin? Heh. Grubbins wishes.",
  ],
  reroll: ["New junk— er, treasures!"],
} as const;
export type BarkKind = keyof typeof BARKS;

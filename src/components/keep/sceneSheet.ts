// Written by tools/blender-sprites/keep/plates.cjs with the pictures it packs.

/** The scenes on scenes.png, from left to right, one a book. */
export const SCENES: readonly string[] = [
  "heroes", "tendencies", "boons", "items", "depths",
  "bonefields", "wilds", "overgrowth", "sealed_vault", "deep_forge",
  "eclipse_spire", "fallen_cathedral", "rogues_den", "nine_names", "nine_knock",
  "nine_jailers", "nine_guards", "nine_stranger", "nine_rift", "nine_throne",
  "nine_hero", "nine_king", "nine_fire", "nine_burns", "nine_chain",
];
/** Each one's size in its own big pixels. */
export const SCENE = { w: 72, h: 82 } as const;

// ============================================================================
// Where each ranged unit's shot leaves it: the light on its staff, the nose of the arrow
// on its string, a muzzle, a hand, a mouth. Measured on the pictures of the attack at the
// moment of its greatest strength (the arrow at full draw, the glow at its brightest), in
// sprite pixels from the spot its feet stand on; up is negative. In the order of `DIRS`:
// s, se, e, ne, n, nw, w, sw. Walking or standing, it is the same spot to the pixel.
// ============================================================================

type Tip = readonly [x: number, y: number];
type Views = readonly [Tip, Tip, Tip, Tip, Tip, Tip, Tip, Tip];

const TIPS: Readonly<Record<string, Views>> = {
  archer: [[-0.5, -20.5], [20.5, -24.5], [28.5, -34.5], [20.5, -43.5], [0.5, -46.5], [-20.5, -42.5], [-28, -33.5], [-19, -24.5]],
  skeleton_archer: [[-0.5, -19], [15.5, -22.5], [23.5, -29.5], [16.5, -37.5], [0.5, -41], [-17, -37.5], [-23, -30.5], [-16, -22.5]],
  eclipse_warden: [[-0.5, -52.5], [44, -59.5], [63, -81.5], [46, -101], [0, -107], [-44, -97.5], [-62.5, -81], [-46, -63]],
  fire_mage: [[-24, -51], [-15, -47], [17, -49], [18, -49], [23, -51], [14, -57], [-18, -57], [-19, -56]],
  ice_mage: [[-24, -44], [-11, -37], [16, -44], [19, -44], [23, -46], [14, -51], [-17, -50], [-19, -50]],
  electric_mage: [[-25, -54], [-14, -53], [22, -51], [22, -52], [20, -54], [10, -58], [-23, -57], [-23, -57]],
  arcane_mage: [[-24, -49], [-11, -44], [22, -46], [18, -48], [23, -49], [12, -53], [-20, -51], [-19, -53]],
  mage: [[-24, -44], [-15, -42], [15, -42], [16, -45], [23, -46], [14, -53], [-18, -52], [-19, -52]],
  warlock: [[-20, -37], [-11, -36], [22, -38], [19, -39], [20, -42], [10, -52], [-24, -48], [-24, -44]],
  necromancer: [[-21, -47], [-10, -48], [25, -51], [21, -54], [21, -55], [11, -53], [-22, -51], [-22, -52]],
  archmage: [[-20, -45], [-11, -43], [17, -44], [18, -46], [19, -52], [13, -50], [-19, -50], [-19, -50]],
  archmage_rare: [[-29, -66], [-18, -63], [27, -65], [27, -68], [28, -77], [20, -74], [-28, -74], [-28, -74]],
  blood_priestess: [[4, -34], [29, -37], [32, -48], [17, -57], [-4, -61], [-27, -54], [-33, -43], [-27, -44]],
  lava_spitter: [[0, -20], [12, -24], [16, -30], [12, -35], [0, -32], [-12, -35], [-16, -30], [-12, -24]],
  healer: [[-20, -45], [-10, -40], [21, -44], [19, -44], [20, -52], [9, -59], [-22, -54], [-20, -53]],
  priest: [[-18, -42], [-8, -38], [20, -42], [16, -42], [17, -48], [7, -54], [-21, -50], [-17, -50]],
  summoner: [[-26, -45], [-12, -42], [22, -46], [23, -46], [25, -56], [17, -56], [-23, -56], [-23, -55]],
  seraph: [[-1, -44], [-1, -43], [-1, -43], [-1, -42], [0, -42], [0, -42], [0, -43], [0, -43]],
  engineer: [[-3, -21], [18, -25], [29, -35], [22, -45], [2, -50], [-20, -45], [-30, -37], [-23, -28]],
  turret: [[0, -33], [15, -36], [22, -44], [15, -51], [-1, -55], [-16, -51], [-23, -44], [-16, -36]],
  void_imp: [[-2, -17], [11, -18], [14, -22], [10, -26], [2, -30], [-9, -26.5], [-13, -22], [-10, -18]],
  bonecaller: [[-16, -23], [6, -21], [27, -31], [28, -39], [15, -48], [-7, -50], [-28, -39], [-29, -31]],
  lich: [[-34, -90], [-25, -90], [39, -94], [33, -93], [33, -98], [17, -97], [-35, -94], [-35, -91]],
  dryad: [[-12, -34], [4, -30], [16, -34], [19, -42], [13, -48], [0, -49], [-18, -46], [-20, -40]],
  arcane_wisp: [[0, -19], [7, -20], [11, -25], [8, -31], [0, -34], [-8, -31], [-11, -25], [-8, -20]],
  cultist: [[0, -17], [16, -21], [24, -29], [16, -37], [0, -43], [-17, -37], [-25, -29], [-17, -21]],
  sentry: [[-16, -16], [5, -17], [25, -21], [28, -32], [15, -45], [-9, -45], [-25, -37], [-28, -28]],
  light_wisp: [[0, -21], [4, -22], [5, -24], [5, -26], [0, -26], [-4, -26], [-5, -24], [-4, -22]],
  eclipse_acolyte: [[0, -16], [16, -19], [21, -27], [17, -37], [0, -46], [-18, -37], [-22, -27], [-17, -19]],
  eclipse_herald: [[0.5, -51.5], [13.5, -54.5], [19.5, -61.5], [14, -69], [0, -78], [-14, -68.5], [-19.5, -61.5], [-13.5, -54.5]],
  grave_chorister: [[1, -39], [0, -37], [2, -39], [5, -43], [0, -47], [-6, -45], [0, -38], [0, -38]],
  penitent: [[-23, -72], [-6, -67], [14, -69], [25, -77], [21, -87], [4, -93], [-16, -90], [-27, -82]],
  fallen_seraph: [[1, -62], [33, -69], [47, -90], [34, -102], [0, -106], [-35, -100], [-49, -82], [-34, -69]],
  knife_thrower: [[0, -25], [22, -25.5], [29.5, -35.5], [21.5, -45], [0, -49], [-21.5, -43], [-29.5, -35], [-22, -26.5]],
};
/** The same of a second attack (`attack_alts`), on the picture that lets go of it: the nose of the arrow as it leaves the
 *  bow, the palm of whoever throws or pushes, the head of a staff that is thrust. Measured for everybody
 *  who shoots and has one. */
const RANGER_SECOND: Views = [[-1, -23], [19.5, -27], [28, -37], [20, -46.5], [0, -50], [-20.5, -46], [-28, -36.5], [-20, -27]];
const SECOND: Readonly<Record<string, Views>> = {
  mystic_archer: [[0, -21], [20.5, -27], [27.5, -36], [20, -47], [-1, -49.5], [-20.5, -46], [-28, -35], [-20, -25.5]],
  ranger: RANGER_SECOND,
  ranger_epic: RANGER_SECOND,
  ranger_legendary: RANGER_SECOND,
  archer: [[1, -14], [19.5, -18], [25, -28], [16, -36], [-1, -38.5], [-21.5, -33], [-26.5, -24], [-18, -15.5]],
  hunter: [[0, -13], [18.5, -16], [27, -26], [18.5, -34.5], [0.5, -36.5], [-19, -34.5], [-27.5, -25], [-19, -17]],
  healer: [[4, -18], [20, -24], [24, -33], [14, -41], [-5, -42], [-21, -38], [-25, -29], [-15, -20]],
  priest: [[-7, -23], [14, -26], [26, -34], [23, -44], [13, -50], [-15, -48], [-27, -40], [-24, -29]],
  summoner: [[1, -11], [16, -18], [22, -26], [13, -26], [-12, -34], [-17, -31], [-23, -24], [-15, -16]],
  seraph: [[0, -11], [14, -14], [20, -22], [14, -29], [0, -32], [-15, -29], [-21, -22], [-15, -14]],
  fire_mage: [[0, -11], [17, -17], [24, -26], [16, -34], [-1, -36], [-18, -33], [-25, -25], [-17, -16]],
  ice_mage: [[-6, -7], [14, -11], [26, -19], [22, -29], [5, -35], [-15, -34], [-27, -25], [-23, -15]],
  electric_mage: [[0, -11], [17, -17], [24, -26], [16, -34], [-1, -37], [-18, -33], [-25, -25], [-17, -16]],
  arcane_mage: [[0, -13], [17, -19], [23, -27], [16, -35], [-1, -38], [-18, -34], [-24, -26], [-17, -17]],
  mage: [[-5, -10], [16, -15], [27, -24], [23, -34], [4, -39], [-17, -37], [-28, -28], [-24, -17]],
  archmage: [[-2, -12], [19, -17], [28, -28], [21, -37], [1, -41], [-20, -39], [-29, -29], [-22, -18]],
  necromancer: [[-1, -17], [20, -23], [29, -33], [21, -44], [0, -48], [-21, -44], [-30, -34], [-22, -23]],
  warlock: [[-2, -13], [18, -18], [26, -27], [19, -37], [1, -41], [-19, -38], [-27, -28], [-20, -19]],
  engineer: [[-2, -13], [17, -16], [26, -26], [22, -30], [1, -37], [-18, -35], [-27, -28], [-21, -19]],
  turret: [[0, -34], [13, -37], [18, -44], [13, -50], [0, -53], [-14, -50], [-19, -44], [-14, -37]],
  rift_imp: [[-1, -13], [11, -16], [17, -22], [12, -28], [-1, -33], [-13, -28], [-17, -22], [-12, -16]],
  void_imp: [[-1, -13], [11, -16], [17, -22], [12, -28], [-1, -33], [-13, -28], [-17, -22], [-12, -16]],
};
/** Whoever goes down on a knee for it when he stands, and not when he walks. */
const SECOND_WALKING: Readonly<Record<string, Views>> = {
  hunter: [[-1, -19], [18.5, -23], [27, -33], [18.5, -41.5], [0.5, -43.5], [-19, -42], [-27.5, -32], [-18.5, -24]],
};
/** Those who hold it just like another. */
export const LIKE: Readonly<Record<string, string>> = {
  ranger: "archer",
  hunter: "archer",
  mystic_archer: "archer",
  eclipse_warden_light: "eclipse_warden",
  eclipse_warden_dark: "eclipse_warden",
  eclipse_warden_both: "eclipse_warden",
  imp: "void_imp",
  rift_imp: "void_imp",
  mirror_image: "archmage",
  visage_ranger: "archer",
  visage_cleric: "healer",
  dusk_warden: "eclipse_warden",
  archmage_double: "archmage_rare",
  // (Promoted: the same staff or bow in the same hand.)
  healer_epic: "healer",
  healer_legendary: "healer",
  archer_epic: "archer",
  archer_legendary: "archer",
  ranger_epic: "archer",
  ranger_legendary: "archer",
  mage_epic: "mage",
  mage_legendary: "mage",
  warlock_epic: "warlock",
  warlock_legendary: "warlock",
  electric_mage_epic: "electric_mage",
  electric_mage_legendary: "electric_mage",
  fire_mage_epic: "fire_mage",
  fire_mage_legendary: "fire_mage",
  ice_mage_epic: "ice_mage",
  ice_mage_legendary: "ice_mage",
  arcane_mage_epic: "arcane_mage",
  arcane_mage_legendary: "arcane_mage",
  priest_epic: "priest",
  priest_legendary: "priest",
};

/** `body`: whose strips it is drawn from (assets/bodies). `attack`: which of its attacks, 0 the
 *  main one. Null for whoever does not shoot. */
export function tipOf(body: string, dir8: number, attack = 0, walking = false): Tip | null {
  const second = attack ? (walking && SECOND_WALKING[body]) || (SECOND[body] ?? SECOND[LIKE[body]]) : null;
  return (second ?? TIPS[body] ?? TIPS[LIKE[body]])?.[dir8] ?? null;
}

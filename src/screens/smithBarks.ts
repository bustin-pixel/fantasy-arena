/** The smith's lines, cycled per kind so repeat visits vary a little. */
export const SMITH_BARKS = {
  greet: ["Good steel. What’s next?", "Fire’s hot. Show me.", "Mind the sparks."],
  bare: ["Bare racks? I can fix that."],
  forged: ["Better than it was.", "Two made one.", "That’ll hold.", "Hear that ring? Good."],
  upgraded: ["Now THAT is steel.", "Finest I’ve struck in years.", "Don’t you dare lose it."],
  commission: ["Fresh off the anvil.", "Made to order."],
  montage: ["Phew. All done.", "Racks look better already."],
  failed: ["Bah. Gone cold on me.", "Steel says no today.", "Bad heat. It happens."],
  cracked: ["Hear that? That’s a crack.", "One’s cracked. Still usable.", "Struck it cold. My fault."],
  master: ["Look at that. Even I’m surprised.", "Best day at this anvil in years."],
  spare: ["Only needed the one.", "Keep the other. Waste not."],
  fine: ["Better than you ordered.", "Got carried away on this one."],
  mended: ["Good as it was.", "You’d never see the seam."],
  levelup: ["Learned something there.", "Still getting better at this.", "My hands know more than yesterday."],
  mixed: ["Not all of it took.", "Most of it held."],
  starmetal: ["Starmetal. Handle it gently.", "Fell from the sky, that did."],
  salvage: ["Back to the fire.", "Scrap pays too."],
} as const;
export type SmithBark = keyof typeof SMITH_BARKS;

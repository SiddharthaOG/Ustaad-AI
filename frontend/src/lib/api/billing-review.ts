export type MentionReviewState = "not-a-total" | "incomplete" | "mismatch" | "match";

/** Parse a numeric total explicitly mentioned in a transcript fragment. */
export function parseSpokenTotal(mention: string): number | null {
  const match = mention.match(/(?:grand\s+)?total\D{0,16}([0-9][0-9,]*(?:\.\d{1,2})?)/i);
  if (!match) return null;
  const amount = Number(match[1].replace(/,/g, ""));
  return Number.isFinite(amount) && amount >= 0 ? amount : null;
}

/** Decide which explicit review action is safe to offer for a mention. */
export function getMentionReviewState(
  spokenTotal: number | null,
  itemisedTotal: number,
  lineItemsComplete: boolean,
  hasItems: boolean,
): MentionReviewState {
  if (spokenTotal === null) return "not-a-total";
  if (!hasItems || !lineItemsComplete) return "incomplete";
  return Math.abs(spokenTotal - itemisedTotal) <= 0.009 ? "match" : "mismatch";
}

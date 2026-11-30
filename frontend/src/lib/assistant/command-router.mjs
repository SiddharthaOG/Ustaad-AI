/** @typedef {"help" | "back" | "signup" | "context" | "workflow" | "billing" | "diagnose" | "unknown"} WorkshopIntent */
/** @typedef {{ intent: Exclude<WorkshopIntent, "unknown">, patterns: RegExp[] }} CommandRule */

/** Central command registry. Add new application capabilities here before wiring their action. */
/** @type {CommandRule[]} */
const COMMAND_REGISTRY = [
  { intent: "help", patterns: [/(what can you do|help|commands|capabilities|kya kar sakte ho|kaise madad)/] },
  { intent: "back", patterns: [/(go back|previous page|back|peeche jao)/] },
  { intent: "signup", patterns: [/(sign me up|sign up|register|create account|join|account banao)/] },
  { intent: "context", patterns: [/(what next|whats next|what s next|where am i|current page|what am i looking at|previous result|show.*result|why.*(unverified|uncertain)|explain.*(finding|diagnos|result)|evidence|what does this mean|explain this|samjhao|iska matlab|kyun)/] },
  { intent: "workflow", patterns: [/(workflow|how.*work|show.*(me )?(how|workflow)|guide|walkthrough|kaise kaam)/] },
  { intent: "billing", patterns: [/(billing|bill|invoice|payment|receipt|bill banao|billing kholo)/] },
  { intent: "diagnose", patterns: [/(diagnos|fault|repair workspace|open workspace|start a repair|fault check|diagnosis kholo|problem check)/] },
];

/** @param {string} input @returns {WorkshopIntent} */
export function resolveWorkshopIntent(input) {
  const normalized = input.toLowerCase().normalize("NFKC").replace(/[’']/g, " ").replace(/\s+/g, " ").trim();
  if (!normalized) return "unknown";
  return COMMAND_REGISTRY.find((rule) => rule.patterns.some((pattern) => pattern.test(normalized)))?.intent ?? "unknown";
}

/** @returns {string[]} */
export function listWorkshopCapabilities() {
  return ["Open fault diagnosis", "Open billing", "Explain the current page and visible diagnosis result", "Guide you through the workshop workflow", "Navigate back", "Open sign-up"];
}

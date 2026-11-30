/** @typedef {"help" | "back" | "signup" | "context" | "workflow" | "billing" | "diagnose" | "unknown"} WorkshopIntent */
/** @typedef {{ intent: Exclude<WorkshopIntent, "unknown">, patterns: RegExp[] }} CommandRule */

/** Central command registry. Keep language variants mapped to the same safe application actions. */
/** @type {CommandRule[]} */
const COMMAND_REGISTRY = [
  { intent: "help", patterns: [/(what can you do|help|commands|capabilities|kya kar sakte ho|kaise madad)/, /(?:क्या कर सकते हो|कैसे मदद करूं|मदद करो|सहायता)/] },
  { intent: "back", patterns: [/(go back|previous page|back|peeche jao)/, /(?:पीछे जाओ|वापस जाओ|पिछले पेज पर जाओ)/] },
  { intent: "signup", patterns: [/(sign me up|sign up|register|create account|join|account banao)/, /(?:साइन अप|रजिस्टर|खाता बनाओ)/] },
  { intent: "workflow", patterns: [/(workflow|how.*work|show.*(me )?(how|workflow)|guide|walkthrough|kaise kaam)/, /(?:वर्कफ़्लो|वर्कफ्लो|कार्यप्रवाह).*(?:दिखाओ|दिखाइए|बताओ|बताइए|समझाओ|समझाइए|खोलो)|(?:काम कैसे होता है|प्रक्रिया बताओ|पूरा तरीका बताओ)/] },
  { intent: "context", patterns: [/(what next|whats next|what s next|where am i|current page|what am i looking at|previous result|show.*result|why.*(unverified|uncertain)|explain.*(finding|diagnos|result)|evidence|what does this mean|explain this|samjhao|iska matlab|kyun)/, /(?:आगे क्या|अब क्या|यह क्यों|इसका मतलब|समझाओ|समझाइए|नतीजा बताओ)/] },
  { intent: "billing", patterns: [/(billing|bill|invoice|payment|receipt|bill banao|billing kholo)/, /(?:बिलिंग|बिल|इनवॉइस|रसीद).*(?:खोलो|खोलिए|खोल दो|दिखाओ|दिखाइए|बनाओ|पर ले चलो)|(?:खोलो|दिखाओ).*(?:बिलिंग|बिल|इनवॉइस)/] },
  { intent: "diagnose", patterns: [/(diagnos|fault|repair workspace|open workspace|start a repair|fault check|diagnosis kholo|problem check)/, /(?:डायग्नोसिस|निदान|जाँच|जांच).*(?:खोलो|खोलिए|खोल दो|दिखाओ|दिखाइए|शुरू करो|पर ले चलो)|(?:खोलो|दिखाओ|शुरू करो).*(?:डायग्नोसिस|निदान|जाँच)/] },
];

/** @param {string} input @returns {WorkshopIntent} */
export function resolveWorkshopIntent(input) {
  const normalized = input.toLowerCase().normalize("NFKC").replace(/[।,!?;:'’]/g, " ").replace(/\s+/g, " ").trim();
  if (!normalized) return "unknown";
  return COMMAND_REGISTRY.find((rule) => rule.patterns.some((pattern) => pattern.test(normalized)))?.intent ?? "unknown";
}

/** @returns {string[]} */
export function listWorkshopCapabilities() {
  return ["Open fault diagnosis", "Open billing", "Explain the current page and visible diagnosis result", "Guide you through the workshop workflow", "Navigate back", "Open sign-up"];
}

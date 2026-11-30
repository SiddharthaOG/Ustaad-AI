import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { resolveWorkshopIntent } from "../src/lib/assistant/command-router.mjs";
import { buildDiagnosisBillingContext } from "../src/lib/assistant/diagnosis-billing-context.mjs";

const cases = [
  ["Open diagnosis", "diagnose"],
  ["diagnosis kholo", "diagnose"],
  ["डायग्नोसिस खोलो", "diagnose"],
  ["जांच खोल दो", "diagnose"],
  ["मुझे डायग्नोसिस पर ले चलो", "diagnose"],
  ["बिलिंग खोलो", "billing"],
  ["बिल दिखाइए", "billing"],
  ["मुझे बिलिंग पर ले चलो", "billing"],
  ["बिल बनाओ", "billing"],
  ["वर्कफ़्लो दिखाओ", "workflow"],
  ["वर्कफ्लो दिखाइए", "workflow"],
  ["मुझे पूरा वर्कफ्लो समझाओ", "workflow"],
  ["कार्यप्रवाह बताओ", "workflow"],
  ["take me to billing", "billing"],
  ["bill banao", "billing"],
  ["what's next?", "context"],
  ["why is this diagnosis unverified?", "context"],
  ["explain this finding", "context"],
  ["iska matlab kya hai", "context"],
  ["show me the workflow", "workflow"],
  ["what can you do?", "help"],
  ["go back", "back"],
  ["sign me up", "signup"],
  ["open the moon", "unknown"],
];
for (const [input, expected] of cases) assert.equal(resolveWorkshopIntent(input), expected, input);
console.log(`PASS ${cases.length} workshop command routing cases`);

const baseDiagnosis = { transcript: "AC not cooling", detected_code: "CH67", kb_id: "LG-CH67", grounded: true, needs_confirmation: false, confirm_question: null, error_meaning: "Outdoor fan issue", probable_causes: ["Unverified cause"], safety_alert: "Isolate power", steps: ["Inspect safely"], spoken_summary: "Check the outdoor fan", source: "LG service reference", photo_note: null, provider: "test", latency_ms: 1 };
const groundedNotes = buildDiagnosisBillingContext(baseDiagnosis);
assert.match(groundedNotes, /Customer complaint/);
assert.match(groundedNotes, /CH67/);
assert.match(groundedNotes, /Reference-grounded code meaning/);
assert.doesNotMatch(groundedNotes, /Unverified cause|Inspect safely/);
const ungroundedNotes = buildDiagnosisBillingContext({ ...baseDiagnosis, grounded: false, error_meaning: "Possible capacitor failure" });
assert.match(ungroundedNotes, /NOT VERIFIED/);
assert.doesNotMatch(ungroundedNotes, /Possible capacitor failure/);
assert.equal(buildDiagnosisBillingContext(null), "");
console.log("PASS diagnosis-to-billing context carries only observed facts and preserves unverified status");

const consoleSource = readFileSync(fileURLToPath(new URL("../src/app/workshop-console.tsx", import.meta.url)), "utf8");
assert.match(consoleSource, /utterance\.lang = language/);
assert.match(consoleSource, /getVoices\(\)/);
assert.match(consoleSource, /\[language, voiceReplies\]/);
console.log("PASS Workshop Console speech output follows the selected Hindi/English locale");

const landingCss = readFileSync(fileURLToPath(new URL("../src/app/landing.css", import.meta.url)), "utf8");
assert.match(landingCss, /motionRibbonOne/);
assert.match(landingCss, /hero-cursor-glow/);
assert.match(landingCss, /prefers-reduced-motion:reduce/);
console.log("PASS hero motion effects include pointer tracking and reduced-motion handling");

import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import ts from "typescript";

const source = await readFile(new URL("../src/lib/api/billing-demo.ts", import.meta.url), "utf8");
const output = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 } }).outputText;
const { demoBillExtraction, demoWorkshopBillExtraction, demoAmitBillExtraction, demoImranBillExtraction } = await import(`data:text/javascript;base64,${Buffer.from(output).toString("base64")}`);
const receiptSource = await readFile(new URL("../src/lib/api/billing-receipt.ts", import.meta.url), "utf8");
const receiptOutput = ts.transpileModule(receiptSource, { compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 } }).outputText;
const { canCreateReceipt, createReceiptMeta } = await import(`data:text/javascript;base64,${Buffer.from(receiptOutput).toString("base64")}`);

const reviewSource = await readFile(new URL("../src/lib/api/billing-review.ts", import.meta.url), "utf8");
const reviewOutput = ts.transpileModule(reviewSource, { compilerOptions: { module: ts.ModuleKind.ES2022, target: ts.ScriptTarget.ES2022 } }).outputText;
const { parseSpokenTotal, getMentionReviewState } = await import(`data:text/javascript;base64,${Buffer.from(reviewOutput).toString("base64")}`);
assert.equal(parseSpokenTotal("total 500"), 500);
assert.equal(parseSpokenTotal("grand total ?1,500.50"), 1500.5);
assert.equal(parseSpokenTotal("total five hundred"), null);
assert.equal(getMentionReviewState(500, 400, true, true), "mismatch");
assert.equal(getMentionReviewState(500, 500, true, true), "match");
assert.equal(getMentionReviewState(500, 400, false, true), "incomplete");
assert.equal(getMentionReviewState(500, 0, true, false), "incomplete");

const fixtures = [demoBillExtraction, demoWorkshopBillExtraction, demoAmitBillExtraction, demoImranBillExtraction];
for (const fixture of fixtures) {
  assert.ok(fixture.items.length > 0);
  assert.ok(fixture.items.every((item) => item.unit_price !== null && !item.needs_confirmation));
  assert.deepEqual(fixture.unsupported_mentions, []);
  assert.equal(fixture.total, null);
  assert.equal(fixture.total_complete, false); // sample extraction never confirms itself
  assert.equal(fixture.provider, "demo-fixture");
}

const incomplete = {
  customer: "Ramesh Kumar",
  items: [{ ...demoBillExtraction.items[0], line_total: null, unit_price: null, needs_confirmation: true }],
  subtotal: null,
  total: null,
  total_complete: false,
};
const blockedByMention = {
  customer: "Ramesh Kumar",
  items: [{ ...demoBillExtraction.items[0], line_total: "450.00" }],
  subtotal: null,
  total: null,
  total_complete: false,
};
const complete = {
  customer: "Ramesh Kumar",
  items: [
    { ...demoBillExtraction.items[0], line_total: "450.00" },
    { ...demoBillExtraction.items[1], unit_price: "25.00", line_total: "50.00" },
    { ...demoBillExtraction.items[2], line_total: "350.00" },
  ],
  subtotal: "850.00",
  total: "850.00",
  total_complete: true,
};
assert.equal(canCreateReceipt(incomplete), false);
assert.equal(canCreateReceipt(blockedByMention), false);
assert.equal(canCreateReceipt(complete), true);
assert.equal(canCreateReceipt(null), false);

const receiptMeta = createReceiptMeta(new Date("2026-11-29T12:00:00.000Z"), "abc123");
assert.equal(receiptMeta.reference, "UST-20261129-ABC123");
assert.equal(receiptMeta.issuedAt, "2026-11-29T12:00:00.000Z");

const workflowSource = await readFile(new URL("../src/app/workspace/billing-workflow.tsx", import.meta.url), "utf8");
assert.match(workflowSource, /await ustaadApi\.confirmBill\(/);
assert.match(workflowSource, /result\.customer === undefined/); // accepts the currently deployed backend during rollout
assert.doesNotMatch(workflowSource, /demoConfirmBill/);
assert.match(workflowSource, /window\.print\(\)/);
assert.match(workflowSource, /Save customer copy as PDF/);
assert.match(workflowSource, /Add missing charge/);
assert.match(workflowSource, /Use itemised total; ignore spoken total/);
assert.match(workflowSource, /Totals match; mark reviewed/);
assert.match(workflowSource, /Complete line items first/);
assert.match(workflowSource, /Keep itemised bill unchanged; mark reviewed/);
assert.match(workflowSource, /confirmedBill && canCreateReceipt\(confirmedBill\) && receiptMeta/);
assert.match(workflowSource, /DEMO ONLY/);
assert.doesNotMatch(workflowSource, /https:\/\/wa\.me|billing-whatsapp-link|Open WhatsApp bill/);

console.log("✔ all prepared roleplay fixtures are clearly marked sample drafts with no pre-confirmed totals");
console.log("✔ missing prices and unresolved mentions block PDF receipt creation");
console.log("✔ only complete backend-shaped confirmations can produce a customer PDF");
console.log("✔ PDF reference metadata is stable and included in the print layout");
console.log("✔ the guided demo calls the real backend confirmation endpoint");
console.log("✔ the billing UI uses print-to-PDF and no longer offers WhatsApp sharing");


const workshopSource = await readFile(new URL("../src/app/workspace/page.tsx", import.meta.url), "utf8");
for (const scenario of ["rajesh", "amit", "imran"]) assert.ok(workshopSource.includes(scenario), "Missing guided scenario: " + scenario);
assert.ok(workshopSource.includes("if (!diagnosis || diagnosisLoading || !diagnosisReviewAcknowledged)"), "Billing must be gated by a reviewed diagnosis");
assert.ok(workshopSource.includes('key={selectedScenario + "-" + roleplayRunId}'), "Billing must remount for each scenario run");
assert.ok(workshopSource.includes("setBillingContext(null)"), "Changing scenario must clear prior billing context");
console.log("PASS three scenarios are present; diagnosis acknowledgement and scenario billing reset are enforced");

console.log("PASS spoken-total mismatch, match and incomplete states expose safe review actions");

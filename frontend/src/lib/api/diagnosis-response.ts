import type { DiagnosisResponse } from "./contracts";

const text = (value: unknown): string => typeof value === "string" ? value : "";
const nullableText = (value: unknown): string | null => typeof value === "string" && value.trim() ? value : null;
const stringList = (value: unknown): string[] => Array.isArray(value) ? value.filter((entry): entry is string => typeof entry === "string" && entry.trim().length > 0) : [];

export function normalizeDiagnosisResponse(input: unknown): { result: DiagnosisResponse; warnings: string[] } {
  if (!input || typeof input !== "object" || Array.isArray(input)) {
    throw new Error("The diagnosis service returned an invalid response. Please retry.");
  }

  const raw = input as Record<string, unknown>;
  const warnings: string[] = [];
  if (typeof raw.grounded !== "boolean") warnings.push("The response did not include a valid grounding status; this result is treated as unverified.");
  if (typeof raw.transcript !== "string" || !raw.transcript.trim()) warnings.push("No transcript was returned for this recording.");
  if (raw.detected_code === undefined) warnings.push("No fault-code field was returned.");
  if (!Array.isArray(raw.steps) || !Array.isArray(raw.probable_causes)) warnings.push("Some diagnosis details were missing or malformed.");

  const grounded = raw.grounded === true && raw.needs_confirmation !== true && typeof raw.kb_id === "string" && raw.kb_id.trim().length > 0;
  if (raw.grounded === true && raw.needs_confirmation === true) warnings.push("The response requested clarification; it is treated as unverified until that detail is confirmed.");
  else if (raw.grounded === true && !grounded) warnings.push("The response claimed grounding but did not include a knowledge-base ID; it is treated as unverified.");
  if (raw.needs_confirmation === true && !nullableText(raw.confirm_question)) warnings.push("The response requested confirmation but did not provide a question.");
  const result: DiagnosisResponse = {
    transcript: text(raw.transcript),
    detected_code: nullableText(raw.detected_code),
    kb_id: nullableText(raw.kb_id),
    grounded,
    needs_confirmation: raw.needs_confirmation === true,
    confirm_question: nullableText(raw.confirm_question),
    error_meaning: nullableText(raw.error_meaning),
    probable_causes: stringList(raw.probable_causes),
    safety_alert: text(raw.safety_alert),
    steps: grounded && raw.needs_confirmation !== true ? stringList(raw.steps).slice(0, 4) : [],
    spoken_summary: text(raw.spoken_summary),
    source: nullableText(raw.source),
    photo_note: nullableText(raw.photo_note),
    provider: text(raw.provider) || "unknown",
    latency_ms: typeof raw.latency_ms === "number" && Number.isFinite(raw.latency_ms) ? Math.max(0, raw.latency_ms) : 0,
  };
  if (!grounded && Array.isArray(raw.steps) && raw.steps.length) warnings.push("Repair steps were withheld because the response was not grounded in a verified reference.");
  if (grounded && raw.needs_confirmation === true && Array.isArray(raw.steps) && raw.steps.length) warnings.push("Repair steps were withheld until the requested clarification is answered.");
  return { result, warnings };
}

/** Build a plain-language narration from the visible diagnosis facts.
 * Never narrate UI badges/status labels or the shorter spoken_summary field.
 * Repair steps are included only when the response is grounded and no
 * clarification is pending (the normalizer already enforces this boundary).
 */
export function buildDiagnosisNarration(result: DiagnosisResponse): string {
  const sections: string[] = [];
  const fault = result.detected_code
    ? `Fault code ${result.detected_code}. ${result.error_meaning || "The exact meaning could not be verified."}`
    : result.error_meaning || "No specific fault code was identified.";
  sections.push(fault);

  if (result.transcript.trim()) sections.push(`What Ustaad heard: ${result.transcript.trim()}`);
  if (result.safety_alert.trim()) sections.push(`Safety first. ${result.safety_alert.trim()}`);
  if (result.needs_confirmation && result.confirm_question?.trim()) {
    sections.push(`Ustaad needs one more detail: ${result.confirm_question.trim()}. Do not proceed with repair steps until this is clarified.`);
  }
  if (result.photo_note?.trim()) sections.push(`Photo observation: ${result.photo_note.trim()}`);
  if (result.probable_causes.length) {
    sections.push(`Possible causes: ${result.probable_causes.map((cause, index) => `${index + 1}. ${cause}`).join(" ")}`);
  }
  if (result.grounded && !result.needs_confirmation && result.steps.length) {
    sections.push(`Suggested checks: ${result.steps.slice(0, 4).map((step, index) => `Step ${index + 1}. ${step}`).join(" ")}`);
  } else if (!result.grounded) {
    sections.push("This fault is not verified against the knowledge base. Repair steps have been withheld. Check the exact equipment model and consult a qualified technician.");
  }
  return sections.join("\n\n");
}


export type CustomerDiagnosisSummary = {
  heading: string;
  explanation: string;
  proposedWork: string;
  uncertainties: string[];
};

export type DiagnosisReasoning = {
  observedEvidence: string;
  extractedCode: string;
  equipmentIdentity: string;
  matchStatus: string;
  matchBasis: string[];
  reference: string;
  checkBasis: string;
  missingEvidence: string[];
  limits: string[];
};

/** Build customer-facing language only from the normalized API response.
 * This intentionally avoids inferring a failed component or promising a repair.
 */
export function buildCustomerDiagnosisSummary(result: DiagnosisResponse): CustomerDiagnosisSummary {
  if (!result.grounded) {
    return {
      heading: result.needs_confirmation ? "One detail still needs confirming" : "No verified fault has been established",
      explanation: result.needs_confirmation
        ? "The recording does not yet provide enough confirmed information to match a specific fault safely."
        : result.detected_code
          ? "The reported code " + result.detected_code + " did not produce a verified knowledge-base match. Its meaning should not be assumed."
          : "The available recording did not establish a specific, verified fault.",
      proposedWork: "Do not quote a part replacement or treat a possible cause as a confirmed repair. Confirm the missing details and arrange a qualified inspection.",
      uncertainties: [
        result.confirm_question || "The exact make, model and displayed fault code still need to be confirmed.",
        "No verified fault meaning or model-specific repair recommendation is available from this response.",
      ],
    };
  }

  const codeLabel = result.detected_code ? "The equipment reported code " + result.detected_code + ". " : "";
  return {
    heading: "What this finding means",
    explanation: codeLabel + "The verified reference associates this code with: " + (result.error_meaning || "a fault described by the manufacturer reference") + ". In everyday terms, the code points to an affected system or function; it does not by itself prove that one particular part has failed.",
    proposedWork: result.steps.length
      ? "The listed checks are the next diagnostic actions from the matched reference. They help a technician narrow down the issue before deciding whether a repair or replacement is actually needed."
      : "The response does not authorise a do-it-yourself repair. A qualified technician should assess the equipment and follow the applicable safety procedure.",
    uncertainties: [
      "The exact model number was not returned, so model-specific applicability still needs to be checked against the equipment rating plate and manual.",
      "A reference-code match is not a physical inspection and does not identify a confirmed failed part.",
      "No parts, labour, repair outcome or final cost have been confirmed by this diagnosis.",
    ],
  };
}

/** Explain the backend's deterministic grounding checks; never ask an LLM to
 * retrospectively invent a rationale.
 */
export function buildDiagnosisReasoning(result: DiagnosisResponse): DiagnosisReasoning {
  const matchBasis = result.grounded
    ? [
        "The detected code is supported by the spoken transcript.",
        "The backend resolved the manufacturer and code to a verified knowledge-base entry.",
        "The backend's code-confidence threshold was met and conflicting or superseded code matches were rejected.",
      ]
    : result.needs_confirmation
      ? [
          "The backend did not accept a verified match and requested clarification instead.",
          "Repair steps remain withheld until the missing information is confirmed.",
        ]
      : [
          "The backend did not find an unambiguous verified knowledge-base match for the available manufacturer/code information.",
          "No fault meaning or repair procedure should be inferred from an unverified result.",
        ];

  return {
    observedEvidence: result.transcript.trim() || "No usable transcript was returned.",
    extractedCode: result.detected_code || "No fault code was extracted.",
    equipmentIdentity: result.grounded
      ? "The backend used manufacturer identity for the verified reference match, but this response does not expose the manufacturer or exact model as structured fields."
      : "Manufacturer and exact model are not confirmed by this response.",
    matchStatus: result.grounded ? "Verified knowledge-base match" : result.needs_confirmation ? "Awaiting clarification" : "Unverified / no match",
    matchBasis,
    reference: result.grounded
      ? [result.source, result.kb_id].filter(Boolean).join(" | ") || "Verified knowledge-base entry"
      : "No verified reference was attached to this response.",
    checkBasis: result.grounded
      ? result.steps.length
        ? "Each suggested check is taken from the matched knowledge-base entry. These are diagnostic checks, not proof that a component has failed."
        : "The matched entry did not return technician-approved steps for this response; escalate to a qualified technician."
      : "No repair checks are justified until the code and equipment identity are verified.",
    missingEvidence: [
      "Exact equipment model / rating-plate details are not present in the diagnosis response.",
      "No physical measurements or on-site component tests were returned.",
    ],
    limits: [
      "The transcript records what was said; it does not independently verify the physical symptom.",
      "The code match does not establish the exact failed component, required part, repair duration or price.",
    ],
  };
}

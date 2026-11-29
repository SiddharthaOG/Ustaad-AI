/** @typedef {import("@/lib/api/contracts").DiagnosisResponse} DiagnosisResponse */

/** Carry only observed diagnosis facts into editable billing notes; never invent charges or elevate an ungrounded meaning. */
/** @param {DiagnosisResponse | null} diagnosis @returns {string} */
export function buildDiagnosisBillingContext(diagnosis) {
  if (!diagnosis) return "";
  return [
    diagnosis.transcript ? `Customer complaint (recorded): ${diagnosis.transcript}` : "",
    diagnosis.detected_code ? `Equipment code extracted: ${diagnosis.detected_code}` : "",
    diagnosis.grounded && diagnosis.error_meaning ? `Reference-grounded code meaning: ${diagnosis.error_meaning}` : "",
    diagnosis.source ? `Knowledge reference: ${diagnosis.source}` : "",
    diagnosis.grounded
      ? "Verification: Reference-grounded response; confirm exact equipment model and inspect before quoting work."
      : "Verification: NOT VERIFIED. Do not treat candidate causes or repair steps as confirmed. Technician inspection is required.",
  ].filter(Boolean).join("\n");
}

import type { DiagnosisResponse } from "@/lib/api/contracts";
import { buildCustomerDiagnosisSummary, buildDiagnosisReasoning } from "@/lib/api/diagnosis-response";

type Props = {
  result: DiagnosisResponse | null;
  loading: boolean;
  error: string;
  hasSubmitted: boolean;
  warnings?: string[];
  onRetry?: () => void;
  onSpeak?: () => void;
  onCopy?: (value: string, label: string) => void;
  speechLoading?: boolean;
  speechError?: string;
  speechAudioUrl?: string;
  isDemo?: boolean;
  safetyFirst?: boolean;
  foodSafety?: boolean;
};

export function DiagnosisResult({
  result, loading, error, hasSubmitted, warnings = [], onRetry, onSpeak, onCopy,
  speechLoading = false, speechError = "", speechAudioUrl = "",
  isDemo = false, safetyFirst = false, foodSafety = false,
}: Props) {
  const baseCustomerSummary = result ? buildCustomerDiagnosisSummary(result) : null;
  const customerSummary = baseCustomerSummary && safetyFirst
    ? { ...baseCustomerSummary, proposedWork: "Safety-first scenario: stop work, keep clear of exposed wiring and safety devices, and arrange assessment by a qualified technician. No DIY repair is authorised." }
    : baseCustomerSummary;
  const reasoning = result ? buildDiagnosisReasoning(result) : null;

  return (
    <section className={`panel result-panel ${isDemo ? "is-demo-result" : ""}`} aria-labelledby="diagnosis-heading" aria-live="polite">
      <div className="result-top">
        <div>
          <span className="step-label">STEP 02 · USTAAD’S FINDINGS</span>
          <h2 id="diagnosis-heading">Diagnosis overview</h2>
        </div>
        {result && <span className={result.grounded ? "grounded-tag" : "unverified-tag"}>{result.grounded ? (isDemo ? "SAMPLE REFERENCE" : "VERIFIED SOURCE") : "NEEDS VERIFICATION"}</span>}
        {loading && <span className="loading-tag">ANALYSING</span>}
      </div>

      {loading ? (
        <div className="diagnosis-state diagnosis-loading-state" role="status" aria-live="polite">
          <span className="diagnosis-spinner" />
          <div><strong>Ustaad is examining the symptoms…</strong><p>Listening to the recording, checking available references and preparing the findings.</p></div>
          <div className="diagnosis-skeleton" aria-hidden="true"><i /><i /><i /></div>
        </div>
      ) : error ? (
        <div className="diagnosis-error" role="alert">
          <strong>We couldn’t complete the diagnosis.</strong>
          <p>{error}</p>
          <small>Your recording stays here. Check the connection, then retry with the same recording or retake it.</small>
          {onRetry && <button type="button" className="diagnosis-retry" onClick={onRetry}>Retry with the same recording</button>}
        </div>
      ) : !result ? (
        <div className="empty-result diagnosis-empty-state">
          <span className="diagnosis-empty-mark" aria-hidden="true">⌁</span>
          <strong>{hasSubmitted ? "Your findings are being prepared" : "Ready when you are"}</strong>
          <p>{hasSubmitted ? "The diagnosis will appear here as soon as analysis completes." : "Record or upload the equipment symptoms, then select Analyse the problem. Ustaad will show the result and whether it is grounded in a reference."}</p>
        </div>
      ) : (
        <>
          {warnings.length > 0 && <div className="diagnosis-response-warning" role="status"><strong>Incomplete response</strong><ul>{warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul></div>}
          <div className="fault-title">
            <div className="fault-icon">⌁</div>
            <div>
              <strong>{result.detected_code ? "Extracted equipment code: " + result.detected_code : (safetyFirst ? "No verified diagnosis displayed" : result.error_meaning || "No specific fault code identified")}</strong>
              <small>{safetyFirst ? "A qualified technician must assess the equipment." : result.error_meaning || (result.grounded ? "Matched against verified service information." : "The available information is not enough to verify a specific fault.")}</small>
            </div>
            <span className={result.grounded ? "confidence verified-confidence" : "confidence"}>{result.grounded ? "Grounded" : "Unverified"}</span>
          </div>

          {safetyFirst && <div className="scenario-safety-callout" role="alert"><strong>Safety-first mode · no DIY repair instructions</strong><p>This scenario deliberately withholds repair steps. Do not touch exposed wiring, bypass safety devices or open electrical/refrigerant circuits. Stop work and arrange assessment by a qualified technician.</p></div>}
          {foodSafety && <div className="scenario-safety-callout" role="status"><strong>Protect the stored food</strong><p>Move perishable stock to verified working refrigeration or approved cold storage, minimise door opening and follow applicable local food-safety guidance. Do not rely on smell or appearance to decide whether food is safe.</p></div>}
          {foodSafety && !result.grounded && <div className="source-note" role="status">No refrigerator-specific grounded result is available from this response. Ustaad will not reuse air-conditioner guidance to invent a refrigerator fault meaning or repair procedure. Escalate to a qualified refrigeration technician.</div>}
          {result.detected_code && <div className="source-note code-extraction-note"><strong>Equipment code extracted: {result.detected_code}</strong><p>The code came from the diagnosis response. Its meaning is actionable only when matched to the exact equipment make and model.</p></div>}
          <div className="diagnosis-transcript">
            <div className="diagnosis-section-heading"><strong>What Ustaad heard</strong>{result.transcript && onCopy && <button type="button" className="quiet-copy-button" onClick={() => onCopy(result.transcript, "Transcript")}>Copy</button>}</div>
            <p>{result.transcript || "No transcript was returned. Please verify the recording or provide the symptoms again."}</p>
          </div>

          {customerSummary && (
            <section className={"customer-explanation " + (result.grounded ? "is-grounded" : "is-unverified")} aria-labelledby="customer-explanation-title">
              <div className="diagnosis-section-heading"><strong id="customer-explanation-title">Customer-ready explanation</strong><span>{result.grounded ? "REFERENCE-BASED" : "NOT VERIFIED"}</span></div>
              <h3>{customerSummary.heading}</h3>
              <p>{customerSummary.explanation}</p>
              <div className="customer-work-note"><strong>What happens next</strong><p>{customerSummary.proposedWork}</p></div>
              <div className="customer-uncertainty"><strong>What is still uncertain</strong><ul>{customerSummary.uncertainties.map((item) => <li key={item}>{item}</li>)}</ul></div>
            </section>
          )}

          {reasoning && (
            <details className="diagnosis-reasoning" open>
              <summary><span><strong>Why this diagnosis?</strong><small>Evidence and backend match checks</small></span><span className={result.grounded ? "reasoning-status verified" : "reasoning-status"}>{reasoning.matchStatus}</span></summary>
              <div className="reasoning-content">
                <div className="reasoning-grid">
                  <div><span className="reasoning-label">OBSERVED INPUT</span><p>{reasoning.observedEvidence}</p></div>
                  <div><span className="reasoning-label">EXTRACTED CODE</span><p>{reasoning.extractedCode}</p></div>
                  <div><span className="reasoning-label">MAKE / MODEL</span><p>{reasoning.equipmentIdentity}</p></div>
                </div>
                <div className="reasoning-block"><span className="reasoning-label">WHY THE BACKEND ACCEPTED / REJECTED THE MATCH</span><ul>{reasoning.matchBasis.map((item) => <li key={item}>{item}</li>)}</ul></div>
                <div className="reasoning-block"><span className="reasoning-label">KNOWLEDGE-BASE REFERENCE</span><p>{reasoning.reference}</p></div>
                <div className="reasoning-block"><span className="reasoning-label">WHY THESE CHECKS?</span><p>{reasoning.checkBasis}</p></div>
                <div className="reasoning-grid reasoning-caveats">
                  <div><span className="reasoning-label">MISSING EVIDENCE</span><ul>{reasoning.missingEvidence.map((item) => <li key={item}>{item}</li>)}</ul></div>
                  <div><span className="reasoning-label">WHAT CANNOT BE CONCLUDED</span><ul>{reasoning.limits.map((item) => <li key={item}>{item}</li>)}</ul></div>
                </div>
              </div>
            </details>
          )}

          {result.safety_alert?.trim() && (
            <div className="safety-alert" role="alert">
              <span className="safety-symbol">!</span>
              <div><strong>Safety first</strong><p>{result.safety_alert}</p></div>
            </div>
          )}

          {result.needs_confirmation && result.confirm_question && (
            <div className="confirmation-question">
              <strong>Ustaad needs one more detail</strong>
              <p>{result.confirm_question}</p>
            </div>
          )}
          {result.needs_confirmation && <div className="source-note" role="status">Answer the clarification before following any repair steps. Ustaad has withheld those steps until the missing detail is confirmed.</div>}

          {result.photo_note && (
            <div className="photo-observation"><strong>Photo observation</strong><p>{result.photo_note}</p></div>
          )}

          {!safetyFirst && !(foodSafety && !result.grounded) && result.probable_causes.length > 0 && (
            <div className="causes-block">
              <div className="steps-heading">Possible causes <span>{result.grounded ? "FROM VERIFIED REFERENCE" : "UNCONFIRMED"}</span></div>
              {!result.grounded && <p className="unverified-note">These are possibilities, not confirmed faults. Verify the equipment model and symptoms before repair.</p>}
              <ul>{result.probable_causes.map((cause, index) => <li key={`${index}-${cause}`}>{cause}</li>)}</ul>
            </div>
          )}

          {!safetyFirst && result.grounded && result.steps.length > 0 && (
            <>
              <div className="steps-heading">Suggested checks <span>UP TO 4 STEPS</span></div>
              <ol className="repair-steps">
                {result.steps.slice(0, 4).map((step, index) => (
                  <li key={`${index}-${step}`}><span>{index + 1}</span><div><p>{step}</p></div></li>
                ))}
              </ol>
            </>
          )}

          {!result.grounded && (
            <div className="source-note"><span>ⓘ</span> No verifiable knowledge-base identity was returned. Do not treat this as a confirmed diagnosis. Repair steps are withheld until the fault can be verified.</div>
          )}
          {result.grounded && (result.source || result.kb_id) && (
            <div className="source-note"><span>ⓘ</span> Reference: {result.source || "Verified knowledge base"}{result.kb_id ? ` · ${result.kb_id}` : ""}</div>
          )}

          {!safetyFirst && !(foodSafety && !result.grounded) && result.spoken_summary && (
            <div className="spoken-summary">
              <div><div className="diagnosis-section-heading"><strong>Ustaad’s summary</strong>{onCopy && <button type="button" className="quiet-copy-button" onClick={() => onCopy(result.spoken_summary, "Summary")}>Copy</button>}</div><p>{result.spoken_summary}</p></div>
              {onSpeak && (
                <button type="button" onClick={onSpeak} disabled={speechLoading} aria-label="Generate spoken diagnosis">
                  {speechLoading ? "Preparing audio..." : speechAudioUrl ? "Generate again" : "Listen"}
                  <span aria-hidden="true">{speechLoading ? "..." : "Play"}</span>
                </button>
              )}
              {speechError && <p className="speech-error" role="alert">{speechError}</p>}
              {speechAudioUrl && (
                <div className="speech-playback" role="group" aria-label="Spoken diagnosis playback">
                  <span>Audio ready. Press play to listen</span>
                  <audio className="speech-player" controls preload="metadata" src={speechAudioUrl}>
                    Audio playback is not supported by this browser.
                  </audio>
                </div>
              )}
            </div>
          )}
          <div className="diagnosis-meta">{isDemo ? "Sample scenario · illustrative reference · not a live diagnosis" : "Processed by " + result.provider + " · " + Math.max(0, Math.round(result.latency_ms)) + " ms"}</div>
        </>
      )}
    </section>
  );
}

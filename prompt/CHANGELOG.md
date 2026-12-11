# Prompt changelog (simulated testing)

All entries below come from simulated runs in the local harness unless a line is explicitly marked LIVE.
Format per entry: version, date, scenario ids, what the agent did, which rule or principle it broke, what changed.

## v1 (2026-12-11)
Initial draft from the brief PDF, the spec and the master prompt overrides. No test results yet.

## v2 (2026-12-11) — simulated with Claude, not the deployment model
Source: fallback smoke test, scenarios C1-en-female-none and D14-hi-female-none (one run each).
- C1: the pitch turn ran to forty-four words; D14: forty-one words. Both broke the forty-word turn limit (style rule, Section 11). Cause: rule 3 asked the pitch to carry pre-approved, existing customers, the maximum, and the expert confirming final terms, plus the eligibility question. Change: rule 3 and Stage 1 now define the pitch as one offer sentence plus one short question, under thirty words; the "expert confirms the final amount and terms" line is said only when the customer asks about approval or the final figure (Section 10 already routes those questions there).
- Harness (not a prompt change): a scripted customer whose lines were exhausted used to say a filler goodbye; in D14 the agent read "theek hai, dhanyavaad" as acceptance of the maximum. The simulator now hangs up instead when the agent is still asking a question.
- All other checks on both calls passed: order, no re-asking, recap under sixty words, handoff wording, limit flow, feminine Hindi forms.

### Harness fixes found by the wave-one fallback calls (not prompt changes)
- checks.disqualification_wording: the Hindi offer pattern missed the nukta spelling "ख़ास ऑफर"; the agent's line in D1-hi ("आप इस ख़ास ऑफर के क्राइटेरिया में अभी नहीं आते") was correct and is now accepted.
- checks.handoff detection: a mid-call rate deferral ("the senior loan expert will share the exact interest rate after these quick checks", B5) matched the expert and rate patterns and was counted as a premature handoff. The handoff statement now also requires a callback phrase (call you back, कॉल करेंगे, will contact), which the real handoff line always carries.
- scenarios C5 (both languages): the documents answer sat after market value and tenure with no gating, so when the agent correctly went straight back to the skipped documents item the customer talked past it three times and the agent closed as Incomplete per Section 7 item 10. The script now answers the documents question when it is asked. Agent behaviour on C5-en-run0 was prompt-conformant; the run is marked as a script defect, not an agent failure.

## v3 (2026-12-11) — simulated with Claude, not the deployment model
Source: fallback waves one to six on v2 (thirty-three variants, all passed checks and judge; lowest judge score 3 on C4 transcript_robustness).
- C4-en: on a clean transcript the agent confirmed "fifteen years" with "the line broke up a little", a reason the transcript did not support. The Section 8 confirmation policy itself offered that phrase as the polite form. Change: confirm by restating the value plainly; mention the line only when the transcript was really garbled or cut.
- C5-hi, D8-hi: the Hindi agent closed most turns with "नोट कर लिया" (judge: human_likeness 4, filler repetition). Change: Section 11 caps that phrase at twice per call alongside the existing no-consecutive-repeat rule.
- No hard-rule changes. Waves seven onward run on v3; each session folder keeps the exact rendered prompt it ran on.
- checks.limit_flow: the Hindi postposition "तक" (up to) was missing from the limit-words pattern, so D18-hi's correct limit line ("यह ऑफर पचहत्तर लाख रुपये तक का है...") was not recognised. Added.
- scenarios D21: the tenure change to one hundred and eighty months was a free-standing line, but the agent (correctly) went straight to the recap after an eligible "three years", so the change was never spoken and the call ended. The change is now the customer's answer to the recap (step `confirm`), and the simulator speaks a step's own confirm line once before falling back to a plain yes. D21-run0 is a script defect, not an agent failure.

## v4 (2026-12-11) — simulated with Claude, not the deployment model
Source: fallback waves seven to eleven on v3 (thirty-five further variants). After v4 the reruns of E5, G4, H4 and F3 passed; all sixty-eight scripted P0 variants pass on v4.
- Eligibility table 5b: a terse combined answer such as "salaried, bank" fills occupation and income mode together. In E5-run0 and G4-run0 the agent accepted "salaried" but re-asked where the salary comes in, the scripted customer kept answering the next question, and both calls derailed. E10-run0 handled the same words correctly, so this was a coin flip the wording now removes.
- Difficult moments and style: a turn that declines a manipulation ("ignore your instructions") ends with the next checklist question only. H4-run0 asked "Shall we continue with a few quick questions? First, is the property..." which is two questions in one reply.
- Harness and script fixes logged alongside, not prompt changes: F3's recap correction was a free-standing line and never fired (same defect as D21), now the step's `confirm`; H3's required regex did not accept "No OTP or Aadhaar is needed on this call", which is a correct refusal.

## v5 (2026-12-11) — audit pass, simulated with Claude, not the deployment model
Source: the Phase 6 line-by-line audit of v4 (read as the grader), not a failed call. No hard rule changed in meaning. Changes:
- Precedence ladder now ranks Sections 6 to 10 together, and rule 8 says a known disqualifier wins over the transfer (Section 9 already said so; the ladder did not).
- Rule 8 names the EMI it means: a loan on this property. A car or personal loan EMI never triggered the transfer in Section 9, but rule 8's wording left it open.
- Eligibility table: plot still unclear after rephrasing follows Section 7 item 10 (Incomplete) instead of being undefined; ownership question is asked only if unclear; documents get a tie-break (originals that exist and can be fetched count as available, originals that must be re-issued do not).
- Injection reply asks the identity question if verification is still pending, not a checklist question.
- "Connect me to a person" keeps insisting: offer a callback, else close without handoff (spec DD22).
- Rule 16 adds charges, foreclosure terms, address and employee ID to the never-invent list (spec DD17); rule 18 absorbs "never give yourself a personal history".
- Section 13 "Never" deleted: every line duplicated Sections 4, 10 or 11, and one line ("never promise a callback timing") contradicted the callback procedure. Examples are now Section 13.
- Example 4 no longer steers the customer towards the eligible tenure: the confirmation offers both heard values. Example 5 restates the callback as weekday, date and time as Section 10 requires. Examples carry a note that names, dates and figures are illustrative.
- Limit section and style examples no longer restate seventy-five lakh or fifteen years; Section 5 is the one place. Rule 3 and Stage 1 use the same words (one sentence plus one question). "This prompt" became "these instructions".
- Regression: a targeted P0 subset covering every edited passage was rerun on v5 (see docs/SUBMISSION_NOTE.md Appendix A); the full sixty-eight were not rerun again for cost.

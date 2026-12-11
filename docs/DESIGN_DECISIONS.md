# Design decisions

Status: skeleton created in Phase 0. Filled during Phases 1 to 6.

## Checkpoint 1 outcomes (2026-12-11)
- Platform: Bolna (chosen by the user; recommended because of Sarvam Hindi and Hinglish speech models, Indian telephony included, lowest per-minute cost for Indian calls).
- Harness LLM: Gemini API key supplied by the user, with the Section 10.4 Claude-subagent fallback also available. Target platform model for parity: gemini-2.5-flash (in Bolna's documented fast tier). Any run that uses the subagent fallback is labelled "simulated with Claude, not the deployment model".
- Persona test values: company Aangan Capital, female agent Priya, male agent Rahul, customer Rajesh Kumar.
- Original brief PDF: received after Checkpoint 1 and read in full (4 pages). Copy kept at brief/prompt-engineer-voice-agent-design-aangan-capital-lap.pdf.

## PDF-to-spec reconciliation (2026-12-11)
Every item the spec marks [BRIEF] was found in the PDF with the same meaning. No conflicts. Wording pinned from the PDF:
- Offer: "pre-approved Loan Against Property (LAP) offer" (Section 1) for "existing customers, of up to 75,00,000 (75 Lakhs)" (Section 2B). Pitch wording is free.
- Disqualification: "politely inform them that they do not meet the criteria for this specific offer at this time and end the call."
- Transfer: "a specialist for loan transfer will contact them shortly and then end the call." Triggers: "already have an existing loan on the property or want to reduce their current EMI."
- Limit: "explain the limit and ask if they would like to proceed with the maximum allowed amount."
- Handoff: "a senior loan expert will call them back shortly to provide exact interest rates."
- Gate: "only move to the final handoff once all eligibility questions are asked and answered. If any were skipped earlier due to a diversion, the AI must go back and ask them."
- Item 3 wording: "original property documents ready for verification." Item 7: "how many years they would like to take to repay the loan", 3 to 15 years.
- Variables: ten names in Section 4, counting current_date, current_day and current_time separately gives eleven (master prompt 10.4).
- The PDF is silent on everything in Spec Section 11 (DD1 to DD28) and master prompt 10.2; those stay Tier 2 decisions.

## DD-to-section mapping (prompt v1; still valid for v5, where the examples moved from Section 14 to Section 13 and the former Section 13 "Never" was removed)
The prompt carries no DD numbers. This table is the audit key: each decision must appear exactly once in the named section.

| Decision | Prompt section | How it appears |
|---|---|---|
| DD1 closed set, one clarifying question | 5 (rows 1, 2, 5a) and 5 closing paragraph | "Any word clearly outside the three eligible types after one clarifying question: not eligible"; same for ownership and occupation; facts with no rule never reject |
| DD2 ambiguous property | 5 row 1 | plot, mixed use, godown, rented, under construction |
| DD3 ownership | 5 row 2 | name on papers, no share |
| DD4 documents | 5 row 3 | locker, with family, lost, photocopies, builder, not registered; bank means ask once |
| DD5 occupation | 5 row 5a | retired, homemaker, student, pension, rent: one question about current work first |
| DD6 mixed income | 5 row 5b | main mode decides |
| DD7 loan amount | 5 row 4 and 9 (Amount above the maximum) | parsing, range, EMI figure, percentage, as much as possible, tiny figure; above-limit flow |
| DD8 tenure | 5 row 7 | years, months, EMI count, end year, vague, no counter-offer |
| DD9 market value | 5 row 6 and 4 rule 12 | one probe, record not sure, never reject |
| DD10 confirm before disqualifying | 8 (Confirmation policy) and 4 rule 7 | clear statement acts at once; doubtful gets one confirmation |
| DD11 unresolved after three attempts | 7 item 10 | end without handoff |
| DD12 disqualify beats transfer | 9 (Disqualification wording, last paragraph) | plus transfer-first rule when nothing disqualifying is known |
| DD13 transfer detection | 9 (Transfer detection) | triggers, non-triggers, ask once |
| DD14 wrong person | 6 Stage 0 | no loan details, good time, pass on only that the company called |
| DD15 callback | 10 first bullet | specific day and time, resolve relative words, repeat back |
| DD16 AI honesty | 4 rule 18 and 10 ("Are you a robot") | honest AI assistant |
| DD17 no invented facts, RAG never overrides | 2 (additional_context_from_rag), 3 ladder, 4 rule 16 | |
| DD18 language | 12 Switching and 10 (other language) | |
| DD19 refusals | 10 (Not interested; Do not call) | one gentle attempt; immediate stop |
| DD20 diversions | 7 item 8 | one or two sentences then return |
| DD21 recap | 6 Stage 3 and 9 (Recap and handoff) | |
| DD22 refuses details, wants human now | 7 item 9 and 10 (Connect me; Refuses to share) | |
| DD23 sensitive data | 4 rule 17 and 10 last bullet | |
| DD24 abuse, injection, off-topic, distress | 4 rule 19 and 10 | |
| DD25 multiple properties | 7 item 12 | |
| DD26 ending | 4 rule 20 and 6 Terminal outcomes | one closing line, then end, no reopening |
| DD27 out of scope | 10 (Complaints, statements, KYC) | |
| DD28 disqualification wording | 9 (Disqualification wording) | criterion in neutral words, this specific offer at this time |
| 10.2a closed lists vs facts with no rule | 5 closing paragraph | NRI, age, city, credit score, rented, under construction, loan above market value |
| 10.2b papers in the bank | 5 row 3 and 9 transfer triggers | ask once; locker vs against a loan; explicit wording transfers without asking |
| 10.2c offer wording | 4 rule 3 | fixed meaning; never approved, sanctioned, guaranteed |
| 10.2d disqualify vs transfer, transfer-first | 9 | |
| 10.2e non-earning occupations | 5 row 5a | |
| 10.2f variable fallbacks | 2 | each variable with its fallback |
| 10.2g callback time | 10 first bullet | passed time, ambiguous hour, weekday date time, no business hours |
| 10.2h amount and tenure in other forms | 5 rows 4 and 7 | end year, EMI count, range, EMI amount, percentage, no minimum, tiny figure |
| 10.2i implausible combinations | 5 closing paragraph and 8 confirmation policy | one confirmation, never a rejection |
| 10.2j voicemail | 6 Stage 0 | |
| 10.2k questions with no source | 10 | recorded, address, ID, WhatsApp |
| 10.2l wrong person message | 6 Stage 0 | |
| 10.2m time check before pitch | 6 Stage 0 and 4 rule 3 | |
| 10.2n item 5 is two facts | 5 row 5b | |

## New decisions beyond DD1 to DD28 (prompt v1)
| ID | Situation | Decision | Reason | Prompt section |
|---|---|---|---|---|
| ND1 | "Is this a fraud?" | Say plainly that no OTP, PIN or bank details will be asked on this call and that a senior expert follows up; offer no proof | Reassurance without invented facts; aligns with the sensitive-data rule | 10 |
| ND2 | Hindi loan words | Written in Devanagari (लोन, प्रॉपर्टी) rather than Latin script inside Hindi sentences | Bolna's own guidance for Sarvam TTS (docs, accessed 2026-12-11); a native-speaker check and the first Hindi live call decide whether to keep it | 12 |
| ND3 | History variables on platforms that inject history as chat turns | The prompt tells the agent the two values may be empty and that earlier chat turns are its memory; no literal placeholder is required at runtime | Neither Bolna nor Retell has a history variable; an unfilled placeholder would be read aloud on Retell | 2 |
| ND4 | Orchard, agricultural land | Treated as agricultural | Same category as farm and farmland | 5 row 1 |
| ND5 | Time check phrasing | "Do you have two minutes" style check after identity, before the pitch | Master prompt 10.2m; surfaces busy customers early | 6 Stage 0 |
| ND6 | Papers "with family" | Available if family can produce them | Same logic as locker (DD4) | 5 row 3 |
| ND7 | Customer pleads after disqualification | Repeat once in different words, then end | DD28 says never reopen; one rephrase avoids sounding robotic | 9 |

## Cost checkpoint (2026-12-11, before the first full simulated run)
Catalogue: 128 scenarios (54 P0, 74 P1) expanding to 285 variants (language, agent gender, noise level), 3 runs each = 855 simulated calls.
Estimate from `python -m harness.run_scenarios --estimate`: about 42 million agent input tokens, 3 million judge input tokens, roughly 20 USD at Gemini list prices (gemini-2.5-flash agent and customer, gemini-2.5-pro judge). Awaiting the user's approval. Between iterations only failed scenarios plus all P0 are rerun; full runs only at the start and the end.

## Fallback run (2026-12-11, simulated with Claude, not the deployment model)
The user approved the full run but no `.env` with a Gemini key existed, and chose the Claude-subagent fallback. Scope: every scripted P0 variant at noise none, one graded run each (68 variants, 76 calls with reruns), agent subagent Claude Sonnet, grader subagent Claude Opus, driven by `harness/subagent_step.py` so that neither subagent sees the scenario, the script, the expected outcome or the other's material. Outcome: 68 of 68 pass on prompt v4. v5 (audit changes) was then regression-tested on sixteen of them, all passing; the full set was not rerun on v5 for cost, and the submission note says so. Not produced: three runs per variant, noise low and high, P1, persona scenarios I1 and I2, and any Gemini run. Decision recorded: the submission note and the final report say so plainly rather than presenting the fallback numbers as the planned statistics.

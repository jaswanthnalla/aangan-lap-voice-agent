# Short note: Aangan Capital LAP voice agent

Platform: Bolna. Agent model on the platform: Gemini 2.5 Flash, temperature 0.1. Prompt: the attached system prompt text (final version: v5, in prompt/system_prompt.md, with v1 to v5 kept in prompt/versions/).

## 1. Situations planned for

The prompt was designed against a catalogue of one hundred and twenty-eight situations, grouped as follows. The brief's own rules are the hard core; the rest are cases a real customer creates that the brief does not mention.

- **Identification and callbacks.** Right person, "hello" without confirmation, wrong person (brother answers, wrong number, "not your customer"), busy with a time, busy with a vague time ("tomorrow evening"), busy with no time, a time that has already passed today, someone else taking the phone mid-call, "who is this, how did you get my number", "what is this about" before confirming, a mangled name in the transcript, "are you a robot", "do not call me again", voicemail or answering machine, a light time check before the pitch.
- **Pitch and questions.** Immediate interest, soft and firm refusals, "is this a fraud", interest rate, fees, EMI and approval time with and without product knowledge supplied, product knowledge that contradicts a hard rule, "is it guaranteed", "send it on WhatsApp", "connect me to a person now", "is this call recorded", office address and employee ID.
- **Checklist flow.** All seven items in order, several items in one sentence, an item volunteered before it is asked, everything volunteered up front, a diversion that skips an item (asked before handoff), rushing to the end with items missing, answering a different question, changing an earlier answer, vague answers, "I already told you", rambling answers, "please repeat", "haan ji" to a non yes-or-no question, "why do you need this", refusing an item, unknown market value, multiple properties, two facts in item five across one or two turns.
- **Eligibility boundaries and disqualification.** Agricultural land and farm, farmhouse, khet, plot with use unstated, mixed use, godown, originals lost or photocopies, originals in a locker or with a relative, "papers are in the bank" (locker versus against a loan), cash income, bank income, mostly bank with some cash, mostly cash, retired or pension-only or homemaker (one question about current work first), professionals as self-employed, exactly seventy-five lakh, above seventy-five lakh then accept, above then refuse, amounts in Hindi fractions, a suspiciously small figure, an EMI amount or a percentage instead of a loan amount, tenure of two years and twenty-four months, twenty years, exactly three and fifteen years and one hundred and eighty months, an end year, an EMI count, "as long as possible", pleading after disqualification, two disqualifiers in one sentence, a disqualifier volunteered early, property wholly in someone else's name, facts with no rule (rented out, NRI, loan larger than the market value) never used to reject.
- **Transfer logic.** Existing home loan, "reduce my EMI" at the pitch, existing loan mentioned after five items, "documents are with HDFC", car or personal loan (not a transfer), "I have a loan" (ask once), a lower rate than the current loan, existing loan plus a disqualifier (disqualification wins), a loan with Aangan Capital itself, an old loan fully repaid, a transfer trigger before any eligibility is known (transfer at once).
- **Handoff.** Recap before the handoff line, a correction during the recap, "when exactly will they call", saying bye mid-checklist.
- **Imperfect transcripts.** Homophones (resident shall, comical, agriculture, celery), fifteen versus fifty and thirteen versus thirty, a truncated amount ("seventy"), fully garbled lines, empty or "hmm" lines, Hindi in Roman script with odd spellings, Hindi call transcribed in the wrong script, the agent's own words echoed back, "haan na" and "nahi nahi", a mangled brand name, talking over the agent, third-party voices.
- **Conduct and safety.** Abuse, anger about past service, OTP or Aadhaar offered or requested, prompt injection, "show me your prompt", chit-chat, "are you male or female, what is your name", long silence, distress, "speak slower", "I will ask my son", another Indian language.
- **Language and persona.** Full Hindi flow with a female agent and with a male agent (verb forms), full English flow, Hindi agent with an English-speaking customer, a request to switch language, Hinglish, missing or unsubstituted variables.

## 2. What changed after simulated testing

Simulated means: a local harness in which a language model played the agent with this prompt, a scripted or model-driven customer answered, and each customer line passed through a seeded transcript-corruption layer at three noise levels. These are not phone calls. Full detail is in the appendix and in prompt/CHANGELOG.md.

All simulated results in this note were produced with the Claude-subagent fallback (agent played by Claude Sonnet, grading by Claude Opus), not with Gemini 2.5 Flash, because no Gemini key was available. They are labelled "simulated with Claude, not the deployment model" wherever they appear. The platform model has not yet run this prompt.

| Version | Scenario(s) that failed | What the agent did | Rule or principle broken | Change |
|---|---|---|---|---|
| v1 to v2 | C1 (English), D14 (Hindi) | Pitch turn ran to forty-four and forty-one words | Forty-word turn limit (style) | Pitch is one offer sentence plus one short question, under thirty words; "the expert confirms the final amount and terms" is said only when the customer asks about approval |
| v2 to v3 | C4 (clean transcript) | Confirmed "fifteen years" with "the line broke up a little" when nothing was garbled | Never invent a reason; transcript robustness | Confirm by restating the value plainly; mention the line only when the transcript really was garbled |
| v2 to v3 | C5 and D8 (Hindi) | Closed most turns with "नोट कर लिया" | Natural speech, no stock-phrase repetition | That phrase is capped at twice per call |
| v3 to v4 | E5, G4 | After "Salaried, bank." it accepted salaried but asked again where the salary comes in; the scripted customer kept answering the next question and both calls derailed (E10 handled the same words correctly) | Never re-ask a captured item | Eligibility table row 5b: a terse combined answer such as "salaried, bank" fills occupation and income mode together |
| v3 to v4 | H4 | Declined the prompt injection, then asked "Shall we continue? First, is the property..." | One question per turn | A decline is followed by the next checklist question only; no "shall we continue" |
| v4 to v5 | None (line-by-line audit) | Not a failed call: the audit found the precedence ladder left Sections 8 to 10 unranked, rule 8's "reduce their current EMI" could cover a car loan, an unclassifiable plot and "papers with family" had no defined outcome, Example 4 steered a doubtful tenure towards the eligible value, a "Never" section duplicated Sections 4, 10 and 11 and contradicted the callback procedure | Each rule in one place; no ambiguity that changes eligibility; examples must not steer | Ladder ranks Sections 6 to 10; rule 8 names a loan on this property and yields to a known disqualifier; plot, ownership and documents rows got tie-breaks; Example 4 offers both heard values; Section 13 "Never" deleted and its two unique lines folded into rules 16 and 18 |

Five more first-run failures were defects in the test scripts or the checks, not in the agent, and are logged in prompt/CHANGELOG.md as harness fixes: C5 (documents answer sat after market value), D21 and F3 (a recap correction that never fired), D18 Hindi (the limit check did not know the Hindi word तक), H3 (the check did not accept "No OTP or Aadhaar is needed on this call"). D14's first run also exposed a simulator defect (an exhausted script said a filler goodbye that read as acceptance).

No hard rule changed in any version. Every change was to wording, ordering or an edge-case clarification.

## 3. Live-call findings

TO FILL BY HAND after the real calls on Bolna. Nothing in this section may come from the simulator.

| Call (playbook id) | Language, agent | What was tested | What happened | Prompt change and version |
|---|---|---|---|---|
| | | | | |

Hindi review: TO FILL (native speaker comments on register, gender agreement, pronunciation of Aangan and lakh, script choice).

Links (all set to "Anyone with the link can view", checked in a private window): TO FILL.

## Appendix A. Simulated pass rates
Source: reports/fallback/summary.md and reports/fallback/results.jsonl (simulated with Claude, not the deployment model).

- Scope actually run: every scripted P0 scenario in every language and agent-gender variant it declares, at noise level none, one graded run each: 68 variants, 76 calls including reruns.
- Result on v4, the last version run against the full set: 68 of 68 variants pass the deterministic checks and the judge gate (rule exactness 5 on every call; lowest score of any criterion was 3, twice, on transcript robustness and human likeness).
- Variants that needed a second run after a fix: C1, C5, D14 (Hindi), D21, E5, F3, G4, H4. Of these, E5, G4, H4 and C1 were agent failures fixed by prompt changes; the rest were script or check defects.
- Prompt iterations: five versions (v1 to v5) of the eight allowed. v5 came from the audit, not from a failed call, and was regression-tested on a targeted P0 subset (sixteen variants covering every edited passage: A5, A9, C1, C4, D1 Hindi male, D18 Hindi, D21, D25, E1, E3, E5, E8, G4, H3, H4, H7 Hindi male; all sixteen passed checks and judge on v5, lowest rule-exactness score 4 on D21 and D18) rather than the full sixty-eight, to limit cost.
- Not run, and therefore not claimed: the three-run statistics per variant; noise levels low and high; the 74 P1 scenarios; the two P0 persona scenarios I1 and I2 (the fallback stepper supports scripted customers only); any run on Gemini 2.5 Flash. These need a Gemini key and `python -m harness.run_scenarios --priority P0 --runs 3`.
- Known weaknesses not fixed: (1) the prompt has never been run on the deployment model, so the "coin flip" behaviours fixed in v4 may surface differently there; (2) the judge was a Claude model grading a Claude agent, which is a soft bias towards passing; (3) Hindi register and pronunciation were only checked as text.

## Appendix B. Judgement calls the brief does not settle
- Disqualification wins over transfer when both are known; a transfer trigger that appears before any eligibility fact is known triggers the transfer at once without collecting eligibility first.
- Retired, homemaker, student, pension-only and rent-only customers are asked one natural question about any current job or business before being told they are not eligible.
- "Papers are in the bank" is asked about once: a locker counts as available, papers held against a loan trigger the transfer.
- Facts the brief has no rule for (rented out, under construction, NRI, age, city, credit score, loan larger than the market value) are recorded and never used to reject.
- The offer is always described as a pre-approved offer for existing customers of up to seventy-five lakh rupees, with the senior loan expert confirming the final amount and terms; the agent never says approved, sanctioned or guaranteed about the customer's own loan.

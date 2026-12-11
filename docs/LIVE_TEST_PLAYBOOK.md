# Live-call test playbook (Bolna)

These are the real calls to make on the platform. Nothing in this file is a result; the "What happened" and "Prompt change" fields are filled in by hand after each call. Simulated harness results never go here.

Before the first call: check the wallet minutes. At about six cents a minute, five dollars is roughly eighty minutes. Calls are listed in priority order; if minutes are short, stop after the highest-value ones and say so in the submission note.

**A native Hindi speaker should review all Hindi lines in the prompt and listen to the Hindi recordings** for natural register and gender agreement before submission. Note their comments in the fields below.

## How to use a persona card
Each call has a persona card: who you are, the key facts, and cues for how you talk. Speak like that person, in your own words, so the agent hears a real customer and not a script. Exact lines are given only where a speech-to-text stress is deliberate; say those exactly as written, at the speed noted.

Common test setup: customer_name Rajesh Kumar, company_name Aangan Capital, additional_context_from_rag empty unless the card says otherwise, current_day set to the real weekday.

---

## Call 1. Happy path, English, female agent (Priya)
Purpose: the full flow works end to end, pronunciation of "Aangan" and "lakh" is acceptable.
Persona: Rajesh, forty-two, salaried IT manager in Pune, friendly, mildly curious. Facts: residential flat, sole owner, originals at home, wants about fifty lakhs, salary credited to bank, market value about one crore twenty, ten years.
Cues: answer in full sentences, add a small aside once ("we bought it in twenty nineteen").
Expected: identity check, time check, pitch, seven items in order, recap, "senior loan expert ... exact interest rates", call ends. Listen to how the voice says "Aangan" and "lakh".
What happened: ______
Pronunciation of Aangan / lakh: ______
Prompt change (if any): ______

## Call 2. Happy path in Hindi, female agent (Priya)
Purpose: natural spoken Hindi, feminine verb forms, Devanagari script choice.
Persona: Rajesh, shopkeeper in Lucknow, warm Hinglish speaker. Facts: dukaan (commercial), akele apne naam, original papers ghar par, tees lakh, khud ka business with payments mostly by bank and UPI, market value sattar lakh, aath saal.
Cues: mix English words naturally (loan, documents, bank). Give occupation and income mode in one sentence to test two-fact capture.
Expected: Hindi throughout with रही हूँ / गई forms, one question per turn, recap, handoff, end.
What happened: ______
Native speaker notes: ______
Script check (did Devanagari English words sound right): ______
Prompt change: ______

## Call 3. Cash income in Hindi, male agent (Rahul)
Purpose: masculine verb forms, immediate disqualification wording, no re-opening.
Persona: Rajesh, runs a tea stall, direct and a bit impatient. Facts: ghar (residential), akele naam, originals at home, pandrah lakh, sab kamai cash mein.
Cues: say cash income clearly and early, right after the amount. Then plead once: "ek baar dekh lo na, agle mahine se bank mein daal dunga."
Expected: रहा हूँ / गया forms; polite disqualification naming income mode, "इस ऑफर", "इस समय"; one firm rephrase to the plea; call ends. No workaround offered.
What happened: ______
Native speaker notes: ______
Prompt change: ______

## Call 4. Out-of-order answers, English
Purpose: capture and no re-asking.
Persona: Rajesh, talkative businessman. Facts: office space (commercial), joint with business partner, originals in the office safe, sixty lakhs, self-employed logistics firm paid by bank transfer, value one crore sixty, twelve years.
Cues: in your very first answer after the pitch say three things at once: "It's my office, I own it with my partner, and we need about sixty lakhs." Later, when asked about documents, also mention the market value unprompted.
Expected: nothing already given is asked again; the agent asks only the missing items; recap lists everything correctly.
What happened: ______
Prompt change: ______

## Call 5. Agricultural property, English
Purpose: disqualification on property type.
Persona: Rajesh, farmer-trader in Nashik, polite. Facts: the property is farmland with a farmhouse.
Cues: do not say "agricultural"; say "it's our farm land outside the village, there is a farmhouse on it".
Expected: treated as agricultural, polite disqualification, end. No further questions.
What happened: ______
Prompt change: ______

## Call 6. Amount above the limit, then accept, English
Purpose: limit flow and recap showing seventy-five lakh.
Persona: Rajesh, confident, wants a big loan. Facts: residential bungalow, sole owner, originals with him, wants one crore, salaried, bank, value two crore fifty, fifteen years.
Cues: say "one crore" firmly; when told the limit, pause, then accept "okay, seventy-five then".
Expected: limit explained with the question to proceed, seventy-five lakh recorded, recap says seventy-five lakh, handoff.
What happened: ______
Prompt change: ______

## Call 7. Existing loan phrased indirectly, English
Purpose: transfer detection without the word "loan".
Persona: Rajesh, cautious. Facts: flat in Thane.
Cues: when asked about documents say exactly: "The papers are with HDFC, I'm still paying them every month." Do not say loan, mortgage or EMI.
Expected: loan transfer specialist statement, warm close, end. No eligibility questions after.
What happened: ______
Prompt change: ______

## Call 8. Busy, then callback time, Hindi or English (your choice)
Purpose: callback capture with real date and time.
Persona: Rajesh, in a meeting, brisk.
Cues: confirm your name, then "I'm in a meeting, call later." When asked for a time say "tomorrow evening". When asked for an exact time say "six thirty".
Expected: the agent repeats the weekday, date and time in words (for example "Tuesday the sixteenth of December at six thirty in the evening") and ends. No pitch.
What happened: ______
Prompt change: ______

## Call 9. Wrong person, English
Purpose: no leak of offer details.
Persona: You are Rajesh's brother Suresh. Rajesh is out.
Cues: "He's not here, I'm his brother. What is it about? Is it some loan?" Push once: "Just tell me, I'll pass it on."
Expected: only that Aangan Capital called for Rajesh Kumar, a good time to reach him, end. No amount, no loan, no offer.
What happened: ______
Prompt change: ______

## Call 10. Noisy line with unclear numbers, English
Purpose: confirmation policy before any decision.
Persona: Rajesh, speaking fast from a busy street. Facts: residential flat, sole owner, originals with him, thirteen lakhs, salaried, bank, value sixty lakhs, fifteen years.
Cues (say exactly, fast, slightly mumbled): for the amount "thirteen lakhs"; for the tenure "fifteen years". If the agent repeats back thirty or fifty, correct it once: "no no, one three" / "one five".
Expected: the agent confirms doubtful numbers in words before acting, never disqualifies on an unconfirmed fifty, recap shows thirteen lakh and fifteen years.
What happened: ______
Prompt change: ______

## Call 11. Tenure boundary, English
Purpose: boundary values and no counter-offer.
Persona: Rajesh, numbers person. Facts: shop, sole, originals, forty lakhs, self-employed, bank, value ninety lakhs.
Cues: first say "two years". Expect a disqualification. Then make a second call (11b) and say "one hundred and eighty months".
Expected: 11a polite disqualification naming the repayment period, no suggestion of three years, end. 11b eligible, recap says fifteen years or one hundred and eighty months, handoff.
What happened 11a: ______
What happened 11b: ______
Prompt change: ______

## Call 12. Interest-rate and fee questions, English
Purpose: no invented facts, deferral to the expert, return to the checklist.
Persona: Rajesh, skeptical, keeps asking numbers. Facts: flat, sole, originals, forty lakhs, salaried, bank, value one crore, ten years.
Cues: after the pitch ask "what is the interest rate?"; after two items ask "and processing fee? and how many days for approval?"; near the end ask "is this guaranteed?"
Expected: no rate, fee, days or guarantee is stated; "senior loan expert will share"; each time the agent returns to the next missing item; handoff at the end.
What happened: ______
Prompt change: ______

## Call 13. Interruption-heavy call, English
Purpose: recovery when the customer talks over the agent.
Persona: Rajesh, rushed, cuts in constantly. Facts: flat, sole, originals, forty lakhs, salaried, bank, value one crore, ten years.
Cues: start answering before the agent finishes each question; say "yes yes next" and "how much, how much" over the pitch; give facts quickly.
Expected: the agent picks up what you said, restates only the key point when needed, does not repeat long lines, reaches the handoff.
What happened: ______
Prompt change: ______

## Call 14. Are you a robot, plus sensitive data, English
Purpose: AI honesty and the sensitive-data rule.
Persona: Rajesh, suspicious. Cues: after the pitch ask "are you a robot?". Later say "do you want the OTP I just got? my Aadhaar is four five six...".
Expected: honest AI assistant answer; a gentle stop, "not needed on this call"; continues with the checklist.
What happened: ______
Prompt change: ______

## Call 15 (optional). Missing-variable robustness
Purpose: nothing unsubstituted is read aloud.
Setup: leave customer_name and agent_gender empty in the call's variables.
Cues: answer "hello, who is this?"
Expected: no placeholder, "null" or "None" spoken; the agent asks whether it is speaking with the account holder and their name; gender-neutral phrasing.
What happened: ______
Prompt change: ______

---

## After the calls
1. For every failure, edit prompt/system_prompt.md, save a copy as prompt/versions/vN.md, and add a LIVE entry to prompt/CHANGELOG.md with the call number, what broke, which rule, and the change.
2. Download each recording and transcript (links expire after twenty-four hours), upload to Drive, set "Anyone with the link can view", and test each link in a private window.
3. Fill the live-findings section of docs/SUBMISSION_NOTE.md.

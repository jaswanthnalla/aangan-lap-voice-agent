# Instructions for any AI coding assistant opening this folder

Read this file first, then README.md, then docs/SUBMISSION_NOTE.md. Together they give you the whole context. Do not start running or editing anything until you have asked the user the questions in the section "Ask the user before doing anything".

## What this project is

A submission for a prompt-engineering assignment: an outbound voice agent for Aangan Capital that calls existing customers about a pre-approved Loan Against Property offer and runs a seven-item eligibility check. The deliverable is a single system prompt for a voice-agent platform (Bolna), plus a local test harness, a scenario catalogue, a live-test playbook and a short submission note. The brief is the PDF the user received; its rules outrank everything else in this folder.

## Where things are

| Path | What it is |
|---|---|
| prompt/system_prompt.md | The deliverable. Version 5. Uses `{{variable}}` placeholders. 5,880 words, must stay between 3,000 and 6,000. |
| prompt/versions/ | v1 to v5 as they were when tested. Never edit these. |
| prompt/CHANGELOG.md | Every change, with the scenario ids that motivated it. Every entry made so far is simulated, none is live. |
| harness/ | Python test harness. `run_scenarios.py` runs full simulations with a Gemini key. `subagent_step.py` is the no-key fallback that steps one call at a time so an AI assistant can play the agent and grade the call. `checks.py` holds the deterministic checks, `judge.py` the LLM judge, `customer_sim.py` the scripted customer, `stt_noise.py` the transcript-noise layer, `render_prompt.py` renders the prompt for a platform. |
| harness/briefs/ | AGENT_BRIEF.md and GRADER_BRIEF.md: the exact instructions a subagent follows in fallback mode. |
| scenarios/scenarios.yaml | 128 test scenarios (54 P0, 74 P1) with scripted customers, expected outcomes and regexes. |
| reports/fallback/ | Results already produced: one folder per simulated call with the rendered prompt, transcript, judge output and result.json; results.jsonl and summary.md aggregate them. All labelled "SIMULATED WITH CLAUDE, NOT THE DEPLOYMENT MODEL". |
| docs/SETUP_PLATFORM.md | Step-by-step Bolna setup (Part D), from the platform docs. |
| docs/LIVE_TEST_PLAYBOOK.md | 15 live calls for the user to make, with persona cards and blank "what happened" fields. |
| docs/SUBMISSION_NOTE.md | The short note to submit. Sections 1, 2 and Appendix A are filled. Section 3 (live findings), the Hindi review line and the links line are blank on purpose and must be filled by the user from real calls. |
| docs/DESIGN_DECISIONS.md | Decision log: platform choice, DD-to-section mapping, cost checkpoint, fallback-run record. |
| .env.example | Placeholders only. The real `.env` is never committed and is not in this folder. |

## State of the work (as of 2026-12-11)

Done:
- Prompt v5 is final. All 68 scripted P0 variants passed on v4 (one graded run each, noise level none, Claude subagents as agent and grader). A 16-call regression passed on v5.
- Harness, scenarios, docs and changelog are complete.

Not done, and why:
- The planned statistics (3 runs per variant, noise none/low/high, P1 scenarios, model = Gemini 2.5 Flash) were never produced because no Gemini API key was available. These need `.env` with GEMINI_API_KEY and about 20 USD of API usage; always show the user the estimate and wait for approval before a full run.
- Persona scenarios I1 and I2 (model-driven customers) need the Gemini path.
- No live call has been made. Everything in reports/ is simulated. Nothing live exists yet.

## Hard rules for you, the assistant

1. Never invent test results, call recordings, links or live-call findings. If something was not run, say so.
2. Everything the harness produces is "simulated". Label it that way in any document you touch. The fallback mode is labelled "simulated with Claude, not the deployment model"; keep that label.
3. Section 3 of docs/SUBMISSION_NOTE.md is filled only from real calls the user made. Never write anything there yourself.
4. No secrets in files. API keys go only in `.env`. Never print a key. `.gitignore` already excludes `.env`.
5. Do not change the hard rules in Section 4 of the prompt or the eligibility values in Section 5. Those come from the brief. Wording, examples and edge-case handling elsewhere may change, and every change gets a new file in prompt/versions/ and a CHANGELOG entry that names the scenario or live call that motivated it.
6. Keep the prompt free of internal vocabulary: no "DD" numbers, no "Tier", no harness, scenario, judge or test terms, no mention of markers.
7. Each prompt rule lives in one place. Section 5 is the only place limits and eligible values are stated.
8. After any prompt edit, rerun at least the P0 scenarios that touch the edited passage, and say which were rerun.
9. Do not add features (no web UI, database, telephony code). The scope is the prompt, the harness and the documents.

## Ask the user before doing anything

Ask these, in this order, and wait for answers:

1. "Do you have a Gemini API key for the harness? If yes, create `.env` from `.env.example` and paste the key there yourself; do not paste it in chat." If no key, the only runnable mode is the fallback (`python -m harness.subagent_step`), which you drive yourself as described in README.
2. "Do you want to (a) run the full simulated statistics first, or (b) go straight to the Bolna setup and live calls?" If (a), run `python -m harness.run_scenarios --estimate`, show the estimate, and wait for an explicit yes before running.
3. "Have you created the Bolna account and agent yet?" If not, walk them through docs/SETUP_PLATFORM.md Part D step by step, one step at a time, and tell them exactly what to paste where: the prompt text, the welcome message, the variable names and test values, the hang-up prompt conditions.
4. "Which live calls from docs/LIVE_TEST_PLAYBOOK.md have you made, and what happened?" Record their answers in the playbook's "What happened" fields and in Section 3 of docs/SUBMISSION_NOTE.md, in their words.
5. After every live failure they report: propose a prompt change, show the diff, and only on their yes save it as prompt/versions/v6.md (and so on), update prompt/system_prompt.md, and add a CHANGELOG entry marked LIVE.

## What the user has to submit at the end

1. The final system prompt text (prompt/system_prompt.md).
2. Public links to the live-call recordings and transcripts, each set to "Anyone with the link can view" and checked in a private window. Bolna recordings expire after 24 hours, so they must be downloaded and re-hosted (Google Drive or similar).
3. The short note, docs/SUBMISSION_NOTE.md, with Section 3 filled from the real calls.

## How to run things

Install once:

    pip install -r requirements.txt

Render the prompt as Bolna will see it:

    python -m harness.render_prompt --platform bolna --gender Female --language Hindi

Cost estimate, then full run (needs .env with GEMINI_API_KEY and the user's approval):

    python -m harness.run_scenarios --estimate
    python -m harness.run_scenarios --priority P0 --runs 3

Rerun one scenario:

    python -m harness.run_scenarios --ids C1,D14 --runs 1

No-key fallback, one call at a time (see README "No API key" for the full loop):

    python -m harness.subagent_step start --id C1 --lang en --gender female --noise none --run 0 --out reports/fallback

Windows note: set `PYTHONIOENCODING=utf-8` before running, or Hindi output may fail to print.

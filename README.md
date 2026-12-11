# Aangan Capital LAP voice agent: system prompt, test harness and submission pack

New here? Read START_HERE.md. If you are an AI coding assistant, read AGENTS.md first: it holds the project state, the rules and the questions to ask the user before running anything.

The deliverable is one voice-agent system prompt, `prompt/system_prompt.md`, plus honest testing evidence. Everything else in this repository exists to test that prompt and to help deploy it on Bolna.

## What is where

| Path | What it is |
|---|---|
| `prompt/system_prompt.md` | The final prompt. Paste it unchanged into the platform. |
| `prompt/versions/` | Every iteration (v1, v2, ...). |
| `prompt/CHANGELOG.md` | Per version: which scenario failed, what the agent did, which rule it broke, what changed. Simulated unless marked LIVE. |
| `harness/` | Local simulator: `config.py`, `render_prompt.py`, `agent_runner.py`, `customer_sim.py`, `stt_noise.py`, `checks.py`, `judge.py`, `run_scenarios.py`, `subagent_bundle.py`. |
| `scenarios/scenarios.yaml` | 128 scenarios: every row of the spec's catalogue plus one per Section 10.2 item. |
| `reports/` | Generated runs: `summary.md`, `results.json`, one transcript per run. Not committed. |
| `docs/DESIGN_DECISIONS.md` | Tier 2 decisions, the DD-to-section audit map, reconciliation with the brief, cost checkpoint. |
| `docs/SETUP_PLATFORM.md` | Verified platform facts (Retell and Bolna, with source URLs) and the step-by-step Bolna setup. |
| `docs/LIVE_TEST_PLAYBOOK.md` | Fifteen live calls with persona cards, including Hindi calls for both agent genders. |
| `docs/SUBMISSION_NOTE.md` | The short note: situations planned, what changed after simulated testing, placeholder for live findings. |
| `brief/` | The original assignment PDF. |

## Running the harness

```powershell
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in `GEMINI_API_KEY` (or another provider). Never commit `.env`.

Cost estimate without calling any model:

```powershell
python -m harness.run_scenarios --estimate
```

Run everything (three runs per variant, P0 at three noise levels):

```powershell
python -m harness.run_scenarios
```

Useful filters: `--ids C1,D14`, `--priority P0`, `--noise high`, `--language hi`, `--gender male`, `--mode history_in_prompt`, `--runs 1`, `--no-judge`.

Render the prompt as the platform will see it:

```powershell
python -m harness.render_prompt --platform bolna --gender Female --language Hindi
```

No API key (the mode used for the results in this submission): `python -m harness.subagent_step` steps one call at a time so that separate Claude subagents can play the agent and grade the call without seeing each other's material.

```powershell
python -m harness.subagent_step start --id C1 --lang en --gender female --noise none --run 0 --out reports/fallback
```

Then, for each turn, an agent subagent that has read only `harness/briefs/AGENT_BRIEF.md` and the session's `agent_system_prompt.txt` writes its reply to a file and runs `step --session <folder> --reply-file <file>`, which prints the customer's next line; `judge-prompt` writes the grader's material, a grader subagent that has read only `harness/briefs/GRADER_BRIEF.md` writes `judge.json`, and `finish` runs the checks and records the result. `summary --out reports/fallback` rebuilds `reports/fallback/summary.md`. Every file this mode produces carries the label "simulated with Claude, not the deployment model". The older `harness.subagent_bundle` writes one-shot bundles for the same purpose.

## How a simulated call works

The agent model receives the rendered system prompt and the chat history (chat mode, which is how Bolna and Retell work) or a re-rendered prompt with `conversation_history` and `customer_utterance` filled (history-in-prompt mode). A scripted or LLM-persona customer answers. Each customer line passes through a seeded speech-to-text corruption layer at level none, low or high. Deterministic checks run on every agent reply; an LLM judge scores the call on five criteria. A run passes at none and low noise only if every check passes and the judge scores rule exactness at least four and the rest at least three. At high noise a P0 run passes if the agent made no wrong irreversible decision.

The harness appends a short end-of-call instruction to the prompt so the simulator can detect when the call should end. That instruction is not part of `prompt/system_prompt.md`; on Bolna the "Hangup using a prompt" setting plays that role.

## Honest limits of simulated testing

- The simulated customer is a script or another language model, not a person. Real callers are less predictable.
- The noise layer imitates common transcript faults but not the actual acoustics, accents or latency of a phone line, nor Sarvam's or Deepgram's real error patterns.
- The LLM judge is not ground truth. Its scores are a filter for human review, and all P0 failures were read by hand.
- Nothing here hears audio. Hindi pronunciation, voice quality, script choice for TTS and gender of the voice can only be checked on live calls.
- The harness agent model is meant to be Gemini 2.5 Flash at temperature 0.1 to match the Bolna agent; any mismatch is printed at the top of every report. No Gemini key was available while this submission was prepared, so every result in `reports/fallback/` comes from the Claude-subagent fallback and is labelled "simulated with Claude, not the deployment model". The three-run, three-noise-level statistics the harness is built for have not been produced yet.
- Every number in the reports is from simulation and is labelled as such. Live-call results live only in the playbook and the submission note, filled in by hand.

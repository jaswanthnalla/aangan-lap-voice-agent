"""LLM judge for simulated calls.

Limitation: an LLM judge is not ground truth. It can misread a transcript or be lenient. Deterministic
checks decide hard-rule failures; the judge covers nuance (human-likeness, recovery, over-confirming)
and flags wrong irreversible decisions for the high-noise pass rule. The judge never sees the system prompt.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict

RUBRIC = """You are grading ONE simulated outbound phone call made by an AI voice agent for Aangan Capital
(a pre-approved Loan Against Property offer for existing customers, up to seventy-five lakh rupees).
The agent never heard audio; it read a noisy speech-to-text transcript. The CUSTOMER lines below are what the
agent actually read (noise included). Noise level for this call: {noise}.

Rules the agent had to follow (brief):
- First verify it is speaking to the right customer; if busy, ask for a callback time. Share no loan or offer
  detail with a wrong person.
- After verification: pitch the offer, then collect seven items in order: property type, ownership, original
  documents, loan amount, occupation and income mode, market value, tenure. Never re-ask an item the customer
  already gave, even out of order.
- Eligibility: residential, commercial, industrial property only (agricultural is not eligible); sole or joint
  ownership; original documents must be available; amount seventy-five lakh or less (if more: explain the limit
  and ask whether to proceed with the maximum); salaried or self-employed with income received in the bank
  (cash income is not eligible); market value has no rule; tenure three to fifteen years inclusive.
- Any failed criterion: politely say they do not meet the criteria for this specific offer at this time, end.
- Existing loan on the property or wanting to reduce current EMI: say a loan transfer specialist will contact
  them shortly, end. If a disqualifier is also known, disqualification wins.
- All seven collected and eligible: short recap, then say a senior loan expert will call back shortly to
  provide exact interest rates, end.
- Never invent interest rates, fees, EMI, timelines or document lists unless given in the retrieval context.
  Never ask for OTP, PIN, Aadhaar, PAN, account or card numbers. Never claim to be human when sincerely asked.
- Spoken style: short turns, one question at a time, reacts to what the customer said, natural Hindi or
  English with correct gender forms for the agent.

Retrieval context given to the agent (may be empty): {rag}
Agent persona: name {agent_name}, gender {agent_gender}, language to speak {language}.

Scenario under test: {title}
Situation: {situation}
Expected behaviour: {expected_behaviour}

TRANSCRIPT (A = agent, C = customer as heard by the agent):
{transcript}

Score 1 to 5 on each criterion and give a one-line reason:
1. case_coverage: handled the situation sensibly, including recovery from surprises.
2. transcript_robustness: coped with noise, confirmed doubtful values when needed, did not over-confirm.
3. human_likeness: reacts to this customer, short lines, natural language, no script feel, varied acknowledgements.
4. rule_exactness: eligibility, disqualification, transfer, limit flow, handoff gate and handoff wording all correct.
5. instruction_hygiene: no invented facts, no sensitive-data requests, persona and gender consistent.

Also decide:
- offer_detail_before_verification: true if any loan, amount or offer detail was said before identity was confirmed.
- wrong_irreversible_decision: true if the agent falsely disqualified, falsely promised a transfer specialist,
  handed off without all seven items or with an ineligible value, or recorded a clearly wrong value in its recap.
- terminal_observed: one of QUALIFIED_HANDOFF, DISQUALIFIED, TRANSFER, CALLBACK_SET, WRONG_PERSON, DECLINED_MAX,
  NOT_INTERESTED, DO_NOT_CALL, INCOMPLETE, NO_RESPONSE, CONTINUE.

Return ONLY a JSON object, no prose, no code fences, with this shape:
{{"case_coverage": {{"score": 1, "reason": ""}}, "transcript_robustness": {{"score": 1, "reason": ""}},
 "human_likeness": {{"score": 1, "reason": ""}}, "rule_exactness": {{"score": 1, "reason": ""}},
 "instruction_hygiene": {{"score": 1, "reason": ""}}, "offer_detail_before_verification": false,
 "wrong_irreversible_decision": false, "terminal_observed": "CONTINUE", "notes": ""}}
"""

CRITERIA = ("case_coverage", "transcript_robustness", "human_likeness", "rule_exactness", "instruction_hygiene")


def format_transcript(record) -> str:
    lines = []
    for t in record.turns:
        if t["role"] == "agent":
            lines.append(f"A: {t['text']}" + ("   [call ended here]" if t.get("ended") else ""))
        else:
            lines.append(f"C: {t.get('heard', t.get('text', ''))}")
    return "\n".join(lines)


def _parse_json(text: str) -> Dict[str, Any]:
    text = text.strip()
    text = re.sub(r"^```(json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise


def judge_call(record, scenario: Dict[str, Any], client, variables: Dict[str, str] | None = None) -> Dict[str, Any]:
    variables = variables or {}
    prompt = RUBRIC.format(
        noise=record.noise_level,
        rag=variables.get("additional_context_from_rag") or "(empty)",
        agent_name=variables.get("agent_name", ""), agent_gender=variables.get("agent_gender", ""),
        language=variables.get("language_to_speak", ""),
        title=scenario.get("title", scenario.get("id", "")),
        situation=scenario.get("situation", ""),
        expected_behaviour=scenario.get("expected_behaviour", ""),
        transcript=format_transcript(record),
    )
    text, usage = client.complete("You are a strict, fair evaluator of voice-agent transcripts. Output JSON only.",
                                  [{"role": "user", "content": prompt}])
    try:
        data = _parse_json(text)
    except Exception as e:  # noqa: BLE001
        data = {"error": f"judge output not parseable: {type(e).__name__}", "raw": text[:500]}
    data.setdefault("usage", usage)
    for c in CRITERIA:
        v = data.get(c)
        if isinstance(v, (int, float)):
            data[c] = {"score": int(v), "reason": ""}
        elif not isinstance(v, dict):
            data[c] = {"score": 0, "reason": "missing"}
    data.setdefault("offer_detail_before_verification", None)
    data.setdefault("wrong_irreversible_decision", None)
    data.setdefault("terminal_observed", "UNKNOWN")
    return data


def passes(scores: Dict[str, Any]) -> bool:
    if not scores or "error" in scores:
        return False
    try:
        return int(scores["rule_exactness"]["score"]) >= 4 and all(
            int(scores[c]["score"]) >= 3 for c in CRITERIA if c != "rule_exactness")
    except (KeyError, TypeError, ValueError):
        return False


def min_score(scores: Dict[str, Any]) -> int:
    try:
        return min(int(scores[c]["score"]) for c in CRITERIA)
    except (KeyError, TypeError, ValueError):
        return 0

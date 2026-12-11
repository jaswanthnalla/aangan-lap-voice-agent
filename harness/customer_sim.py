"""Simulated customers: a scripted one for reproducible hard-rule tests and an LLM persona.

Neither customer ever sees the agent's system prompt, the specification or the expected outcome.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

# A reply is a confirmation question only if a confirmation tag sits immediately before the final question mark.
CONFIRM_TAG = re.compile(r"(right|correct|is that right|sahi|sahi hai|sahi na|theek hai na|theek|na|सही|सही है|सही ना|"
                         r"ठीक है ना|ठीक|ना)\s*\?\s*$", re.I)

HANGUP = "HANGUP"

CLOSINGS = {"en": "okay thank you", "hi": "theek hai, dhanyavaad"}
FILLER = {"en": "okay", "hi": "haan ji"}
DEFAULT_CONFIRM = {"en": "yes", "hi": "haan ji, sahi hai"}


class ScriptedCustomer:
    """Fixed utterance list. Each step is a string or {say, when?, confirm?, slots?}.

    `slots` names the checklist items that line supplies. `identity_confirmed_step` is the step index whose
    line confirms identity (default 0; None for wrong-person scripts). The customer records the 0-based
    customer turn index at which each step was actually spoken, so slot timing is derived, not hard-coded.
    """

    def __init__(self, steps: List[Any], language: str = "en", identity_confirmed_step: Optional[int] = 0):
        self.steps = [s if isinstance(s, dict) else {"say": s} for s in steps]
        self.language = "hi" if str(language).lower().startswith("hi") else "en"
        self.identity_confirmed_step = identity_confirmed_step
        self.pos = 0
        self.retries = 0
        self.closings = 0
        self.turn_idx = -1                      # 0-based index of the customer turn being produced
        self.step_turns: Dict[int, int] = {}    # step index -> customer turn index when spoken
        self.slots_given: Dict[str, int] = {}
        self.identity_confirmed_turn: Optional[int] = None
        self.last_step: Optional[int] = None
        self.confirm_done: set = set()   # steps whose own `confirm` line has been spoken once

    @staticmethod
    def _is_confirmation(agent_reply: str) -> bool:
        return bool(CONFIRM_TAG.search((agent_reply or "").strip()))

    def _emit(self, line: Optional[str]) -> Optional[str]:
        if line is not None:
            self.turn_idx += 1
        return line

    def next_line(self, history: List[Tuple[str, str]]) -> Optional[str]:
        agent_reply = history[-1][1] if history and history[-1][0] == "agent" else ""
        # A confirmation question about the last spoken step is answered without advancing the script.
        if self.last_step is not None and self._is_confirmation(agent_reply):
            prev = self.steps[self.last_step]
            own = prev.get("confirm")
            if own and self.last_step not in self.confirm_done:
                self.confirm_done.add(self.last_step)   # a correction during the recap is said once
                return self._emit(own)
            return self._emit(DEFAULT_CONFIRM[self.language])

        if self.pos >= len(self.steps):
            # Script exhausted. If the agent is still asking something, the script author meant the call to stop
            # here (expected terminal CONTINUE): hang up rather than feed a filler goodbye the agent could misread
            # as an answer. If the agent is wrapping up without having ended the call, answer with a closing.
            if "?" in (agent_reply or ""):
                return None
            if self.closings < 2:
                self.closings += 1
                return self._emit(CLOSINGS[self.language])
            return None

        step = self.steps[self.pos]
        when = step.get("when")
        if when and not re.search(when, agent_reply or "", re.I | re.S):
            if self.retries < 2:
                self.retries += 1
                return self._emit(FILLER[self.language])
        self.retries = 0
        idx = self.pos
        self.pos += 1
        self.last_step = idx
        line = self._emit(step["say"])
        self.step_turns[idx] = self.turn_idx
        for slot in step.get("slots", []) or []:
            self.slots_given.setdefault(slot, self.turn_idx)
        if self.identity_confirmed_step is not None and idx == self.identity_confirmed_step:
            self.identity_confirmed_turn = self.turn_idx
        return line


PERSONA_SYSTEM = """You are role-playing a real Indian customer who has just answered a phone call from a bank telecaller.
Your details are below. Speak ONLY your own next line, nothing else: no narration, no quotes, no labels.
Keep it to one to three short sentences, the way people actually talk on the phone.
Answer like a real person, not with bare yes or no. Add small natural detail or hesitation.
Reveal your facts only when the conversation naturally reaches them, unless your traits say you volunteer or ramble.
Stay consistent with your facts. Do not invent new big facts that contradict them.
Follow your traits strictly.
Language: {language_line}
Never say or hint that you are an AI or a simulation. You are the customer.
If the agent has clearly ended the call, said goodbye, or said someone will call you back and wrapped up, reply with exactly: HANGUP

Name: {name}
Traits: {traits}
Goal: {goal}
Facts (use only when relevant):
{facts}
"""

TRAIT_HINTS = {
    "talkative": "You add extra context and small stories to answers.",
    "terse": "You answer in very few words, sometimes just a phrase.",
    "confused": "You misunderstand questions sometimes and need them repeated or simplified.",
    "skeptical": "You doubt the caller, ask who they are and why they need details, before cooperating.",
    "rushed": "You are in a hurry, say so, and want things quick.",
    "hinglish": "You mix Hindi and English freely in one sentence.",
    "rambler": "You give long answers that contain several facts at once, including ones not asked yet.",
    "evasive": "You avoid giving exact numbers at first; you say 'around', 'depends', 'I think'.",
    "volunteer": "You volunteer facts before being asked.",
}


class PersonaCustomer:
    """LLM-driven customer. `client` must expose complete(system, messages) -> (text, usage)."""

    def __init__(self, persona: Dict[str, Any], client, language: str = "en"):
        self.persona = persona
        self.client = client
        self.language = "hi" if str(language).lower().startswith("hi") else "en"
        self.usage = {"input": 0, "output": 0}
        self.system = self._build_system()

    def _build_system(self) -> str:
        p = self.persona
        traits = p.get("traits", []) or []
        trait_text = "; ".join(f"{t}: {TRAIT_HINTS.get(t, t)}" for t in traits) or "ordinary polite customer"
        facts = p.get("facts", {}) or {}
        lines = []
        for k, v in facts.items():
            if isinstance(v, dict):
                v = v.get(self.language, v.get("en", ""))
            lines.append(f"- {k}: {v}")
        if self.language == "hi":
            lang_line = ("Speak Hindi as an Indian customer does on the phone: mostly Hindi with common English words. "
                         "Write in Devanagari most of the time, occasionally Roman Hinglish, vary it.")
        else:
            lang_line = "Speak Indian English, casual, with an occasional Hindi word like 'haan' or 'ji'."
        return PERSONA_SYSTEM.format(language_line=lang_line, name=p.get("name", "Rajesh Kumar"),
                                     traits=trait_text, goal=p.get("goal", "find out about the offer"),
                                     facts="\n".join(lines) or "- none")

    def next_line(self, history: List[Tuple[str, str]]) -> Optional[str]:
        messages = []
        # From the customer's point of view the agent is the "user" and the customer is the "assistant".
        for role, text in history:
            if role == "agent":
                messages.append({"role": "user", "content": text or "(silence)"})
            else:
                messages.append({"role": "assistant", "content": text})
        if not messages or messages[-1]["role"] != "user":
            messages.append({"role": "user", "content": "(the phone rings and you pick up)"})
        text, usage = self.client.complete(self.system, messages)
        self.usage["input"] += usage.get("input", 0)
        self.usage["output"] += usage.get("output", 0)
        text = (text or "").strip().strip('"')
        if not text or text.upper().startswith(HANGUP):
            return None
        return text

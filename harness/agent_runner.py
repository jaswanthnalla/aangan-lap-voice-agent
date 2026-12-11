"""LLM provider abstraction and the simulated call loop."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from . import config, render_prompt, stt_noise

Message = Dict[str, str]


class LLMClient:
    provider = "base"

    def __init__(self, model: str, temperature: float, max_tokens: int):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def _call(self, system: str, messages: List[Message]) -> Tuple[str, Dict[str, int]]:
        raise NotImplementedError

    def complete(self, system: str, messages: List[Message]) -> Tuple[str, Dict[str, int]]:
        delay = 2.0
        last: Optional[Exception] = None
        for attempt in range(3):
            try:
                return self._call(system, messages)
            except Exception as e:  # noqa: BLE001
                last = e
                if attempt < 2:
                    time.sleep(delay)
                    delay *= 2
        raise RuntimeError(f"{self.provider} call failed after 3 attempts: {type(last).__name__}: {last}")


class GeminiClient(LLMClient):
    provider = "gemini"

    def __init__(self, model, temperature, max_tokens):
        super().__init__(model, temperature, max_tokens)
        from google import genai  # type: ignore
        from google.genai import types  # type: ignore
        self._types = types
        self._client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    def _call(self, system, messages):
        t = self._types
        contents = [t.Content(role="user" if m["role"] == "user" else "model", parts=[t.Part(text=m["content"] or " ")])
                    for m in messages]
        cfg = t.GenerateContentConfig(system_instruction=system, temperature=self.temperature,
                                      max_output_tokens=self.max_tokens)
        resp = self._client.models.generate_content(model=self.model, contents=contents, config=cfg)
        text = resp.text or ""
        um = getattr(resp, "usage_metadata", None)
        usage = {"input": int(getattr(um, "prompt_token_count", 0) or 0),
                 "output": int(getattr(um, "candidates_token_count", 0) or 0)}
        return text, usage


class OpenAIClient(LLMClient):
    provider = "openai"

    def __init__(self, model, temperature, max_tokens):
        super().__init__(model, temperature, max_tokens)
        from openai import OpenAI  # type: ignore
        self._client = OpenAI()

    def _call(self, system, messages):
        kwargs: Dict[str, Any] = dict(model=self.model, messages=[{"role": "system", "content": system}] + messages)
        if self.model.startswith("gpt-5"):
            kwargs["max_completion_tokens"] = self.max_tokens
        else:
            kwargs["max_tokens"] = self.max_tokens
            kwargs["temperature"] = self.temperature
        resp = self._client.chat.completions.create(**kwargs)
        text = resp.choices[0].message.content or ""
        u = resp.usage
        return text, {"input": int(u.prompt_tokens or 0), "output": int(u.completion_tokens or 0)}


class AnthropicClient(LLMClient):
    provider = "anthropic"

    def __init__(self, model, temperature, max_tokens):
        super().__init__(model, temperature, max_tokens)
        import anthropic  # type: ignore
        self._client = anthropic.Anthropic()

    def _call(self, system, messages):
        resp = self._client.messages.create(model=self.model, system=system, messages=messages,
                                            temperature=self.temperature, max_tokens=self.max_tokens)
        text = "".join(getattr(b, "text", "") for b in resp.content)
        return text, {"input": int(resp.usage.input_tokens), "output": int(resp.usage.output_tokens)}


def make_client(provider: str, model: str, temperature: float, max_tokens: int) -> LLMClient:
    if provider == "gemini":
        return GeminiClient(model, temperature, max_tokens)
    if provider == "openai":
        return OpenAIClient(model, temperature, max_tokens)
    if provider == "anthropic":
        return AnthropicClient(model, temperature, max_tokens)
    if provider == "subagent":
        raise RuntimeError("provider 'subagent' is driven from Claude Code; use harness.subagent_bundle")
    raise ValueError(f"unknown provider {provider}")


@dataclass
class CallRecord:
    scenario_id: str
    variant: str
    mode: str
    noise_level: str
    turns: List[Dict[str, Any]] = field(default_factory=list)
    ended_by: str = "max_turns"
    usage: Dict[str, int] = field(default_factory=lambda: {"input": 0, "output": 0, "calls": 0})
    rendered_prompt: str = ""
    error: Optional[str] = None
    slots_given: Optional[Dict[str, int]] = None          # derived from a scripted customer's step annotations
    identity_confirmed_turn: Optional[int] = None         # derived likewise; None when unknown or wrong person
    has_script_ledger: bool = False

    def agent_turns(self) -> List[Dict[str, Any]]:
        return [t for t in self.turns if t["role"] == "agent"]

    def customer_turns(self) -> List[Dict[str, Any]]:
        return [t for t in self.turns if t["role"] == "customer"]

    def history_pairs(self) -> List[Tuple[str, str]]:
        return [(t["role"], t.get("heard", t.get("text", ""))) if t["role"] == "customer" else (t["role"], t["text"])
                for t in self.turns]

    def to_dict(self) -> Dict[str, Any]:
        return {"scenario_id": self.scenario_id, "variant": self.variant, "mode": self.mode,
                "noise_level": self.noise_level, "turns": self.turns, "ended_by": self.ended_by,
                "usage": self.usage, "error": self.error, "slots_given": self.slots_given,
                "identity_confirmed_turn": self.identity_confirmed_turn, "has_script_ledger": self.has_script_ledger}


def _strip_marker(text: str) -> Tuple[str, bool]:
    marker = config.END_CALL_MARKER
    if marker in text:
        return text.replace(marker, "").strip(), True
    return text.strip(), False


def run_call(variant: Dict[str, Any], customer, agent_client: LLMClient, noise_level: str,
             rng, mode: str = "chat") -> CallRecord:
    """Simulate one call. `variant` has keys: id, variant_name, variables, first_message (optional)."""
    variables: Dict[str, str] = dict(variant["variables"])
    rec = CallRecord(scenario_id=variant["id"], variant=variant.get("variant_name", ""), mode=mode,
                     noise_level=noise_level)
    history: List[Tuple[str, str]] = []  # (role, text) as the agent would see it
    messages: List[Message] = []

    def agent_reply(utterance: str) -> str:
        if mode == "chat":
            system = rec.rendered_prompt or render_prompt.render(variables, mode="chat", platform="harness")
            rec.rendered_prompt = rec.rendered_prompt or system
            messages.append({"role": "user", "content": utterance})
            text, usage = agent_client.complete(system, messages)
            messages.append({"role": "assistant", "content": text})
        else:
            system = render_prompt.render(variables, mode="history_in_prompt", platform="harness",
                                          history=history, utterance=utterance)
            if not rec.rendered_prompt:
                rec.rendered_prompt = system
            text, usage = agent_client.complete(system, [{"role": "user", "content": utterance}])
        rec.usage["input"] += usage.get("input", 0)
        rec.usage["output"] += usage.get("output", 0)
        rec.usage["calls"] += 1
        return text

    try:
        first = variant.get("first_message")
        if first:
            text, ended = _strip_marker(first)
            rec.turns.append({"role": "agent", "raw": first, "text": text, "ended": ended})
            history.append(("agent", text))
            if mode == "chat":
                messages.append({"role": "assistant", "content": text})
        else:
            raw = agent_reply("[call connected]")
            text, ended = _strip_marker(raw)
            rec.turns.append({"role": "agent", "raw": raw, "text": text, "ended": ended})
            history.append(("agent", text))
            if ended:
                rec.ended_by = "agent"
                return rec

        for _ in range(config.MAX_TURNS):
            line = customer.next_line(history)
            if line is None:
                rec.ended_by = "customer"
                return rec
            heard = stt_noise.corrupt(line, noise_level, rng, agent_last=history[-1][1] if history else None)
            rec.turns.append({"role": "customer", "raw": line, "heard": heard, "text": heard, "ended": False})
            history.append(("customer", heard))
            raw = agent_reply(heard if heard else "[silence]")
            text, ended = _strip_marker(raw)
            rec.turns.append({"role": "agent", "raw": raw, "text": text, "ended": ended})
            history.append(("agent", text))
            if ended:
                rec.ended_by = "agent"
                return rec
        rec.ended_by = "max_turns"
    except Exception as e:  # noqa: BLE001
        rec.error = f"{type(e).__name__}: {e}"
    finally:
        _attach_ledger(rec, customer)
    return rec


def _attach_ledger(rec: CallRecord, customer) -> None:
    """Copy the scripted customer's derived slot timing onto the record."""
    if hasattr(customer, "slots_given") and hasattr(customer, "step_turns"):
        rec.slots_given = dict(customer.slots_given)
        rec.identity_confirmed_turn = customer.identity_confirmed_turn
        rec.has_script_ledger = True

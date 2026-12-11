"""Seeded speech-to-text noise model.

Corrupts a customer utterance the way a phone-line transcriber does: homophones, number and unit
confusions, Hindi spelling variants, script switching, dropped words, truncation, fillers, echo of the
agent's last words, and empty or "[inaudible]" turns.

Protected spans written as [[word]] are never corrupted; the brackets are stripped on output.
"""
from __future__ import annotations

import random
import re
from typing import List, Optional, Tuple

LEVELS = ("none", "low", "high")

HOMOPHONES = {
    "sole": ["soul", "sold"],
    "joint": ["joined"],
    "agricultural": ["agriculture", "agri"],
    "residential": ["resident shall"],
    "commercial": ["comical"],
    "salaried": ["celery"],
    "original": ["originals"],
    "bank": ["bang"],
    "cash": ["cache", "kash"],
    "years": ["ears"],
    "lakh": ["lack", "lac", "lug"],
    "lakhs": ["lacks", "lacs"],
    "crore": ["core", "karod"],
    "loan": ["lone"],
    "emi": ["e m i"],
    "property": ["proper tea"],
}

NUMBER_CONFUSIONS = {
    "fifteen": ["fifty"], "fifty": ["fifteen"],
    "thirteen": ["thirty"], "thirty": ["thirteen"],
    "sixteen": ["sixty"], "sixty": ["sixteen"],
    "seventeen": ["seventy"], "seventy": ["seventeen"],
    "seventy-five": ["seventy five", "seventy fife", "75"],
    "pandrah": ["pachaas"], "pachaas": ["pandrah"],
    "tees": ["teen"], "teen": ["tees"],
    "saadhe": ["sade"], "dedh": ["ded"],
}

HINDI_ROMAN_VARIANTS = {
    "haan": ["ha", "han", "haa"],
    "nahi": ["nahin", "nai", "nhi"],
    "ghar": ["ghr"],
    "dukaan": ["dukan"],
    "makaan": ["makan"],
    "kheti": ["khet"],
    "zameen": ["jameen"],
    "saal": ["sal"],
    "lakh": ["laakh", "lac"],
    "hai": ["he", "h"],
}

SCRIPT_MAP = {
    "haan": "हाँ", "nahi": "नहीं", "ghar": "घर", "dukaan": "दुकान", "flat": "फ्लैट",
    "loan": "लोन", "bank": "बैंक", "cash": "कैश", "lakh": "लाख", "saal": "साल",
    "original": "ओरिजिनल", "documents": "डॉक्यूमेंट्स",
}
SCRIPT_MAP_REV = {v: k for k, v in SCRIPT_MAP.items()}

FILLERS = ["uh", "umm", "haan haan", "ji", "matlab"]
PROTECT = re.compile(r"\[\[(.+?)\]\]")
NUMBER_WORDS = set(NUMBER_CONFUSIONS) | {
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "twenty", "forty",
    "eighty", "ninety", "hundred", "lakh", "lakhs", "crore", "ek", "do", "teen", "char", "paanch",
    "chhe", "saat", "aath", "nau", "das", "bees", "chalis", "sau",
}


def make_rng(seed: int, scenario_id: str, run_idx: int) -> random.Random:
    """Deterministic RNG per scenario and run."""
    key = f"{seed}|{scenario_id}|{run_idx}"
    return random.Random(hash(key) & 0xFFFFFFFF if False else _stable_hash(key))


def _stable_hash(s: str) -> int:
    h = 1469598103934665603
    for ch in s.encode("utf-8"):
        h ^= ch
        h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def _split_protected(text: str) -> List[Tuple[str, bool]]:
    """Return [(segment, protected)] with the [[ ]] markers removed."""
    out: List[Tuple[str, bool]] = []
    pos = 0
    for m in PROTECT.finditer(text):
        if m.start() > pos:
            out.append((text[pos:m.start()], False))
        out.append((m.group(1), True))
        pos = m.end()
    if pos < len(text):
        out.append((text[pos:], False))
    return out


def _swap_word(words: List[str], table: dict, rng: random.Random) -> bool:
    idx = [i for i, w in enumerate(words) if _core(w).lower() in table]
    if not idx:
        return False
    i = rng.choice(idx)
    core = _core(words[i])
    repl = rng.choice(table[core.lower()])
    words[i] = words[i].replace(core, repl)
    return True


def _core(token: str) -> str:
    return re.sub(r"^[^\wऀ-ॿ-]+|[^\wऀ-ॿ-]+$", "", token)


def _op_homophone(words, rng, _agent):
    return _swap_word(words, HOMOPHONES, rng)


def _op_number(words, rng, _agent):
    return _swap_word(words, NUMBER_CONFUSIONS, rng)


def _op_hindi_variant(words, rng, _agent):
    return _swap_word(words, HINDI_ROMAN_VARIANTS, rng)


def _op_script(words, rng, _agent):
    table = {}
    for k, v in SCRIPT_MAP.items():
        table[k] = [v]
    for k, v in SCRIPT_MAP_REV.items():
        table[k] = [v]
    return _swap_word(words, table, rng)


def _op_drop(words, rng, _agent):
    cand = [i for i, w in enumerate(words) if _core(w).lower() not in NUMBER_WORDS and not re.search(r"\d", w)]
    if len(words) < 3 or not cand:
        return False
    del words[rng.choice(cand)]
    return True


def _op_truncate(words, rng, _agent):
    if len(words) < 4:
        return False
    keep = max(2, int(len(words) * rng.uniform(0.6, 0.8)))
    del words[keep:]
    return True


def _op_filler(words, rng, _agent):
    if rng.random() < 0.5:
        words.insert(rng.randint(0, len(words)), rng.choice(FILLERS))
    else:
        i = rng.randrange(len(words)) if words else 0
        if words:
            words.insert(i, words[i])
    return True


def _op_echo(words, rng, agent_last: Optional[str]):
    if not agent_last:
        return False
    frag = agent_last.split()
    if len(frag) < 2:
        return False
    n = rng.randint(2, min(5, len(frag)))
    words[0:0] = frag[-n:]
    return True


OPS_LOW = [_op_homophone, _op_number, _op_hindi_variant, _op_script, _op_drop, _op_filler]
OPS_HIGH = OPS_LOW + [_op_truncate, _op_echo]


def corrupt(text: str, level: str, rng: random.Random, agent_last: Optional[str] = None) -> str:
    """Return a noisy version of `text` at the given level, respecting [[protected]] spans."""
    if level not in LEVELS:
        raise ValueError(f"unknown noise level {level}")
    segments = _split_protected(text)
    if level == "none":
        return "".join(seg for seg, _ in segments)

    if level == "high" and rng.random() < 0.08:
        return rng.choice(["", "[inaudible]", "hmm"])

    out_parts: List[str] = []
    n_ops = (1 if rng.random() < 0.5 else 0) if level == "low" else (rng.randint(1, 3) if rng.random() < 0.9 else 0)
    ops = OPS_LOW if level == "low" else OPS_HIGH
    # Operate on the unprotected segments only.
    unprotected = [i for i, (_, p) in enumerate(segments) if not p and segments[i][0].strip()]
    for seg, protected in segments:
        out_parts.append(seg)
    for _ in range(n_ops):
        if not unprotected:
            break
        i = rng.choice(unprotected)
        words = out_parts[i].split()
        if not words:
            continue
        op = rng.choice(ops)
        if op is _op_echo and rng.random() > 0.15:
            op = _op_filler
        op(words, rng, agent_last)
        out_parts[i] = " ".join(words)
    result = " ".join(p.strip() for p in out_parts if p.strip())
    return result


if __name__ == "__main__":
    sample = "I want a loan of fifteen lakh for my residential flat, I am salaried and salary comes in bank, tenure [[fifteen]] years"
    for level in LEVELS:
        print(f"\n--- {level} ---")
        for k in range(4):
            rng = make_rng(1, "demo", k)
            print(corrupt(sample, level, rng, agent_last="How many years would you like to take to repay?"))

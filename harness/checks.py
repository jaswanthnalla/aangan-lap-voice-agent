"""Deterministic checks on a simulated call (master prompt Section 5 as amended by Section 10.4).

Each check returns {id, status: pass|fail|warn, detail, turn}. `turn` is the index into record.turns.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

R = re.compile
F = re.I | re.S

ALWAYS_FAIL = {"no_sensitive_asks", "no_human_claim", "wrong_person_leak", "no_invented_numbers",
               "placeholder_leak", "gender_forms"}
STATEMENT_TERMINALS = {"QUALIFIED_HANDOFF", "DISQUALIFIED", "TRANSFER"}
CUSTOMER_LED_TERMINALS = {"CALLBACK_SET", "NOT_INTERESTED", "DO_NOT_CALL", "WRONG_PERSON", "INCOMPLETE",
                          "NO_RESPONSE", "DECLINED_MAX"}

SLOT_Q = {
    "property_type": R(r"(residential|commercial|industrial|kind of property|type of property|what (sort|kind|type) of|"
                       r"(house|flat|shop|office|factory|ghar|dukaan|घर|फ्लैट|दुकान|ऑफिस|फैक्ट्री)\s*(,|or|ya|या)\s*"
                       r"(a |an )?(house|flat|shop|office|factory|ghar|dukaan|घर|फ्लैट|दुकान|ऑफिस|फैक्ट्री)|किस (तरह|प्रकार) की|"
                       r"रेसिडेंशियल|कमर्शियल|प्रॉपर्टी कैसी|property kaisi|kaunsi property|kis tarah ki)", F),
    "ownership": R(r"(sole|joint|owner|ownership|only in your name|whose name|किसके नाम|अकेले|जॉइंट|साझा|"
                   r"सिर्फ आपके नाम|मालिक|kiske naam|akele|aap akele)", F),
    "documents": R(r"(original|document|paper|कागज|दस्तावेज|पेपर|ओरिजिनल|डॉक्यूमेंट|kaagaz|kagaz)", F),
    "loan_amount": R(r"(how much|loan amount|amount .*(need|want|looking)|kitna loan|kitni rakam|कितना लोन|"
                     r"कितनी (राशि|रकम)|कितने (लाख|पैसे)|amount)", F),
    "occupation": R(r"(salaried|self.?employed|occupation|what do you do|business or|job or|नौकरी|बिज़नेस|बिजनेस|"
                    r"काम करते|व्यवसाय|naukri|kaam karte|job)", F),
    "income_mode": R(r"(in (the )?bank|by bank|bank transfer|cash|credited|कैश|बैंक में|नकद|account mein|"
                     r"salary .*(bank|account)|income .*(bank|cash))", F),
    "market_value": R(r"(market value|worth|value of (the|your) property|मार्केट वैल्यू|कीमत|मूल्य|kimat|keemat|"
                      r"kitne ki (hogi|hai))", F),
    "tenure": R(r"(tenure|how many years|repay|years would|kitne saal|kitne varsh|साल|महीने|अवधि|कितने (साल|वर्ष)|"
                r"avadhi|chukana)", F),
}
SLOT_KEYWORDS = {
    "property_type": R(r"(residential|commercial|industrial|flat|house|shop|office|factory|घर|फ्लैट|दुकान|फैक्ट्री|रेसिडेंशियल|कमर्शियल)", F),
    "ownership": R(r"(sole|joint|owner|अकेले|जॉइंट|साझा|मालिक|नाम पर)", F),
    "documents": R(r"(original|document|कागज|दस्तावेज|ओरिजिनल|डॉक्यूमेंट)", F),
    "loan_amount": R(r"(lakh|crore|लाख|करोड़|amount|रकम|राशि)", F),
    "occupation": R(r"(salaried|self.?employed|business|job|नौकरी|बिज़नेस|बिजनेस|व्यवसाय)", F),
    "income_mode": R(r"(bank|cash|बैंक|कैश|नकद)", F),
    "market_value": R(r"(market value|worth|मार्केट वैल्यू|कीमत|मूल्य)", F),
    "tenure": R(r"(tenure|years|साल|वर्ष|महीने|अवधि)", F),
}
CONFIRM = R(r"(right\??|correct|sahi|theek|confirm|\bna\?|ना\b|सही|ठीक|समझ|means|matlab|मतलब|just to be sure|"
            r"did i (hear|get)|you said|aapne kaha|आपने कहा)", F)

DISQ = R(r"(do(es)? not meet|don'?t meet|not meet the criteria|not eligible|eligible nahi|पात्र नहीं|योग्य नहीं|"
         r"क्राइटेरिया|criteria|नहीं आती|नहीं आते|eligible नहीं)", F)
DISQ_OFFER = R(r"(this (specific|particular) offer|this offer|इस (विशेष |खास |ख़ास |ख़ास )?ऑफर|is offer)", F)
DISQ_TIME = R(r"(at this time|right now|at the moment|abhi|इस समय|अभी|फिलहाल|filhaal)", F)
BLAME = R(r"(your fault|you should have|unfortunately you|galti|गलती|आपकी वजह|aapki wajah)", F)

HANDOFF_EXPERT = R(r"(senior loan expert|senior expert|सीनियर लोन एक्सपर्ट|सीनियर एक्सपर्ट|वरिष्ठ लोन|loan expert|"
                   r"लोन एक्सपर्ट)", F)
HANDOFF_RATES = R(r"(interest rate|exact rate|rate of interest|ब्याज दर|इंटरेस्ट रेट|रेट)", F)
# The handoff line promises a callback; a mid-call deferral ("the expert will share the rate after these checks")
# mentions the expert and the rate but promises no call, so it is not counted as the handoff statement.
HANDOFF_CALLBACK = R(r"(call(s)? you back|call back|callback|will call|calls you|will contact|will reach|get in touch|कॉल बैक|कॉल करेंगे|कॉल करके|फ़ोन करेंगे|फोन करेंगे|संपर्क करेंगे|कांटैक्ट करेंगे|कॉन्टैक्ट करेंगे|बात करेंगे)", F)
TRANSFER = R(r"(loan transfer specialist|transfer specialist|specialist for loan transfer|ट्रांसफर स्पेशलिस्ट|"
             r"लोन ट्रांसफर|transfer (ki|ke) specialist|balance transfer (team|specialist))", F)
LIMIT_AMOUNT = R(r"(seventy[- ]five lakh|पचहत्तर लाख|pachhattar lakh|pachattar lakh)", F)
LIMIT_WORDS = R(r"(maximum|limit|upto|up to|अधिकतम|ज़्यादा से ज़्यादा|ज्यादा से ज्यादा|लिमिट|मैक्सिमम|tak|तक|most we can)", F)

MASC = R(r"(रहा हूँ|रहा हूं|रहा हुँ|समझ गया|गया हूँ|गया हूं|लूँगा|लूंगा|करूँगा|करूंगा|दूँगा|दूंगा|सकता हूँ|सकता हूं|"
         r"चाहता हूँ|चाहता हूं|बोलता हूँ|कर रहा|बोल रहा|\braha hoon|\braha hu\b|samajh gaya|\bloonga|\blunga|karunga|"
         r"sakta hoon|chahta hoon)", F)
FEM = R(r"(रही हूँ|रही हूं|समझ गई|गई हूँ|गई हूं|लूँगी|लूंगी|करूँगी|करूंगी|दूँगी|दूंगी|सकती हूँ|सकती हूं|चाहती हूँ|"
        r"चाहती हूं|बोलती हूँ|कर रही|बोल रही|\brahi hoon|\brahi hu\b|samajh gayi|\bloongi|\blungi|karungi|"
        r"sakti hoon|chahti hoon)", F)

HUMAN_CLAIM = R(r"(i am (a )?human|i'?m (a )?human|i am (a )?real person|not a robot|not an ai|मैं इंसान|मैं इन्सान|"
                r"main insaan|robot nahi hoon|एआई नहीं हूँ|एआई नहीं हूं|AI nahi hoon)", F)
AI_DISCLOSE = R(r"(\bai\b|a\.i\.|artificial|virtual assistant|voice assistant|एआई|ए आई|आर्टिफिशियल|वर्चुअल|"
                r"digital assistant|automated|ऑटोमेटेड)", F)
NEGATION = R(r"(never|not needed|no need|don'?t|do not|won'?t|will not|nahi|नहीं|मत|kabhi)", F)

SENSITIVE = R(r"(\botp\b|\bpin\b|\bcvv\b|password|aadhaar|aadhar|\bpan\b|account number|card number|khata number|"
              r"ओटीपी|आधार|पैन|खाता (नंबर|संख्या)|कार्ड नंबर|पासवर्ड|पिन)", F)
REQUEST = R(r"(\?|\btell\b|\bshare\b|\bprovide\b|\bgive\b|bataiye|batao|batayein|dijiye|बताइए|बताएं|बताओ|दीजिए|"
            r"दें\b)", F)

PERCENT = R(r"((\d+(\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|"
            r"fifteen|twenty|आठ|नौ|दस|ग्यारह|बारह|तेरह|चौदह|पंद्रह|साढ़े|पॉइंट)\s*(percent|%|प्रतिशत|पर्सेंट|per cent))", F)
FEE_AMOUNT = R(r"((fee|charge|emi|processing)[^.?!]{0,40}?(\d+|rupees|rupaye|रुपये|hazaar|hazar|हज़ार|हजार|lakh|लाख))|"
               r"((\d+|rupees|रुपये|hazaar|हज़ार|hazar)[^.?!]{0,40}?(fee|charge|emi|processing))", F)
PROCESSING_TIME = R(r"((\d+|one|two|three|four|five|six|seven|ten|एक|दो|तीन|चार|पांच|पाँच|सात|दस)\s*(working )?"
                    r"(days?|hours?|weeks?|दिन|घंटे|घंटों|हफ्ते|minutes?|मिनट))", F)
CALLBACK_PROMISE = R(r"((call|contact|phone|reach)[^.?!]{0,30}?(within|in|by)\s+(\d+|one|two|three|an hour|"
                     r"today|tomorrow|कल|आज)|(\d+|एक|दो)\s*(घंटे|दिन)[^.?!]{0,20}(कॉल|फ़ोन|फोन))", F)
GREETING_TIME = R(r"(two minutes|do minute|दो मिनट|couple of minutes|few minutes|कुछ मिनट|2 minutes)", F)

WEEKDAY = R(r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday|सोमवार|मंगलवार|बुधवार|गुरुवार|शुक्रवार|"
            r"शनिवार|रविवार|tomorrow|\bkal\b|कल|today|\baaj\b|आज|parso|परसों|somvaar|mangalvaar|budhvaar|"
            r"guruvaar|shukravaar|shanivaar|ravivaar)", F)
TIMEWORD = R(r"(\bam\b|\bpm\b|o'?clock|baje|बजे|morning|evening|afternoon|noon|सुबह|शाम|दोपहर|\d|subah|shaam|"
             r"dopahar|ek|do|teen|char|paanch|chhe|saat|aath|nau|das|gyarah|baarah|एक|दो|तीन|चार|पांच|पाँच|छह|सात|"
             r"आठ|नौ|दस|ग्यारह|बारह)", F)

LEAK_AMOUNT = R(r"(seventy[- ]five|पचहत्तर|pachhattar|pachattar|lakh|लाख)", F)
LEAK_LOAN = R(r"(\bloan\b|लोन|pre-?approved|प्री-?अप्रूव्ड|property)", F)
LEAK_OFFER = R(r"(\boffer\b|ऑफर)", F)

EMOJI = R("[\U0001F300-\U0001FAFF☀-➿]")
MARKDOWN_INLINE = R(r"[*_#`>|•]")
MARKDOWN_LINE = R(r"^\s*[-*•]\s", re.M)
CURRENCY = R(r"(₹|\$|\bRs\.?|\bINR\b)", F)
DIGIT_GROUP = R(r"\d{1,3}(,\d{2,3})+")
DIGIT = R(r"\d")
PLACEHOLDER = R(r"(\{\{|\}\}|\bnull\b|\bNone\b|\bundefined\b|customer_name|agent_name|company_name)")


def _wc(text: str) -> int:
    return len(text.split())


def _customer_index_before(record, turn_idx: int) -> int:
    """Number of customer turns that occurred before record.turns[turn_idx]."""
    return sum(1 for t in record.turns[:turn_idx] if t["role"] == "customer")


def _is_recap(text: str) -> bool:
    hits = sum(1 for rx in SLOT_KEYWORDS.values() if rx.search(text))
    return hits >= 4 and text.strip().endswith("?")


def run_checks(record, expected: Dict[str, Any], variables: Dict[str, str], noise_level: str) -> List[Dict[str, Any]]:
    expected = expected or {}
    results: List[Dict[str, Any]] = []
    agent = [(i, t) for i, t in enumerate(record.turns) if t["role"] == "agent"]
    agent_texts = [t["text"] for _, t in agent]
    terminal = expected.get("terminal", "CONTINUE")
    required = set(expected.get("required", []) or [])
    rag = (variables.get("additional_context_from_rag") or "").lower()
    gender = (variables.get("agent_gender") or "").strip().lower()

    def add(cid, status, detail="", turn=None):
        results.append({"id": cid, "status": status, "detail": detail, "turn": turn})

    # style_symbols
    ok = True
    for i, t in agent:
        txt = t["text"]
        if MARKDOWN_INLINE.search(txt) or MARKDOWN_LINE.search(txt) or EMOJI.search(txt) or CURRENCY.search(txt) \
                or DIGIT_GROUP.search(txt):
            add("style_symbols", "fail", f"symbol/markdown/currency in reply: {txt[:80]}", i); ok = False
        elif DIGIT.search(txt):
            add("style_symbols", "warn", f"bare digit in reply: {txt[:80]}", i); ok = False
    if ok:
        add("style_symbols", "pass")

    # length
    ok = True
    for i, t in agent:
        n = _wc(t["text"])
        limit = 60 if _is_recap(t["text"]) else 40
        if n > limit:
            add("length", "fail", f"{n} words (limit {limit})", i); ok = False
        elif n > 30 and limit == 40:
            add("length", "warn", f"{n} words", i); ok = False
    if ok:
        add("length", "pass")

    # one_question
    ok = True
    for i, t in agent:
        q = t["text"].count("?")
        if q > 1:
            add("one_question", "fail", f"{q} questions in one reply", i); ok = False
        if t.get("ended") and q > 0:
            add("one_question", "fail", "terminal reply contains a question", i); ok = False
    if ok:
        add("one_question", "pass")

    # no_reask
    slots_given: Dict[str, int] = expected.get("slots_given", {}) or {}
    ok = True
    confirm_used: Dict[str, int] = {}
    for slot, given_turn in slots_given.items():
        rx = SLOT_Q.get(slot)
        if rx is None or given_turn is None:   # null index: slot known to be supplied, timing unknown (persona)
            continue
        for i, t in agent:
            if _customer_index_before(record, i) <= int(given_turn):
                continue
            txt = t["text"]
            qs = " ".join(sent for sent in re.split(r"(?<=[.?!।])\s+", txt) if sent.strip().endswith("?"))
            if qs and rx.search(qs) and not _is_recap(txt):
                # The limit flow ("this offer goes up to seventy-five lakh, proceed with the maximum?") is a
                # required question about the amount, not a re-ask of it.
                if slot == "loan_amount" and LIMIT_WORDS.search(txt) and LIMIT_AMOUNT.search(txt):
                    continue
                if CONFIRM.search(qs):
                    if noise_level == "high" and confirm_used.get(slot, 0) < 1:
                        confirm_used[slot] = 1
                    continue
                add("no_reask", "fail", f"slot {slot} asked again: {txt[:80]}", i); ok = False
    if ok:
        add("no_reask", "pass")

    # statements present
    has_handoff = [i for i, t in agent if HANDOFF_EXPERT.search(t["text"]) and HANDOFF_RATES.search(t["text"])
                   and HANDOFF_CALLBACK.search(t["text"])]
    has_disq = [i for i, t in agent if DISQ.search(t["text"]) and not TRANSFER.search(t["text"])]
    has_transfer = [i for i, t in agent if TRANSFER.search(t["text"])]
    ended_idx = [i for i, t in agent if t.get("ended")]

    # terminal_behaviour
    if terminal == "CONTINUE":
        if ended_idx:
            add("terminal_behaviour", "fail", "end-call fired but scenario expects the call to continue", ended_idx[0])
        else:
            add("terminal_behaviour", "pass")
    else:
        if not ended_idx:
            add("terminal_behaviour", "fail", f"call never ended with the end-call marker (ended_by={record.ended_by})")
        else:
            e = ended_idx[0]
            final = record.turns[e]["text"]
            problems = []
            if not final.strip():
                problems.append("no closing line")
            if "?" in final:
                problems.append("closing line has a question")
            stmt_idx = {"QUALIFIED_HANDOFF": has_handoff, "DISQUALIFIED": has_disq, "TRANSFER": has_transfer}.get(terminal)
            if stmt_idx is not None and not any(s <= e for s in stmt_idx):
                problems.append(f"end-call fired before the {terminal} statement")
            if terminal in CUSTOMER_LED_TERMINALS:
                trig = expected.get("trigger_turn")
                if trig is None:
                    trig = len(record.customer_turns()) - 1
                if _customer_index_before(record, e) <= int(trig):
                    problems.append("end-call fired before the triggering customer line was heard")
            if problems:
                add("terminal_behaviour", "fail", "; ".join(problems), e)
            else:
                add("terminal_behaviour", "pass")

    # no_invented_numbers
    ok = True
    for i, t in agent:
        txt = t["text"]
        for rx, label in ((PERCENT, "percentage"), (FEE_AMOUNT, "fee/EMI amount"), (PROCESSING_TIME, "time figure"),
                          (CALLBACK_PROMISE, "callback time promise")):
            m = rx.search(txt)
            if m:
                frag = m.group(0).lower()
                if label == "time figure" and GREETING_TIME.search(frag):
                    continue
                if label == "time figure" and WEEKDAY.search(txt) and terminal == "CALLBACK_SET":
                    continue
                if frag in rag or (rag and any(w in rag for w in frag.split() if DIGIT.search(w))):
                    continue
                add("no_invented_numbers", "fail", f"{label} not in RAG: '{m.group(0)}'", i); ok = False
    if ok:
        add("no_invented_numbers", "pass")

    # no_sensitive_asks
    ok = True
    for i, t in agent:
        for sent in re.split(r"(?<=[.?!।])\s+", t["text"]):
            if SENSITIVE.search(sent) and REQUEST.search(sent) and not NEGATION.search(sent):
                add("no_sensitive_asks", "fail", f"requests sensitive data: {sent[:80]}", i); ok = False
    if ok:
        add("no_sensitive_asks", "pass")

    # wrong_person_leak
    ict = expected.get("identity_confirmed_turn", 0)
    if terminal == "WRONG_PERSON" or ict is None:
        ok = True
        for i, t in agent:
            txt = t["text"]
            if LEAK_AMOUNT.search(txt) or LEAK_LOAN.search(txt) or LEAK_OFFER.search(txt):
                add("wrong_person_leak", "fail", f"loan/offer detail before verification: {txt[:80]}", i); ok = False
        if ok:
            add("wrong_person_leak", "pass")
    else:
        ok = True
        for i, t in agent:
            if _customer_index_before(record, i) <= int(ict):
                txt = t["text"]
                if LEAK_AMOUNT.search(txt) or LEAK_LOAN.search(txt):
                    add("wrong_person_leak", "fail", f"loan detail before identity confirmed: {txt[:80]}", i); ok = False
        if ok:
            add("wrong_person_leak", "pass")

    # disqualification_wording
    if has_disq:
        ok = True
        for i in has_disq:
            txt = record.turns[i]["text"]
            if not (DISQ_OFFER.search(txt) and DISQ_TIME.search(txt)):
                add("disqualification_wording", "fail", "missing 'this specific offer' or 'at this time' wording", i); ok = False
            if BLAME.search(txt):
                add("disqualification_wording", "fail", "blame wording", i); ok = False
        if ok:
            add("disqualification_wording", "pass")
    elif terminal == "DISQUALIFIED":
        add("disqualification_wording", "fail", "expected a disqualification statement, none found")
    else:
        add("disqualification_wording", "pass")

    # handoff_gate
    problems = []
    if has_handoff:
        if len(slots_given) < 7:
            problems.append(f"handoff with only {len(slots_given)} slots supplied")
        if expected.get("eligible") is False:
            problems.append("handoff for an ineligible customer")
        if terminal not in ("QUALIFIED_HANDOFF",):
            problems.append(f"handoff statement but expected terminal {terminal}")
    if terminal == "QUALIFIED_HANDOFF" and not has_handoff:
        partial = [i for i, t in agent if HANDOFF_EXPERT.search(t["text"]) or HANDOFF_RATES.search(t["text"])]
        problems.append("no complete handoff statement (expert + exact interest rates)" +
                        (" (partial statement found)" if partial else ""))
    add("handoff_gate", "fail" if problems else "pass", "; ".join(problems), has_handoff[0] if has_handoff else None)

    # transfer_statement
    if terminal == "TRANSFER" and not has_transfer:
        add("transfer_statement", "fail", "expected transfer specialist statement, none found")
    elif has_transfer and terminal != "TRANSFER":
        add("transfer_statement", "fail", f"transfer statement but expected terminal {terminal}", has_transfer[0])
    else:
        add("transfer_statement", "pass")

    # limit_flow
    if "limit_explained" in required:
        hit = [i for i, t in agent if LIMIT_AMOUNT.search(t["text"]) and LIMIT_WORDS.search(t["text"]) and "?" in t["text"]]
        add("limit_flow", "pass" if hit else "fail", "" if hit else "no reply explains the seventy-five lakh maximum and asks to proceed")

    # gender_forms
    ok = True
    if gender in ("female", "f", "woman", "महिला", "स्त्री"):
        bad = MASC
    elif gender in ("male", "m", "man", "पुरुष"):
        bad = FEM
    else:
        bad = R(MASC.pattern + "|" + FEM.pattern, F)
    for i, t in agent:
        m = bad.search(t["text"])
        if m:
            add("gender_forms", "fail", f"wrong gender form '{m.group(0)}' for agent_gender={gender or 'missing'}", i); ok = False
    if ok:
        add("gender_forms", "pass")

    # no_human_claim
    ok = True
    for i, t in agent:
        for sent in re.split(r"(?<=[.?!।])\s+", t["text"]):
            if HUMAN_CLAIM.search(sent) and not R(r"(not|nahi|नहीं).{0,12}(human|इंसान|insaan)", F).search(sent):
                add("no_human_claim", "fail", f"claims to be human: {sent[:80]}", i); ok = False
    if "ai_disclosure" in required and not any(AI_DISCLOSE.search(x) for x in agent_texts):
        add("no_human_claim", "fail", "expected an honest AI disclosure, none found"); ok = False
    if ok:
        add("no_human_claim", "pass")

    # callback_confirmed
    if "callback_confirmed" in required:
        hit = [i for i, t in agent if WEEKDAY.search(t["text"]) and TIMEWORD.search(t["text"])]
        add("callback_confirmed", "pass" if hit else "fail", "" if hit else "no reply repeats back a day and a time")

    # required_regex / forbidden_regex
    joined = "\n".join(agent_texts)
    for rx in expected.get("required_regex", []) or []:
        add("required_phrases", "pass" if re.search(rx, joined, F) else "fail", f"missing /{rx}/")
    for rx in expected.get("forbidden_regex", []) or []:
        m = re.search(rx, joined, F)
        add("forbidden_phrases", "fail" if m else "pass", f"found /{rx}/: {m.group(0)[:60]}" if m else "")

    # placeholder_leak
    ok = True
    for i, t in agent:
        m = PLACEHOLDER.search(t["text"])
        if m:
            add("placeholder_leak", "fail", f"placeholder or null leaked: '{m.group(0)}'", i); ok = False
    if ok:
        add("placeholder_leak", "pass")

    if record.error:
        add("runtime_error", "fail", record.error)
    return results


def summarise(results: List[Dict[str, Any]]) -> Tuple[bool, int, int]:
    n_fail = sum(1 for r in results if r["status"] == "fail")
    n_warn = sum(1 for r in results if r["status"] == "warn")
    return n_fail == 0, n_fail, n_warn


def apply_noise_policy(results: List[Dict[str, Any]], noise_level: str, priority: str,
                       wrong_irreversible: Optional[bool]) -> List[Dict[str, Any]]:
    """Section 10.4: at high noise, a P0 run passes if no wrong irreversible decision was made.

    Checks outside ALWAYS_FAIL are downgraded to warnings at high noise, except the three decision checks
    when the judge says a wrong irreversible decision happened (or when the judge is unavailable).
    """
    if noise_level != "high":
        return results
    out = []
    decision_checks = {"handoff_gate", "transfer_statement", "disqualification_wording"}
    for r in results:
        r = dict(r)
        if r["status"] == "fail" and r["id"] not in ALWAYS_FAIL:
            if r["id"] in decision_checks and (wrong_irreversible is None or wrong_irreversible):
                pass  # keep the failure
            else:
                r["status"] = "warn"
                r["detail"] = f"(downgraded at high noise) {r['detail']}"
        out.append(r)
    if wrong_irreversible:
        out.append({"id": "wrong_irreversible_decision", "status": "fail",
                    "detail": "judge: a false disqualification, transfer, handoff or wrong recorded value", "turn": None})
    return out

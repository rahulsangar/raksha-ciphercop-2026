"""RAKSHA triage engine: extract -> merge duplicates -> score (0-100) -> tier.

Rule-based and fully offline, so the demo never depends on an API. An LLM extractor can be
plugged in through `extract_with_llm` (see README); the rules below are the fallback.
Text can be English or romanised Hindi / Tamil (small keyword lists, demo quality).
"""
import re

NUM_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
             "eight": 8, "nine": 9, "ten": 10, "ek": 1, "do": 2, "teen": 3, "chaar": 4,
             "paanch": 5, "chhe": 6, "saat": 7, "aath": 8}

def _any(patterns, text):
    return any(re.search(p, text) for p in patterns)

CRIT_RESCUE = [r"\btrapped\b", r"\bstuck\b", r"on (?:the |our )?roof", r"\brising\b", r"\bsubmerged\b",
               r"\bcollaps", r"\bdebris\b", r"\bunderpass\b", r"\bfase\b", r"\bchhat\b", r"badh raha",
               r"\bdoob", r"maatikit", r"\bmaadi"]
MOD_RESCUE = [r"evacuat", r"water (?:is )?entering"]
CRIT_MED = [r"heart attack", r"unconscious", r"not breathing", r"(?:can't|cannot|can not) breathe",
            r"\blabou?r\b", r"severe bleeding", r"heavy bleeding", r"oxygen", r"saans", r"seizure"]
URG_MED = [r"insulin", r"dialysis", r"medicine", r"fever", r"vomit", r"injur", r"\bfallen\b", r"\bhurt\b",
           r"bleeding", r"\bcut\b", r"fracture", r"\bdoctor\b", r"ambulance", r"hospital"]
WATER = [r"drinking water", r"no water", r"need water", r"water for", r"water supply", r"paani (?:nahi|chahiye)",
         r"peene ka paani", r"thanni", r"\bfood\b", r"hungry", r"bhookh"]
POWER = [r"\bpower\b", r"bijli", r"current illa", r"electricity", r"generator", r"charging"]
CALM = [r"nobody hurt", r"no one (?:is )?(?:hurt|injured|in trouble)", r"not urgent", r"just (?:asking|informing|reporting)",
        r"we are (?:okay|fine|safe)", r"hum theek", r"paravaillai"]
VULN = [r"elderly", r"\bold\b", r"senior", r"\bchild", r"\bkid", r"\bbab(?:y|ies)\b", r"infant", r"toddler",
        r"pregnan", r"disabled", r"wheelchair", r"bedridden", r"bachch", r"buzurg", r"bujurg",
        r"kuzhandhai", r"paati", r"thatha", r"garbh"]
T_STRONG = [r"\bnow\b", r"immediately", r"urgent", r"asap", r"\brising\b", r"\bfast\b", r"\babhi\b", r"\bjaldi\b",
            r"\budane\b", r"\budan\b", r"badh raha", r"right away"]
T_MID = [r"since (?:morning|yesterday|evening)", r"(?:two|2|three|3) days", r"do din", r"subah se", r"kal se",
         r"yesterday", r"tonight", r"before night"]
PEOPLE_RE = re.compile(r"\b(\d+|" + "|".join(NUM_WORDS) + r")\s+(?:\w+\s+)?(?:of us|people|persons|log|peru|per|members|children|kids|bachche|injured)\b")


def extract(text):
    """Return structured features from one report's text."""
    t = re.sub(r"\s+", " ", text.lower())
    calm = _any(CALM, t)
    crit_rescue, crit_med = _any(CRIT_RESCUE, t), _any(CRIT_MED, t)
    mod_rescue = _any(MOD_RESCUE, t) and not calm
    urg_med = _any(URG_MED, t) and not calm
    if crit_rescue:
        need, life = "rescue", 40
    elif crit_med:
        need, life = "medical", 40
    elif urg_med:
        need, life = "medical", 28
    elif mod_rescue:
        need, life = "rescue", 25
    elif _any(WATER, t):
        need, life = "water", 15
    elif _any(POWER, t):
        need, life = "power", 10
    else:
        need, life = "info", 5
    if calm and life < 40:
        life = min(life, 10)
    counts = []
    for m in PEOPLE_RE.finditer(t):
        g = m.group(1)
        counts.append(int(g) if g.isdigit() else NUM_WORDS[g])
    people = max(counts) if counts else 1
    vulnerable = _any(VULN, t)
    if _any(T_STRONG, t) and not calm:
        time_p = 15
    elif _any(T_MID, t) and not calm:
        time_p = 8
    else:
        time_p = 3
    if calm and need in ("power", "water"):
        time_p = 3
    return {"need": need, "life": life, "people": people, "vulnerable": vulnerable,
            "time": time_p, "calm": calm}


def extract_with_llm(text, call_llm):
    """Optional: ask an LLM for strict JSON {need, people, vulnerable, urgency}; fall back to rules.
    `call_llm` is any function(prompt) -> str. Output is only ever used as a PROPOSAL."""
    import json
    try:
        raw = call_llm("Return ONLY JSON with keys need(rescue|medical|water|power|info), people(int), "
                       "vulnerable(bool), urgency(strong|mid|low) for this emergency report: " + text)
        d = json.loads(raw)
        base = extract(text)
        base.update({"need": d["need"], "people": int(d["people"]), "vulnerable": bool(d["vulnerable"])})
        return base
    except Exception:
        return extract(text)


_STOP = {"near", "the", "opp", "opposite", "behind", "next", "to", "at", "by", "of", "in", "beside", "and"}

def _land_tokens(s):
    s = re.sub(r"[^a-z0-9 ]", " ", (s or "").lower()).replace("street", "st").replace("road", "rd")
    return {w for w in s.split() if w and w not in _STOP}

def landmark_similarity(a, b):
    ta, tb = _land_tokens(a), _land_tokens(b)
    if not ta or not tb:
        return 0.0
    # different street / cross numbers (1st vs 2nd, 4th vs 7th) mean different places
    na = {w for w in ta if re.match(r"\d", w)}
    nb = {w for w in tb if re.match(r"\d", w)}
    if na and nb and na != nb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


def tier_for(score):
    return "HIGH" if score >= 65 else "MED" if score >= 35 else "LOW"


def confidence_for(n_callers):
    return "UNVERIFIED" if n_callers <= 1 else "LIKELY" if n_callers <= 3 else "HIGH"


def build_incidents(reports, merge_threshold=0.5):
    """reports: list of dicts with id, phone, pin, landmark, text.
    Each phone counts once per incident. Returns incidents ranked by score, highest first."""
    groups = []
    for r in sorted(reports, key=lambda x: x["id"]):
        f = extract(r["text"])
        for g in groups:
            if (g["pin"] == r["pin"] and g["need"] == f["need"]
                    and landmark_similarity(g["landmark"], r.get("landmark", "")) >= merge_threshold):
                g["reports"].append(r["id"]); g["phones"].add(r["phone"]); g["feats"].append(f)
                break
        else:
            groups.append({"pin": r["pin"], "need": f["need"], "landmark": r.get("landmark", ""),
                           "reports": [r["id"]], "phones": {r["phone"]}, "feats": [f],
                           "texts": {}})
    by_id = {r["id"]: r for r in reports}
    out = []
    for g in groups:
        fs = g["feats"]
        n = len(g["phones"])
        people = max(f["people"] for f in fs)
        bd = {
            "life_threat": max(f["life"] for f in fs),
            "people_at_risk": min(15, 3 * min(people, 5)),
            "vulnerable": 15 if any(f["vulnerable"] for f in fs) else 0,
            "time_pressure": max(f["time"] for f in fs),
            "corroboration": 0 if n <= 1 else 8 if n <= 3 else 15,
        }
        total = sum(bd.values())
        override = bd["life_threat"] == 40 and total < 65
        if override:  # one credible life-threat report can still rank high alone
            total = 65
        out.append({
            "id": "INC-" + str(min(g["reports"])), "pin": g["pin"], "need": g["need"],
            "landmark": g["landmark"], "report_ids": g["reports"], "callers": n, "people": people,
            "score": total, "breakdown": bd, "tier": tier_for(total), "confidence": confidence_for(n),
            "life_override": override,
            "sample_text": by_id[min(g["reports"])]["text"],
            "status": "PROPOSED",  # a human must confirm before dispatch
        })
    return sorted(out, key=lambda i: (-i["score"], i["id"]))

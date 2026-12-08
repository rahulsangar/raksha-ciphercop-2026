"""Area-level status for the control room. An area here is a PIN code.

The AI PROPOSES an area priority; an officer confirms it (see /api/areas/<pin>/priority).
Weights below are a proposal, not tuned on real data.
Silence is never treated as safe: an area with no reports is UNHEARD and escalates over time.
"""
import time

WEIGHTS = {"worst_case": 0.50, "people_at_risk": 0.25, "high_cases": 0.15, "unserved_high": 0.10}


def label_for(score):
    return "CRITICAL" if score >= 75 else "SERIOUS" if score >= 50 else "WATCH" if score >= 25 else "QUIET"


def summarize_areas(incidents, reports, pins, dispatch=None, now=None, alert_started=None,
                    amber_s=600, red_s=1200, priority=None):
    """Returns one dict per area, sorted by area priority (highest first)."""
    now = now or time.time()
    dispatch = dispatch or {}
    priority = priority or {}
    out = []
    for pin, meta in pins.items():
        rs = [r for r in reports if r["pin"] == pin]
        incs = [i for i in incidents if i["pin"] == pin]
        urgent = [i for i in incs if i["need"] != "info"]
        last = max((r["ts"] for r in rs), default=None)
        base = {"pin": pin, "name": meta["name"], "lat": meta["lat"], "lng": meta["lng"],
                "reports": len(rs), "last_heard_s": None if last is None else int(now - last),
                "confirmed_priority": priority.get(pin)}
        if not rs:
            silence = (now - alert_started) if alert_started else 0
            sub = "red" if silence > red_s else "amber" if silence > amber_s else "waiting"
            score = {"red": 70, "amber": 50, "waiting": 0}[sub]
            out.append({**base, "label": "UNHEARD" if sub != "waiting" else "NO REPORTS YET", "silence": sub,
                        "score": score, "breakdown": {}, "cases": {"HIGH": 0, "MED": 0, "LOW": 0},
                        "people_at_risk": 0, "vulnerable_cases": 0, "needs": {}, "dispatched": 0,
                        "high_waiting": 0, "top_case": None,
                        "note": {"red": "Unreachable: escalate to volunteer, radio or patrol",
                                 "amber": "No contact since the alert: escalate to the village volunteer",
                                 "waiting": "Waiting for first reports"}[sub]})
            continue
        cases = {"HIGH": 0, "MED": 0, "LOW": 0}
        for i in incs:
            cases[i["tier"]] += 1
        live = [i for i in urgent if i["tier"] in ("HIGH", "MED")]
        people = sum(i["people"] for i in live)
        high = [i for i in urgent if i["tier"] == "HIGH"]
        waiting = [i for i in high if i["id"] not in dispatch]
        needs = {}
        for i in live:
            needs[i["need"]] = needs.get(i["need"], 0) + 1
        worst = max((i["score"] for i in urgent), default=0)
        bd = {"worst_case": WEIGHTS["worst_case"] * worst,
              "people_at_risk": WEIGHTS["people_at_risk"] * min(100, people * 5),
              "high_cases": WEIGHTS["high_cases"] * min(100, len(high) * 25),
              "unserved_high": WEIGHTS["unserved_high"] * (100 if waiting else 0)}
        score = round(sum(bd.values()))
        top = max(urgent, key=lambda i: i["score"], default=None)
        out.append({**base, "label": label_for(score), "silence": None, "score": score,
                    "breakdown": {k: round(v) for k, v in bd.items()}, "cases": cases,
                    "people_at_risk": people, "vulnerable_cases": sum(1 for i in live if i["breakdown"]["vulnerable"]),
                    "needs": needs, "dispatched": sum(1 for i in urgent if i["id"] in dispatch),
                    "high_waiting": len(waiting),
                    "top_case": None if not top else {"id": top["id"], "need": top["need"], "score": top["score"],
                                                      "landmark": top["landmark"]},
                    "note": ""})
    return sorted(out, key=lambda a: (-a["score"], a["pin"]))

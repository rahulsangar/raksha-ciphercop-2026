"""Quick checks for the area status logic. Run: python test_area.py"""
import json, time
import triage
from area_status import summarize_areas
from config import PINS

rows = json.load(open("data/synthetic_reports.json"))
now = time.time()
reports = [dict(r, ts=now - 60) for r in rows]
incs = triage.build_incidents(reports)

areas = summarize_areas(incs, reports, PINS, now=now, alert_started=now)
by = {a["pin"]: a for a in areas}
assert areas == sorted(areas, key=lambda a: (-a["score"], a["pin"])), "areas must be sorted by priority"
assert by["600042"]["label"] in ("CRITICAL", "SERIOUS") and by["600042"]["people_at_risk"] > 0
assert by["600100"]["reports"] == 0 and by["600100"]["label"] == "NO REPORTS YET"

# silence is never safe: no reports for a long time -> UNHEARD, and it ranks above QUIET areas
late = {a["pin"]: a for a in summarize_areas(incs, reports, PINS, now=now + 2000, alert_started=now)}
assert late["600100"]["label"] == "UNHEARD" and late["600100"]["silence"] == "red" and late["600100"]["score"] >= 70

# dispatching a HIGH case lowers the 'waiting' count for its area
top = incs[0]
before = by[top["pin"]]["high_waiting"]
after = {a["pin"]: a for a in summarize_areas(incs, reports, PINS, {top["id"]: {}}, now, now)}[top["pin"]]["high_waiting"]
assert after == before - 1

# a quiet area: only low-urgency reports
quiet = [dict(r, ts=now) for r in rows if r["expected_tier"] == "LOW" and r["pin"] == "600042"]
q = summarize_areas(triage.build_incidents(quiet), quiet, {"600042": PINS["600042"]}, now=now)[0]
assert q["label"] == "QUIET" and q["score"] < 25, q["score"]
print("area status checks passed")

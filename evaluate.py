"""Evaluates triage.py against the synthetic ground truth. Run: python evaluate.py
Caveat: the dataset is small, synthetic and written by the same team as the rules, so results are
optimistic and indicative only. The pilot plan is to re-measure on real, labelled calls."""
import json, itertools, collections
import triage

rows = json.load(open("data/synthetic_reports.json"))
incs = triage.build_incidents(rows)
rep_to_inc = {rid: i for i in incs for rid in i["report_ids"]}

n = len(rows)
need_ok = tier_ok = people_ok = 0
under, over, errors = 0, 0, []
rank = {"LOW": 0, "MED": 1, "HIGH": 2}
for r in rows:
    i = rep_to_inc[r["id"]]
    need_ok += i["need"] == r["expected_need"]
    tier_ok += i["tier"] == r["expected_tier"]
    people_ok += i["people"] == r["expected_people"]
    if rank[i["tier"]] < rank[r["expected_tier"]]:
        under += 1
    if rank[i["tier"]] > rank[r["expected_tier"]]:
        over += 1
    if i["tier"] != r["expected_tier"] or i["need"] != r["expected_need"]:
        errors.append((r["id"], r["expected_need"], r["expected_tier"], i["need"], i["tier"], i["score"], r["text"][:70]))

# duplicate merging: pairwise precision / recall over report pairs
pairs_true = {(a["id"], b["id"]) for a, b in itertools.combinations(rows, 2) if a["incident_id"] == b["incident_id"]}
pairs_pred = {(a["id"], b["id"]) for a, b in itertools.combinations(rows, 2) if rep_to_inc[a["id"]]["id"] == rep_to_inc[b["id"]]["id"]}
tp = len(pairs_true & pairs_pred)
prec = tp / len(pairs_pred) if pairs_pred else 1.0
rec = tp / len(pairs_true) if pairs_true else 1.0

# ranking: of the incidents a human marked HIGH, how many are in the top-k of our ranking (k = #HIGH)
truth_by_inc = {}
for r in rows:
    truth_by_inc[rep_to_inc[r["id"]]["id"]] = r["expected_tier"]
k = sum(1 for r in {x["incident_id"]: x for x in rows}.values() if r["expected_tier"] == "HIGH")
topk = [truth_by_inc[i["id"]] for i in incs[:k]]
topk_prec = sum(t == "HIGH" for t in topk) / k

print(f"reports: {n}   incidents (truth): {len({r['incident_id'] for r in rows})}   incidents (predicted): {len(incs)}")
print(f"need accuracy:            {need_ok}/{n} = {need_ok/n:.0%}")
print(f"priority tier accuracy:   {tier_ok}/{n} = {tier_ok/n:.0%}")
print(f"under-triaged (too low):  {under}   over-triaged (too high): {over}")
print(f"people count exact:       {people_ok}/{n} = {people_ok/n:.0%}")
print(f"duplicate merge precision {prec:.0%}, recall {rec:.0%}")
print(f"top-{k} ranking precision (HIGH incidents ranked on top): {topk_prec:.0%}")
if errors:
    print("\nMistakes (id, exp need, exp tier, got need, got tier, score, text):")
    for e in errors:
        print(" ", e)

# RAKSHA: alert + guide + listen + AI-ranked rescue dispatch

Team PHOENIX | CipherCop 2026, Track 2: AI for Disaster Resilience

RAKSHA closes the loop after a disaster alert. SACHET cell broadcast warns people, but it is one-way.
RAKSHA adds survival guidance, a reply channel (voice, SMS, missed call), AI ranking of the replies by risk
to life, and human-approved dispatch of the nearest capable unit. Areas that stay silent never look safe.

## Run it (2 minutes)

```bash
pip install -r requirements.txt      # Flask only
python app.py                        # open http://localhost:5000
```

1. Click **Load demo replay** (loads 40 synthetic reports for a Chennai flood scenario).
2. Watch the map and the lists. Every individual problem is a dot on the map, ranked on the right with its 0 to 100 score and breakdown.
   Below the map, each **area** (PIN code) has a status card. Click an area to zoom in and see only its problems.
   Click **Mark priority area** to confirm an area as the priority (an officer's decision, logged).
3. Click **Approve dispatch**: the nearest unit with the right capability gets an SMS packet (simulated).
   Click **Unit: unable** to see automatic re-routing to the next unit.
4. Use **Approve as Officer 1 / Officer 2** for the two-person alert approval, and **Cancel** for the correction flow.
5. Silent areas turn amber then red. For a quick demo: `SILENCE_AMBER_S=20 SILENCE_RED_S=40 python app.py`.

Offline checks (no server needed):

```bash
python build_dataset.py   # regenerates data/synthetic_reports.json
python evaluate.py        # accuracy of the triage engine against the labelled set
python test_area.py       # checks for the area status logic
```

Test the phone webhooks without Twilio:

```bash
curl -X POST localhost:5000/twilio/sms -d "From=+910000000001" -d "Body=600042 Gandhi Road bus stand; trapped 4 people, water rising"
curl -X POST localhost:5000/twilio/voice          # returns TwiML with guidance and the PIN prompt
```

## What is real and what is simulated

| Built and working | Simulated and labelled | Roadmap |
|---|---|---|
| Triage engine (extract, merge duplicates, score, tier) | Sensor feed (event replay only) | Real SACHET / 112 / SDRF integration |
| Dashboard, map with a dot per problem, ranked list with score breakdown, area status cards and priority confirmation | Cell broadcast delivery (we only generate CAP 1.2) | Live speech-to-text on real calls |
| Two-person approval, fast track with reason, cancel and correction | Responder stations (teammates' phones in a live demo) | LLM extraction (hook in `triage.extract_with_llm`) |
| Human-approved dispatch, SMS packet, accept/unable, auto re-route | Phone calls: webhooks written, tested with curl, not with live Twilio | LoRa buttons, satellite, drones |
| "Last heard from" timer: unheard areas go amber then red | Dataset: synthetic transcripts | Hindi / Tamil native-speaker review |
| Audit log, CAP 1.2 generator, SMS reply webhook | | |

## How the AI ranking works (`triage.py`)

1. **Extract**: need (rescue, medical, water, power, info), people count, vulnerable person, time pressure. Keyword rules
   for English and romanised Hindi / Tamil. Calm phrases ("not urgent", "nobody hurt") lower the score.
2. **Merge duplicates**: same PIN code and need, and a similar address (different street numbers never merge).
   Each phone counts once.
3. **Score 0 to 100**: life threat 40, people at risk 15, vulnerable person 15, time pressure 15, corroboration 15.
   A single credible life-threat report is floored at 65, so it cannot be buried by a lack of callers.
4. **Tier**: HIGH at 65 or more, MED at 35 or more, LOW below. Confidence: 1 caller unverified, 2 to 3 likely, 4 or more high.
5. **Human in the loop**: every score is a proposal. An officer approves every dispatch. Every action is logged.

## Area status (new): which whole area needs help first (`area_status.py`)

Besides each individual problem, every area (a PIN code, for example 600042 Velachery) gets a status card:
label (CRITICAL, SERIOUS, WATCH, QUIET, UNHEARD), area priority score, counts of HIGH / MED / LOW problems,
people at risk, cases with children, elderly or pregnant people, needs (rescue, medical, water, power),
units dispatched versus HIGH cases still waiting, last heard, and the top case.

Area priority score (0 to 100, breakdown shown on the card):
50% worst case in the area + 25% people at risk (20 people = full marks) + 15% number of HIGH cases (4 = full marks)
+ 10% if any HIGH case is still waiting for a unit. Labels: CRITICAL 75+, SERIOUS 50 to 74, WATCH 25 to 49, QUIET below 25.

Silence is never safe: an area with no reports is **NO REPORTS YET** until the amber timer, then **UNHEARD (amber)** with
score 50, then **UNHEARD (red)** with score 70 and an escalation note (volunteer, radio, patrol).
The AI only proposes: an officer confirms the priority area and the action goes in the audit log.

**Limits.** An area is a PIN code, not an official ward boundary. The weights are a proposal and are not tuned on real data.
Map dots use the PIN centroid plus an offset taken from the landmark text, so positions are approximate; a real system
would geocode the spoken address. In the synthetic replay the three reporting areas all score CRITICAL, because the dataset
has several life-threat cases in each; the ranking between them is therefore close.

## Results on the synthetic set (`python evaluate.py`)

40 reports, 33 incidents. 28 incidents were written with the rules in view; 5 stress cases were added afterwards
and were not tuned for.

| Metric | Result |
|---|---|
| Need classified correctly | 36 of 40 (90%) |
| Priority tier correct | 35 of 40 (88%) |
| Under-triaged (ranked too low) / over-triaged | 5 / 0 |
| Duplicate merging (pairwise) | precision 100%, recall 100% |
| Top-12 ranking contains the expected HIGH incidents | 83% |

**Honest limits.** The dataset is small, synthetic and written by the same team as the rules, so these numbers are
optimistic. All 5 misses are wording the keyword rules do not know ("water has reached the first floor",
"very sick and cannot get up", a Hindi message mixing a fall and "behosh"). This is the case for the LLM extractor
and for measuring on real labelled calls in a pilot. The dangerous error type is under-triage, so the dashboard
shows the original text and audio next to every score and a human reviews before dispatch.

## Files

```
app.py                      Flask server: dashboard API, approval, dispatch, Twilio webhooks, CAP generator
triage.py                   extraction, duplicate merge, scoring
area_status.py              area-level status and priority score
test_area.py                checks for the area status logic
config.py                   demo PIN centroids and simulated responder units (approximate, demo data)
build_dataset.py            builds the synthetic dataset with hand-assigned ground truth
evaluate.py                 metrics against ground truth
data/synthetic_reports.json 40 synthetic reports (English, romanised Hindi and Tamil)
data/evaluation_output.txt  output of the last evaluate.py run
static/dashboard.html       control-room dashboard (Leaflet map needs internet)
```

## Privacy and safety notes

Calls would announce recording. Recordings are kept beside transcripts, encrypted, restricted to officials and deleted
after the emergency period. Phone numbers in the dataset are fake. Guidance wording must be validated with the SDMA
and health officials before real use. No API keys are in this repository; set Twilio and speech keys as environment variables.

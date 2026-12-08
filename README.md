# RAKSHA: alert + guide + listen + AI-ranked rescue dispatch

**CipherCop 2026 National Finals** (30 Nov to 1 Dec 2026, TGICCC, Banjara Hills, Hyderabad) | AI Disaster Response track
**Team Phoenix**, Chennai Institute of Technology | Members: _add names_

Disaster alerts such as SACHET cell broadcast warn people, but they are one-way. RAKSHA closes the loop:
survival guidance goes out, citizens report back by voice or SMS, an explainable AI score ranks the reports,
and an official approves dispatch of the nearest capable unit. An area that stays silent turns amber, then red,
so silence never looks like safety.

> This was built for a hackathon. The data is synthetic and parts of the telephony are simulated (see Status).

## How it works
1. **Alert:** two officials approve; a CAP 1.2 alert is generated (`GET /api/alert/cap`).
2. **Listen:** Twilio webhooks (`/twilio/voice`, `/twilio/sms`). A caller enters a 6-digit PIN code on the keypad (DTMF), then speaks the address and the problem. Reports are keyed by phone number plus PIN, so one phone is one vote.
3. **Triage (`triage.py`):** regex-based rule NLP extracts need, headcount, vulnerable people and urgency. Reports are merged by PIN, need and Jaccard address similarity (>= 0.5). Score out of 100: life threat 40, people at risk 15, vulnerable 15, time pressure 15, corroboration 15. A single credible life-threat report is floored at 65. HIGH >= 65, MED 35 to 64, LOW below 35.
4. **Area status (`area_status.py`):** per-PIN score; silent areas go amber (50) then red (70).
5. **Dispatch:** capability filter, then nearest unit by haversine distance from the PIN centroid. A unit replying `2` (unable) triggers automatic re-routing. Every dispatch needs an official's name and is written to the audit log.

## Run it
```bash
pip install -r requirements.txt
python app.py              # open http://127.0.0.1:5000
```
Click **Load demo replay** to load 40 synthetic reports (33 incidents), open the top case to see the score breakdown, then **Approve dispatch** and **Unit: unable** to see the re-route.
For a fast silent-area demo: `SILENCE_AMBER_S=20 SILENCE_RED_S=40 python app.py`.

Offline checks (no server needed):
```bash
python evaluate.py         # triage accuracy on the synthetic dataset
python test_area.py        # area status checks
```

## Results (synthetic data, indicative only)
40 reports, 33 incidents: need correct 90%, tier correct 88%, merge precision and recall 100%, 5 of 40 under-triaged, 0 over-triaged.
The same team wrote the data and the rules, so these numbers are optimistic. A pilot with real labelled calls is needed.

## Live phone calls (optional)
Needs a Twilio account and a public tunnel (for example `cloudflared tunnel --url http://127.0.0.1:5000`).
Set the webhook of your Twilio number to `https://<tunnel>/twilio/voice` (HTTP POST). Accepted demo PIN codes: 600042, 600091, 600061, 600100, 600119.
For outbound alert calls after two-official approval, `pip install twilio` and set the variables in `.env.example`. See `docs/DEMO_STEPS.md`.
Twilio trial accounts can only call and receive calls from verified numbers.

## Status
| Real (working) | Simulated | Design only |
|---|---|---|
| Dashboard and map, two-person alert approval and cancel, AI triage and ranking, human-approved dispatch and re-route, audit log, CAP 1.2 generator | Sensor feed, cell broadcast delivery and SACHET handover, responder stations | SARA offline mode with a local LLM (`docs/SARA_offline_design.md`) |

Voice and SMS webhooks were tested by simulation (curl) and, where noted in the demo, with a verified phone. Outbound alert calling was tested with a mock client only.

## Structure
```
app.py            Flask app: dashboard API, Twilio webhooks, dispatch, CAP
triage.py         extraction, merging, scoring
area_status.py    per-area status and silence escalation
config.py         PIN codes, units, guidance text
evaluate.py       triage evaluation       test_area.py   area checks
data/             synthetic reports and evaluation output
static/           dashboard (Leaflet map needs internet for tiles)
docs/             pitch deck, demo steps, dataset notes, SARA design
```

## Security
Never commit Twilio credentials. Use environment variables (see `.env.example`). The prototype keeps data in memory and has no real authentication.

## License
MIT

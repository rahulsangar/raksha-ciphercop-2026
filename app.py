"""RAKSHA prototype server (Flask). Run: python app.py  ->  http://localhost:5000
Everything is in memory. Cell broadcast delivery and the SACHET handover are SIMULATED:
we only generate the CAP 1.2 message an authorised agency would send."""
import hashlib, json, math, os, time
from urllib.parse import quote
from xml.sax.saxutils import escape
from flask import Flask, jsonify, request, Response, send_from_directory
import triage
try:
    from twilio.rest import Client   # optional: only needed to place outbound calls
except ImportError:
    Client = None
from area_status import summarize_areas
from config import PINS, UNITS, NEED_TO_CAPS

app = Flask(__name__, static_folder="static")
AMBER_S = int(os.environ.get("SILENCE_AMBER_S", 600))   # no contact -> amber
RED_S = int(os.environ.get("SILENCE_RED_S", 1200))      # no contact -> red
GUIDANCE = ("Flood risk in your area. Move to high ground. Store clean water and boil it before drinking. "
            "Keep your phone charged. This call may be recorded to help the rescue team.")

STATE = {}
def reset():
    STATE.clear()
    STATE.update({"reports": [], "next_id": 1, "units": {u["id"]: {**u, "available": True} for u in UNITS},
                  "dispatch": {}, "priority": {}, "audit": [], "alert": {"status": "none", "approvals": [], "started_at": None}})
reset()

def log(actor, action, detail=""):
    STATE["audit"].append({"t": time.strftime("%H:%M:%S"), "actor": actor, "action": action, "detail": detail})

def add_report(phone, pin, landmark, text, ts=None):
    for r in STATE["reports"]:                      # each phone counts once: a repeat call updates its report
        if r["phone"] == phone and r["pin"] == pin:
            r.update(landmark=landmark or r["landmark"], text=r["text"] + " | " + text, ts=ts or time.time())
            return r
    r = {"id": STATE["next_id"], "phone": phone, "pin": pin, "landmark": landmark, "text": text, "ts": ts or time.time()}
    STATE["next_id"] += 1
    STATE["reports"].append(r)
    return r

def km(a, b):
    p = math.pi / 180
    x = (math.sin((b[0]-a[0])*p/2))**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*(math.sin((b[1]-a[1])*p/2))**2
    return 12742 * math.asin(math.sqrt(x))

def best_unit(inc, tried):
    caps = NEED_TO_CAPS.get(inc["need"], set())
    here = (PINS[inc["pin"]]["lat"], PINS[inc["pin"]]["lng"]) if inc["pin"] in PINS else (0, 0)
    cands = [u for u in STATE["units"].values() if u["available"] and u["id"] not in tried and caps & set(u["caps"])]
    return min(cands, key=lambda u: km(here, (u["lat"], u["lng"])), default=None)

def packet(inc):
    return (f"RAKSHA {inc['id']}: {inc['need'].upper()} at {inc['landmark'] or 'unknown'}, PIN {inc['pin']}. "
            f"~{inc['people']} people. Priority {inc['score']}. Reply 1 to accept, 2 if unable.")

def incidents():
    out = triage.build_incidents(STATE["reports"])
    for i in out:
        d = STATE["dispatch"].get(i["id"])
        if d:
            i["status"] = d["status"].upper(); i["unit"] = d.get("unit")
        else:
            u = best_unit(i, set())
            i["suggested_unit"] = u["name"] if u else None
    return out

def marker_pos(pin, landmark):
    """Approximate position: PIN centroid plus a stable offset from the landmark text.
    A real deployment would geocode the spoken address."""
    h = hashlib.md5((pin + (landmark or "")).encode()).digest()
    ang, rad = h[0] / 255 * 2 * math.pi, 0.002 + h[1] / 255 * 0.006
    c = PINS[pin]
    return round(c["lat"] + rad * math.sin(ang), 5), round(c["lng"] + rad * math.cos(ang), 5)

# ---------------- dashboard + JSON API ----------------
@app.get("/")
def home():
    return send_from_directory("static", "dashboard.html")

@app.get("/api/state")
def api_state():
    now = time.time()
    inc = incidents()
    for i in inc:
        i["lat"], i["lng"] = marker_pos(i["pin"], i["landmark"]) if i["pin"] in PINS else (0, 0)
    areas = summarize_areas(inc, STATE["reports"], PINS, STATE["dispatch"], now, STATE["alert"]["started_at"],
                            AMBER_S, RED_S, STATE["priority"])
    return jsonify({"alert": STATE["alert"], "incidents": inc, "areas": areas,
                    "units": list(STATE["units"].values()), "audit": STATE["audit"][-12:]})

@app.post("/api/areas/<pin>/priority")
def area_priority(pin):
    """An officer confirms (or clears) an area as the priority area. The AI only proposes."""
    d = request.get_json(force=True)
    who = d.get("official", "").strip()
    if pin not in PINS:
        return jsonify({"error": "unknown PIN"}), 404
    if not who:
        return jsonify({"error": "a human must confirm the priority area"}), 400
    if d.get("clear"):
        STATE["priority"].pop(pin, None); log(who, "priority cleared", pin)
    else:
        STATE["priority"][pin] = who; log(who, "priority area confirmed", f"{pin} {PINS[pin]['name']}")
    return jsonify({"pin": pin, "confirmed_by": STATE["priority"].get(pin)})

@app.post("/api/report")
def api_report():
    d = request.get_json(force=True)
    pin = str(d.get("pin", ""))
    if pin not in PINS:
        return jsonify({"error": "unknown PIN (demo covers %s)" % ", ".join(PINS)}), 400
    r = add_report(d.get("phone", "unknown"), pin, d.get("landmark", ""), d.get("text", ""))
    return jsonify({"ok": True, "report_id": r["id"]})

@app.post("/api/replay")
def api_replay():
    reset()
    rows = json.load(open(os.path.join(os.path.dirname(__file__), "data", "synthetic_reports.json")))
    now = time.time()
    for k, r in enumerate(rows):
        add_report(r["phone"], r["pin"], r["landmark"], r["text"], ts=now - (len(rows) - k) * 15)
    STATE["alert"] = {"status": "active", "approvals": ["replay"], "started_at": now}
    log("system", "replay", f"{len(rows)} synthetic reports loaded (labelled demo data)")
    return jsonify({"ok": True, "reports": len(rows)})

@app.post("/api/reset")
def api_reset():
    reset(); return jsonify({"ok": True})


# ---------------- optional: outbound alert calls via Twilio ----------------
# Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_NUMBER, PUBLIC_URL (your ngrok https URL) and
# ALERT_NUMBERS (comma-separated, e.g. +919999999999). Without them nothing is sent and the app works as before.
TW = Client(os.environ["TWILIO_ACCOUNT_SID"], os.environ["TWILIO_AUTH_TOKEN"]) if (
    Client and os.environ.get("TWILIO_ACCOUNT_SID") and os.environ.get("TWILIO_AUTH_TOKEN")) else None
FROM = os.environ.get("TWILIO_NUMBER", "")
PUBLIC = os.environ.get("PUBLIC_URL", "").rstrip("/")
ALERT_NUMBERS = [n.strip() for n in os.environ.get("ALERT_NUMBERS", "").split(",") if n.strip()]

def send_alert(who):
    """After approval: call each number; on answer Twilio fetches /twilio/voice (guidance, PIN, address, problem)."""
    for n in ALERT_NUMBERS:
        try:
            c = TW.calls.create(to=n, from_=FROM, url=PUBLIC + "/twilio/voice")
            log(who, "alert call placed", f"{n} sid ...{c.sid[-6:]}")
        except Exception as e:
            log(who, "alert call failed", f"{n}: {e}")
        try:
            TW.messages.create(to=n, from_=FROM, body="RAKSHA alert: " + GUIDANCE + " Reply: PINCODE address; problem, people")
        except Exception as e:
            log(who, "alert sms failed", f"{n}: {e}")

# ---------------- alert approval (two officials, cancel) ----------------
@app.post("/api/alert/approve")
def alert_approve():
    d = request.get_json(force=True)
    who, a = d.get("official", "").strip(), STATE["alert"]
    if not who:
        return jsonify({"error": "official name required"}), 400
    if d.get("fast_track"):
        if not d.get("reason"):
            return jsonify({"error": "fast track needs a logged reason"}), 400
        a.update(status="active", approvals=[who], started_at=time.time())
        log(who, "alert fast-track", d["reason"])
    else:
        if who not in a["approvals"]:
            a["approvals"].append(who)
        log(who, "alert approval", f"{len(a['approvals'])}/2")
        if len(set(a["approvals"])) >= 2:
            a.update(status="active", started_at=time.time())
        else:
            a["status"] = "pending"
    if a["status"] == "active" and TW and not a.get("sent"):
        a["sent"] = True
        send_alert(who)
    return jsonify(a)

@app.post("/api/alert/cancel")
def alert_cancel():
    STATE["alert"].update(status="cancelled")
    log("official", "alert cancelled", "correction message sent to everyone alerted (simulated)")
    return jsonify({"status": "cancelled", "correction": "CORRECTION: the earlier flood alert is cancelled. Stay safe."})

@app.get("/api/alert/cap")
def alert_cap():
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
 <identifier>RAKSHA-DEMO-0001</identifier><sender>raksha-demo@example.org</sender>
 <sent>{time.strftime('%Y-%m-%dT%H:%M:%S+05:30')}</sent><status>Exercise</status><msgType>Alert</msgType><scope>Public</scope>
 <info><language>en-IN</language><category>Met</category><event>Flood risk</event><urgency>Immediate</urgency>
  <severity>Severe</severity><certainty>Likely</certainty><headline>Flood risk (demo)</headline>
  <description>Move to high ground now. Boil water before drinking. Call the helpline for help.</description>
  <area><areaDesc>Demo polygon, South Chennai</areaDesc>
   <polygon>12.99,80.18 12.99,80.23 12.89,80.23 12.89,80.18 12.99,80.18</polygon></area></info></alert>"""
    return Response(xml, mimetype="application/xml")

# ---------------- dispatch (human approves, unit replies 1/2, auto re-route) ----------------
@app.post("/api/incidents/<iid>/dispatch")
def dispatch(iid):
    who = request.get_json(force=True).get("official", "").strip()
    if not who:
        return jsonify({"error": "a human must approve every dispatch"}), 400
    inc = next((i for i in incidents() if i["id"] == iid), None)
    if not inc:
        return jsonify({"error": "unknown incident"}), 404
    d = STATE["dispatch"].setdefault(iid, {"tried": [], "status": "proposed"})
    u = best_unit(inc, set(d["tried"]))
    if not u:
        d["status"] = "no unit available"; log(who, "dispatch failed", iid)
        return jsonify({"error": "no available unit with the right capability"}), 409
    d.update(unit=u["name"], unit_id=u["id"], status="sms sent, waiting")
    d["tried"].append(u["id"]); inc["unit"] = u["name"]
    log(who, "dispatch approved", f"{iid} -> {u['name']}")
    return jsonify({"unit": u["name"], "sms": packet(inc)})

@app.post("/api/incidents/<iid>/reply")
def unit_reply(iid):
    reply = str(request.get_json(force=True).get("reply"))
    d = STATE["dispatch"].get(iid)
    if not d:
        return jsonify({"error": "not dispatched"}), 404
    if reply == "1":
        STATE["units"][d["unit_id"]]["available"] = False
        d["status"] = "en route"; log(d["unit"], "accepted", iid)
        return jsonify({"status": d["status"]})
    log(d["unit"], "unable", iid)
    inc = next(i for i in incidents() if i["id"] == iid)
    u = best_unit(inc, set(d["tried"]))
    if not u:
        d["status"] = "no unit available"
        return jsonify({"status": d["status"]})
    d.update(unit=u["name"], unit_id=u["id"], status="re-routed, waiting"); d["tried"].append(u["id"])
    log("system", "auto re-route", f"{iid} -> {u['name']}")
    return jsonify({"status": d["status"], "unit": u["name"], "sms": packet(inc)})

# ---------------- Twilio webhooks (TwiML). Test with curl; live use needs a public URL ----------------
def twiml(body):
    return Response('<?xml version="1.0" encoding="UTF-8"?><Response>' + body + "</Response>", mimetype="text/xml")

@app.route("/twilio/voice", methods=["GET", "POST"])
def voice_start():
    return twiml(f'<Gather input="dtmf" numDigits="6" action="/twilio/voice/pin"><Say>{escape(GUIDANCE)} '
                 'Please enter your six digit PIN code.</Say></Gather><Say>No input received. Goodbye.</Say>')

@app.post("/twilio/voice/pin")
def voice_pin():
    pin = request.values.get("Digits", "")
    return twiml(f'<Gather input="speech" speechTimeout="auto" action="/twilio/voice/address?pin={pin}">'
                 '<Say>Say your address or nearest landmark.</Say></Gather>')

@app.post("/twilio/voice/address")
def voice_address():
    pin, lm = request.args.get("pin", ""), request.values.get("SpeechResult", "")
    return twiml('<Gather input="speech" speechTimeout="auto" action="/twilio/voice/problem?pin=%s&amp;lm=%s">'
                 '<Say>Say the problem and how many people are with you.</Say></Gather>' % (pin, escape(quote(lm))))

@app.post("/twilio/voice/problem")
def voice_problem():
    from urllib.parse import unquote
    pin, lm = request.args.get("pin", ""), unquote(request.args.get("lm", ""))
    text, phone = request.values.get("SpeechResult", ""), request.values.get("From", "unknown")
    if pin in PINS:
        r = add_report(phone, pin, lm, text)
        return twiml(f"<Say>Your report {r['id']} is received. Help is being arranged. Stay safe.</Say>")
    return twiml("<Say>That PIN code is not covered in this demo.</Say>")

@app.post("/twilio/sms")
def sms_in():
    """SMS format: '<PIN> <address>; <problem and number of people>'"""
    body, phone = request.values.get("Body", "").strip(), request.values.get("From", "unknown")
    parts = body.split(None, 1)
    if len(parts) == 2 and parts[0] in PINS:
        lm, _, text = parts[1].partition(";")
        r = add_report(phone, parts[0], lm.strip(), (text or lm).strip())
        return twiml(f"<Message>Report {r['id']} received. Help is being arranged.</Message>")
    return twiml("<Message>Send: PINCODE address; problem and number of people</Message>")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)

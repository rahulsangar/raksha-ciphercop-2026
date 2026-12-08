# RAKSHA demo steps (CipherCop 2026)

## A. Safe demo (no Twilio needed)
1. cd prototype && python app.py   -> open http://localhost:5000
2. Click "Load demo replay": 33 incidents, ranked. Open the top case to show the score breakdown.
3. Approve dispatch, then reply "unable" to show the auto re-route. Show the audit log.

## B. Live inbound call (verified phone calls the Twilio number)
1. python app.py
2. ngrok http 5000  -> copy the https address
3. Twilio Console -> your number -> Voice "A call comes in" -> Webhook, POST: https://<ngrok>/twilio/voice
4. Call the Twilio number from your verified phone. Press PIN 600119 (accepted PINs: 600042 600091 600061 600100 600119).
5. Say the address, then: "We are trapped on the roof, water is rising fast, 5 people with two small children, come now"
6. Dashboard shows the new ranked incident within ~3 seconds.

## C. Optional: outbound call after two-official approval (needs: pip install twilio)
Start ngrok first, then set environment variables, then run python app.py:
  TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_NUMBER, PUBLIC_URL (ngrok https URL), ALERT_NUMBERS (+91..., comma-separated)
Approve as two different officials: the phone rings, and the same /twilio/voice flow runs.
Trial accounts can only call verified numbers (and only within the account's country). If it fails, check the audit log
("alert call failed" shows the reason) and fall back to section B.
Never commit the Auth Token.

## Honest status (say this)
Real: triage, dashboard, approvals, dispatch and re-route, audit log, CAP 1.2 generator, call/SMS webhooks.
Simulated: sensors, cell broadcast delivery, responder stations. Data is synthetic. SARA (offline LLM mode) is a design only.

# Dataset

`data/synthetic_reports.json`: 40 synthetic emergency reports for a Chennai flood scenario (PIN codes 600042, 600091, 600061).
Fields: id, phone (fake), pin, landmark (spoken address), text, lang (en / hi / ta, romanised),
incident_id, expected_need, expected_tier, expected_people.
Ground truth was assigned by hand per incident, independent of the scoring code. Some incidents have 2 or 3 callers to test
duplicate merging. The last 5 incidents are stress cases that were not tuned for.
No real person, call or phone number is included. Hindi and Tamil lines need native-speaker review.
Real inputs in the demo: IMD / CWC event replay would be added after field research (see the deck's reference slide).

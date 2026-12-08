"""Builds data/synthetic_reports.json: SYNTHETIC emergency call transcripts for a Chennai flood demo.
Ground truth (need, tier, people, incident) is hand-assigned per incident, independent of triage.py.
Hindi / Tamil lines are romanised, demo quality, and need native-speaker review before real use."""
import json

V, M, N = "600042", "600091", "600061"   # Velachery, Madipakkam, Nanganallur
GR, BN = "Gandhi Road near Velachery bus stand", "Baby Nagar 1st Street"
KN, RN, SN = "Kubera Nagar 4th Street", "Ram Nagar North Road", "Sadasivam Nagar main road"
N4, AT, PU = "Nanganallur 4th Main Road", "Anjaneyar temple street", "Pazhavanthangal underpass"

# (pin, need, tier, people, [(landmark, text, lang), ...])  one tuple per caller
INCIDENTS = [
 # ---- HIGH: life threat ----
 (V,"rescue","HIGH",4,[(GR,"We are trapped on the first floor, water is rising fast. 4 people including my elderly mother. Please send a boat now","en"),
                       ("Gandhi Rd, bus stand Velachery","Water entering house, my mother is old, 4 of us stuck on first floor, send boat immediately","en")]),
 (M,"rescue","HIGH",6,[(KN,"Chhat par fase hue hain, paani badh raha hai, 6 log hain, 2 bachche bhi. Jaldi madad bhejiye","hi"),
                       ("Kubera Nagar 4th St","Water rising, we are on the roof, six people with two small children, urgent help","en")]),
 (N,"medical","HIGH",1,[(AT,"My husband had a heart attack, he is unconscious, ambulance cannot reach, road flooded. Need help now","en")]),
 (V,"medical","HIGH",2,[(BN,"Pregnant woman in labour pains, flooded street, 2 of us, need ambulance immediately","en"),
                        ("Baby Nagar 1st St","Neighbour is pregnant and in labour, no way to hospital, please send help","en")]),
 (M,"rescue","HIGH",3,[(RN,"Wall collapsed, a person is trapped under debris, 3 people injured, urgent","en")]),
 (N,"rescue","HIGH",5,[(N4,"Vellam ulla vandhuduchu, 5 per maadiyil maatikittom, kuzhandhai irukku, udhavi venum udane","ta")]),
 (V,"medical","HIGH",1,[("Tharamani Link Road","Elderly father is not breathing properly, oxygen cylinder finished, need help immediately","en")]),
 (M,"medical","HIGH",1,[(SN,"Bimar buzurg ko saans nahi aa rahi, oxygen khatam, abhi madad chahiye, ek hi insaan","hi")]),
 (N,"rescue","HIGH",2,[(PU,"Car stuck in flooded underpass, water up to the roof, 2 people inside, please help","en"),
                       ("Pazhavanthangal underpass","Two people stuck in a car at the underpass, water rising, send rescue now","en"),
                       ("underpass Pazhavanthangal","Car trapped in the underpass water, I can see two people, call rescue immediately","en")]),
 (V,"rescue","HIGH",8,[(BN,"Apartment ground floor submerged, 8 people including children and old people on second floor, water still rising","en")]),
 # ---- MED ----
 (M,"medical","MED",1,[("Rajalakshmi Nagar 2nd Street","Diabetic patient has run out of insulin since morning, need medicine delivered today","en")]),
 (N,"medical","MED",2,[("Jeevan Nagar 1st Street","Child has high fever and vomiting, 2 people at home, need a doctor, roads blocked","en")]),
 (V,"water","MED",12,[("Vijayanagar 2nd Street","No drinking water since yesterday, 12 people in our building including old people, need water","en"),
                       ("Vijayanagar 2nd St","Drinking water finished, 12 people here, elderly residents, please send water","en")]),
 (M,"water","MED",5,[("Madipakkam bus stop","Paani nahi hai do din se, 5 log hain, ek bachcha bhi, peene ka paani chahiye","hi")]),
 (N,"water","MED",4,[("Nanganallur 2nd Main Road","Kudikka thanni illai, 4 peru irukkom, kuzhandhai irukku","ta")]),
 (V,"rescue","MED",2,[("Dhandeeswaram Nagar 3rd Street","Water is entering the ground floor slowly, 2 people, we want to be evacuated before night","en")]),
 (M,"medical","MED",1,[("Ram Nagar South Road","Elderly woman has fallen and hurt her leg, cannot walk, need help to hospital","en")]),
 (N,"power","MED",6,[("Jeevan Nagar 3rd Street","No power for two days, 6 people including elderly, phone batteries dead, need generator or charging point","en"),
                     ("Jeevan Nagar 3rd St","Electricity gone for 3 days, 6 of us, old parents, phones dead, need charging","en")]),
 (M,"water","MED",3,[("Sadasivam Nagar 2nd Street","No food since morning for 3 children, shops closed","en")]),
 (V,"medical","MED",1,[("Tharamani 2nd Cross Street","Deep cut on hand, bleeding but controlled with cloth, need a clinic, alone","en")]),
 # ---- LOW ----
 (N,"power","LOW",3,[("Anjaneyar temple 2nd Street","Power is out since evening, 3 of us, we are okay, just reporting","en")]),
 (V,"info","LOW",1,[("Velachery school road","Is the school open as shelter tomorrow? Just asking","en")]),
 (M,"power","LOW",2,[("Kubera Nagar 1st Street","Bijli nahi hai subah se, hum theek hain, do log","hi")]),
 (N,"water","LOW",2,[("Nanganallur 7th Main Road","Water supply is low, we have some stored, 2 people, will need more tomorrow","en")]),
 (V,"info","LOW",1,[("park near Vijayanagar","Tree fell on the road near the park, blocking traffic, nobody hurt","en")]),
 (M,"info","LOW",1,[("Madipakkam bus stop road","Road near the bus stop is flooded, knee deep, just informing, no one is in trouble","en")]),
 (N,"power","LOW",4,[("Jeevan Nagar 2nd Street","Current illa, 4 peru irukom, paravaillai, information-kaaga sollren","ta")]),
 (V,"water","LOW",3,[("Baby Nagar 4th Street","Need drinking water tomorrow morning for 3 people, not urgent","en")]),
 # ---- STRESS CASES: written after the rules were fixed and NOT tuned for. They expose rule limits. ----
 (V,"rescue","HIGH",7,[("Dhandeeswaram Nagar 1st Street","Boat needed, water has reached the first floor, 7 people here, getting worse","en")]),
 (M,"medical","MED",3,[("Ram Nagar North Road 2nd Lane","Our grandmother is very sick and cannot get up, 3 of us, no way to get her to a clinic","en")]),
 (N,"rescue","MED",5,[("Nanganallur 9th Main Road","Our road is flooded and we are scared, 5 people, not sure what to do","en")]),
 (V,"medical","HIGH",4,[("Velachery Main Road near railway station","Hum 4 log hain, ghar mein paani aa gaya, ek buzurg behosh ho gaye hain, abhi madad chahiye","hi")]),
 (M,"info","LOW",1,[("Kubera Nagar 3rd Street","Roof of the neighbour's shed is leaking, we are fine, just telling you","en")]),
]

def build():
    rows, rid, inc_no = [], 0, 0
    for pin, need, tier, people, callers in INCIDENTS:
        inc_no += 1
        for lm, text, lang in callers:
            rid += 1
            rows.append({"id": rid, "phone": "+91-90000-%05d" % rid, "pin": pin, "landmark": lm,
                         "text": text, "lang": lang, "incident_id": inc_no,
                         "expected_need": need, "expected_tier": tier, "expected_people": people})
    return rows

if __name__ == "__main__":
    rows = build()
    json.dump(rows, open("data/synthetic_reports.json", "w"), indent=1, ensure_ascii=False)
    print(len(rows), "reports,", len(INCIDENTS), "incidents")

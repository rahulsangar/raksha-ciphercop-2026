"""Demo configuration: PIN code centroids (approximate) and simulated responder units.
All locations are DEMO DATA for a Chennai flood scenario, not official boundaries."""

PINS = {
    "600042": {"name": "Velachery",      "lat": 12.9815, "lng": 80.2180},
    "600091": {"name": "Madipakkam",     "lat": 12.9624, "lng": 80.1980},
    "600061": {"name": "Nanganallur",    "lat": 12.9818, "lng": 80.1930},
    "600100": {"name": "Medavakkam",     "lat": 12.9172, "lng": 80.1927},
    "600119": {"name": "Sholinganallur", "lat": 12.9010, "lng": 80.2279},
}

# Simulated stations. In the demo these are teammates' verified phones.
UNITS = [
    {"id": "FIRE-VEL",  "name": "Fire & Rescue, Velachery",   "caps": ["fire", "boat"],   "lat": 12.9790, "lng": 80.2210},
    {"id": "BOAT-MAD",  "name": "SDRF boat team, Madipakkam", "caps": ["boat"],           "lat": 12.9650, "lng": 80.1960},
    {"id": "FIRE-TAM",  "name": "Fire & Rescue, Tambaram",    "caps": ["fire", "boat"],   "lat": 12.9249, "lng": 80.1000},
    {"id": "MED-NAN",   "name": "Ambulance 108, Nanganallur", "caps": ["medical"],        "lat": 12.9830, "lng": 80.1950},
    {"id": "MED-VEL",   "name": "Ambulance 108, Velachery",   "caps": ["medical"],        "lat": 12.9800, "lng": 80.2150},
    {"id": "RELIEF-1",  "name": "Corporation relief truck 1", "caps": ["relief"],         "lat": 12.9700, "lng": 80.2050},
    {"id": "RELIEF-2",  "name": "Corporation relief truck 2", "caps": ["relief"],         "lat": 12.9300, "lng": 80.1900},
]

NEED_TO_CAPS = {
    "rescue":  {"boat", "fire"},
    "medical": {"medical"},
    "water":   {"relief"},
    "power":   {"relief"},
    "info":    set(),
}

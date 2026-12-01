"""Synthetic hostel grievance dataset generator with planted systemic root causes."""

import os
import random
from datetime import datetime, timedelta
import pandas as pd
from validator import anonymize_student_id

SEED = 42
NUM_NORMAL_TICKETS = 420
OUTPUT_PATH = "data/hostel_grievances.csv"


def generate_dataset() -> pd.DataFrame:
    """Generate 600 realistic hostel tickets including 3 systemic failure patterns."""
    random.seed(SEED)
    records = []
    base_date = datetime(2026, 10, 1, 8, 0)
    ticket_num = 1000

    # --- STORY 1: Block B, Floor 3 Electrical False-Fix (60 tickets) ---
    story1_texts = [
        "Power tripped again in room, fan and lights dead",
        "Electricity keeps going out in Block B third floor",
        "MCB tripped while using laptop charger, no power",
        "Sudden power cut in corridor and room sockets",
        "Lights flickered and entire floor lost power again",
    ]
    for _ in range(60):
        ticket_num += 1
        ts = base_date + timedelta(days=random.randint(0, 55), hours=random.randint(8, 22))
        res_mins = random.randint(3, 9)  # Suspiciously fast temporary patch
        records.append({
            "ticket_id": f"HST-{ticket_num}",
            "student_hash": anonymize_student_id(f"STU{random.randint(100, 500)}"),
            "timestamp": ts.strftime("%Y-%m-%d %H:%M"),
            "block": "Block B",
            "floor": 3,
            "room": f"30{random.randint(1, 9)}",
            "category": "Electrical",
            "complaint_text": random.choice(story1_texts),
            "assigned_staff": "Electrician_2",
            "resolution_mins": res_mins,
            "resolution_note": "Reset MCB switch",
            "reopened_within_14d": 1 if random.random() < 0.85 else 0,
        })

    # --- STORY 2: Block A Nightly Wi-Fi Drops (60 tickets) ---
    story2_texts = [
        "Wi-Fi completely dead after 9 PM, cannot attend online class",
        "Internet speed dropped to zero at night in Block A",
        "Router blinking red near corridor, Wi-Fi disconnecting every minute",
        "Cannot connect to hostel Wi-Fi during night hours",
        "Severe packet loss and slow Wi-Fi every evening",
    ]
    for _ in range(60):
        ticket_num += 1
        ts = base_date + timedelta(days=random.randint(0, 55), hours=random.randint(21, 23))
        res_mins = random.randint(5, 15)
        records.append({
            "ticket_id": f"HST-{ticket_num}",
            "student_hash": anonymize_student_id(f"STU{random.randint(100, 500)}"),
            "timestamp": ts.strftime("%Y-%m-%d %H:%M"),
            "block": "Block A",
            "floor": random.choice([1, 2]),
            "room": f"{random.choice([1, 2])}0{random.randint(1, 9)}",
            "category": "Wi-Fi",
            "complaint_text": random.choice(story2_texts),
            "assigned_staff": "IT_Tech_1",
            "resolution_mins": res_mins,
            "resolution_note": "Restarted access point router",
            "reopened_within_14d": 1 if random.random() < 0.78 else 0,
        })

    # --- STORY 3: Block C Overhead Tank Contamination (60 tickets) ---
    story3_texts = [
        "Tap water smells weird and foul in Block C washroom",
        "Muddy brownish water coming from bathroom tap",
        "Stomach ache after drinking water from Block C floor cooler",
        "Yellowish dirty water in sink, unusable for brushing",
        "Bad odor and tiny particles in drinking water dispenser",
    ]
    for _ in range(60):
        ticket_num += 1
        ts = base_date + timedelta(days=random.randint(0, 55), hours=random.randint(6, 20))
        res_mins = random.randint(10, 25)
        records.append({
            "ticket_id": f"HST-{ticket_num}",
            "student_hash": anonymize_student_id(f"STU{random.randint(100, 500)}"),
            "timestamp": ts.strftime("%Y-%m-%d %H:%M"),
            "block": "Block C",
            "floor": random.choice([1, 2, 3]),
            "room": f"{random.choice([1, 2, 3])}0{random.randint(1, 9)}",
            "category": "Plumbing",
            "complaint_text": random.choice(story3_texts),
            "assigned_staff": "Plumber_1",
            "resolution_mins": res_mins,
            "resolution_note": "Flushed tap line briefly",
            "reopened_within_14d": 1 if random.random() < 0.82 else 0,
        })

    # --- NORMAL RESOLVED TICKETS (420 tickets) ---
    normal_templates = [
        ("Electrical", "Tube light flickering in room", "Replaced tube light and starter", "Electrician_1"),
        ("Plumbing", "Leaking tap in washroom sink", "Replaced rubber washer and tightened valve", "Plumber_2"),
        ("Carpentry", "Study chair leg is loose", "Tightened screws and reinforced joint", "Carpenter_1"),
        ("Mess", "Food was served cold at dinner", "Adjusted warmer temperature with mess supervisor", "Mess_Manager"),
        ("Housekeeping", "Corridor dustbin overflowing", "Cleaned corridor and scheduled extra pickup", "Housekeeping_1"),
        ("Wi-Fi", "LAN port not working in room", "Crimped new RJ45 connector and tested speed", "IT_Tech_2"),
    ]
    for _ in range(NUM_NORMAL_TICKETS):
        ticket_num += 1
        cat, text, note, staff = random.choice(normal_templates)
        block = random.choice(["Block A", "Block B", "Block C"])
        floor = random.choice([1, 2, 3])
        ts = base_date + timedelta(days=random.randint(0, 55), hours=random.randint(7, 21))
        records.append({
            "ticket_id": f"HST-{ticket_num}",
            "student_hash": anonymize_student_id(f"STU{random.randint(100, 500)}"),
            "timestamp": ts.strftime("%Y-%m-%d %H:%M"),
            "block": block,
            "floor": floor,
            "room": f"{floor}0{random.randint(1, 9)}",
            "category": cat,
            "complaint_text": text,
            "assigned_staff": staff,
            "resolution_mins": random.randint(35, 180),
            "resolution_note": note,
            "reopened_within_14d": 1 if random.random() < 0.08 else 0,
        })

    df = pd.DataFrame(records).sort_values("timestamp").reset_index(drop=True)
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Generated {len(df)} tickets successfully at {OUTPUT_PATH}")
    return df
if __name__ == "__main__":
    generate_dataset()
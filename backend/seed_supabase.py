import os, random, uuid
from datetime import datetime, timedelta
from dotenv import load_dotenv
load_dotenv(".env", override=True)

from supabase import create_client
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_SERVICE_KEY")
supabase = create_client(url, key)

DISTRICTS = ["Bengaluru South","Bengaluru North","Bengaluru East","Bengaluru West","Mysuru","Hubli","Mangalore","Belagavi","Tumakuru","Dharwad"]
CRIME_TYPES = ["Theft","Chain Snatching","Robbery","Vehicle Theft","Cybercrime","Assault","Burglary","Fraud","Murder","Kidnapping"]
STATUSES = ["Open","Investigating","Closed","Chargesheeted"]
OFFICERS = ["KSP001","KSP002","KSP003"]
PRIORITIES = ["High","Medium","Low"]

COORDS = {
    "Bengaluru South": (12.9279, 77.6271),
    "Bengaluru North": (13.0358, 77.5970),
    "Bengaluru East":  (12.9784, 77.6408),
    "Bengaluru West":  (13.0000, 77.5800),
    "Mysuru":          (12.2958, 76.6394),
    "Hubli":           (15.3647, 75.1240),
    "Mangalore":       (12.9141, 74.8560),
    "Belagavi":        (15.8497, 74.4977),
    "Tumakuru":        (13.3379, 77.1173),
    "Dharwad":         (15.4589, 75.0078),
}

print("🌱 Seeding 500 cases...")
cases = []
base_date = datetime(2024, 1, 1)

for i in range(1, 501):
    district = random.choice(DISTRICTS)
    lat, lng = COORDS[district]
    crime = random.choice(CRIME_TYPES)
    days_ago = random.randint(0, 365)
    filed_date = (base_date + timedelta(days=days_ago)).strftime("%Y-%m-%d")
    dist_code = district[:3].upper().replace(" ", "")

    cases.append({
        "case_id": f"KSP/{dist_code}/2024/{4000+i}",
        "crime_type": crime,
        "district": district,
        "area": f"{district} Area {random.randint(1,8)}",
        "date_filed": filed_date,
        "status": random.choice(STATUSES),
        "priority": random.choice(PRIORITIES),
        "officer_assigned": random.choice(OFFICERS),
        "victims": random.randint(1, 4),
        "accused": random.randint(1, 5),
        "description": f"{crime} reported in {district}. Under investigation by assigned officer.",
        "latitude": lat + random.uniform(-0.05, 0.05),
        "longitude": lng + random.uniform(-0.05, 0.05),
    })

# Insert in batches of 50
for i in range(0, len(cases), 50):
    batch = cases[i:i+50]
    result = supabase.table("cases").insert(batch).execute()
    print(f"✅ Inserted cases {i+1}-{min(i+50, 500)}")

print("\n🌱 Seeding criminals...")
criminals = [
    {"criminal_id":"C001","name":"Rajesh Yadav","alias":"Raja","age":34,"area":"BTM Layout","status":"Wanted","crime_types":["Robbery","Chain Snatching"],"case_count":5},
    {"criminal_id":"C002","name":"Vikram Singh","alias":"Vikki","age":41,"area":"Jayanagar","status":"Arrested","crime_types":["Assault","Murder"],"case_count":8},
    {"criminal_id":"C003","name":"Suresh Kumar","alias":"Suri","age":28,"area":"Koramangala","status":"Under Trial","crime_types":["Theft","Burglary"],"case_count":3},
    {"criminal_id":"C004","name":"Deepak Nair","alias":"Deep","age":38,"area":"Hebbal","status":"Wanted","crime_types":["Vehicle Theft","Robbery"],"case_count":6},
    {"criminal_id":"C005","name":"Mohan Das","alias":"Monu","age":25,"area":"Electronic City","status":"Released","crime_types":["Fraud"],"case_count":1},
    {"criminal_id":"C006","name":"Ravi Shankar","alias":"Ravi","age":32,"area":"Mysuru","status":"Wanted","crime_types":["Chain Snatching","Theft"],"case_count":4},
    {"criminal_id":"C007","name":"Abdul Karim","alias":"AK","age":45,"area":"Mangalore","status":"Arrested","crime_types":["Drug Trafficking","Robbery"],"case_count":7},
    {"criminal_id":"C008","name":"Pradeep Gowda","alias":"PG","age":29,"area":"Hubli","status":"Under Trial","crime_types":["Vehicle Theft"],"case_count":2},
    {"criminal_id":"C009","name":"Sanjay Patil","alias":"Sanju","age":36,"area":"Belagavi","status":"Wanted","crime_types":["Assault","Kidnapping"],"case_count":5},
    {"criminal_id":"C010","name":"Krishna Naik","alias":"Krish","age":31,"area":"Tumakuru","status":"Released","crime_types":["Fraud","Cybercrime"],"case_count":3},
]

result = supabase.table("criminals").insert(criminals).execute()
print(f"✅ Inserted {len(criminals)} criminals")

# Verify
cases_count = supabase.table("cases").select("id", count="exact").execute()
criminals_count = supabase.table("criminals").select("id", count="exact").execute()
print(f"\n🎉 Database ready!")
print(f"   Cases: {cases_count.count}")
print(f"   Criminals: {criminals_count.count}")

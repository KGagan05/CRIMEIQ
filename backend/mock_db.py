import random

DISTRICTS = ["Bengaluru South", "Bengaluru North", "Bengaluru East", "Bengaluru West", "Mysuru", "Hubli", "Mangalore", "Belagavi", "Tumakuru", "Dharwad"]
CRIME_TYPES = ["Theft", "Chain Snatching", "Robbery", "Vehicle Theft", "Cybercrime", "Assault", "Burglary", "Fraud", "Murder", "Kidnapping"]
STATUSES = ["Open", "Investigating", "Closed", "Chargesheeted"]
OFFICERS = ["Inspector Sharma", "SI Ravi Kumar", "Inspector Patil", "SI Deepa Nair", "Inspector Mohan"]

def generate_cases(n=100):
    cases = []
    for i in range(1, n+1):
        district = random.choice(DISTRICTS)
        crime = random.choice(CRIME_TYPES)
        cases.append({
            "id": f"KSP/{district[:3].upper()}/2024/{4000+i}",
            "crime_type": crime,
            "district": district,
            "area": f"{district} Area {random.randint(1,5)}",
            "date": f"{random.randint(1,28):02d}/{random.randint(1,12):02d}/2024",
            "status": random.choice(STATUSES),
            "officer": random.choice(OFFICERS),
            "victims": random.randint(1, 3),
            "accused": random.randint(1, 4),
            "description": f"{crime} case reported in {district}. Under investigation.",
            "priority": random.choice(["High", "Medium", "Low"]),
        })
    return cases

MOCK_CASES = generate_cases(100)
MOCK_CRIMINALS = [
    {"id":"C001","name":"Rajesh Yadav","alias":"Raja","age":34,"cases":5,"area":"BTM Layout","status":"Wanted","crimes":["Robbery","Chain Snatching"]},
    {"id":"C002","name":"Vikram Singh","alias":"Vikki","age":41,"cases":8,"area":"Jayanagar","status":"Arrested","crimes":["Assault","Murder"]},
    {"id":"C003","name":"Suresh Kumar","alias":"Suri","age":28,"cases":3,"area":"Koramangala","status":"Under Trial","crimes":["Theft","Burglary"]},
    {"id":"C004","name":"Deepak Nair","alias":"Deep","age":38,"cases":6,"area":"Hebbal","status":"Wanted","crimes":["Vehicle Theft","Robbery"]},
    {"id":"C005","name":"Mohan Das","alias":"Monu","age":25,"cases":1,"area":"Electronic City","status":"Released","crimes":["Fraud"]},
]

# Extra Mysuru cases for fallback
MOCK_CASES += [
    {"case_id":"KSP/MYS/2024/6001","crime_type":"Theft","district":"Mysuru","area":"Mysuru Area 1","date_filed":"2024-01-05","status":"Open","priority":"High","officer_assigned":"KSP001","victims":2,"accused":3,"description":"Theft at Mysuru market"},
    {"case_id":"KSP/MYS/2024/6002","crime_type":"Robbery","district":"Mysuru","area":"Mysuru Area 2","date_filed":"2024-01-12","status":"Investigating","priority":"High","officer_assigned":"KSP002","victims":1,"accused":2,"description":"Armed robbery Mysuru"},
    {"case_id":"KSP/MYS/2024/6003","crime_type":"Vehicle Theft","district":"Mysuru","area":"Mysuru Area 3","date_filed":"2024-01-18","status":"Closed","priority":"Medium","officer_assigned":"KSP003","victims":1,"accused":1,"description":"Bike theft Mysuru"},
    {"case_id":"KSP/MYS/2024/6004","crime_type":"Theft","district":"Mysuru","area":"Mysuru Area 4","date_filed":"2024-02-03","status":"Chargesheeted","priority":"High","officer_assigned":"KSP001","victims":2,"accused":3,"description":"Theft case Mysuru south"},
    {"case_id":"KSP/MYS/2024/6005","crime_type":"Chain Snatching","district":"Mysuru","area":"Mysuru Area 5","date_filed":"2024-02-14","status":"Open","priority":"High","officer_assigned":"KSP002","victims":1,"accused":2,"description":"Chain snatching Mysuru"},
    {"case_id":"KSP/MYS/2024/6006","crime_type":"Fraud","district":"Mysuru","area":"Mysuru Area 1","date_filed":"2024-03-05","status":"Investigating","priority":"Medium","officer_assigned":"KSP003","victims":3,"accused":1,"description":"Bank fraud Mysuru"},
    {"case_id":"KSP/MYS/2024/6007","crime_type":"Assault","district":"Mysuru","area":"Mysuru Area 3","date_filed":"2024-03-20","status":"Open","priority":"High","officer_assigned":"KSP001","victims":1,"accused":2,"description":"Assault case Mysuru"},
    {"case_id":"KSP/MYS/2024/6008","crime_type":"Cybercrime","district":"Mysuru","area":"Mysuru Area 2","date_filed":"2024-04-10","status":"Investigating","priority":"High","officer_assigned":"KSP002","victims":4,"accused":1,"description":"Online fraud Mysuru"},
]

# Additional Mysuru cases
MOCK_CASES += [
    {"case_id":"KSP/MYS/2024/7001","crime_type":"Theft","district":"Mysuru","area":"Mysuru Area 1","date_filed":"2024-01-05","status":"Open","priority":"High","officer_assigned":"KSP001","victims":2,"accused":3,"description":"Theft at Mysuru market area"},
    {"case_id":"KSP/MYS/2024/7002","crime_type":"Robbery","district":"Mysuru","area":"Mysuru Area 2","date_filed":"2024-02-10","status":"Investigating","priority":"High","officer_assigned":"KSP002","victims":1,"accused":2,"description":"Armed robbery Mysuru north"},
    {"case_id":"KSP/MYS/2024/7003","crime_type":"Theft","district":"Mysuru","area":"Mysuru Area 3","date_filed":"2024-03-15","status":"Closed","priority":"Medium","officer_assigned":"KSP003","victims":1,"accused":1,"description":"Bike theft Mysuru south"},
    {"case_id":"KSP/MYS/2024/7004","crime_type":"Theft","district":"Mysuru","area":"Mysuru Area 4","date_filed":"2024-04-01","status":"Chargesheeted","priority":"High","officer_assigned":"KSP001","victims":2,"accused":3,"description":"Theft case Mysuru east"},
    {"case_id":"KSP/MYS/2024/7005","crime_type":"Chain Snatching","district":"Mysuru","area":"Mysuru Area 5","date_filed":"2024-04-14","status":"Open","priority":"High","officer_assigned":"KSP002","victims":1,"accused":2,"description":"Chain snatching Mysuru west"},
    {"case_id":"KSP/MYS/2024/7006","crime_type":"Cybercrime","district":"Mysuru","area":"Mysuru Area 1","date_filed":"2024-05-01","status":"Investigating","priority":"Medium","officer_assigned":"KSP003","victims":3,"accused":1,"description":"Online fraud Mysuru"},
    {"case_id":"KSP/MYS/2024/7007","crime_type":"Assault","district":"Mysuru","area":"Mysuru Area 2","date_filed":"2024-05-10","status":"Open","priority":"High","officer_assigned":"KSP001","victims":1,"accused":2,"description":"Assault case Mysuru"},
    {"case_id":"KSP/MYS/2024/7008","crime_type":"Vehicle Theft","district":"Mysuru","area":"Mysuru Area 3","date_filed":"2024-05-20","status":"Closed","priority":"Low","officer_assigned":"KSP002","victims":1,"accused":1,"description":"Vehicle theft Mysuru"},
    {"case_id":"KSP/MYS/2024/7009","crime_type":"Fraud","district":"Mysuru","area":"Mysuru Area 4","date_filed":"2024-06-01","status":"Investigating","priority":"Medium","officer_assigned":"KSP003","victims":4,"accused":2,"description":"Bank fraud Mysuru"},
    {"case_id":"KSP/MYS/2024/7010","crime_type":"Murder","district":"Mysuru","area":"Mysuru Area 5","date_filed":"2024-06-10","status":"Investigating","priority":"High","officer_assigned":"KSP001","victims":1,"accused":2,"description":"Murder case Mysuru"},
]

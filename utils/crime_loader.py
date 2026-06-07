from models.db import get_db

# Realistic Pune crime dataset (~140 points) for route risk simulation

crime_data = [

# ---------------- CENTRAL PUNE ----------------

("Swargate",18.5018,73.8636,"Theft",3,"night"),
("Shivajinagar",18.5308,73.8475,"Snatching",2,"day"),
("Deccan",18.5167,73.8413,"Harassment",3,"night"),
("Camp",18.5135,73.8780,"Robbery",4,"night"),
("Dandekar Bridge",18.5042,73.8541,"Snatching",3,"night"),
("Parvati",18.5027,73.8553,"Robbery",4,"night"),
("Market Yard",18.4892,73.8782,"Theft",2,"day"),
("Tilak Road",18.5128,73.8580,"Snatching",3,"night"),
("Sadashiv Peth",18.5098,73.8487,"Harassment",2,"day"),
("Narayan Peth",18.5155,73.8515,"Theft",2,"day"),
("Rasta Peth",18.5161,73.8715,"Robbery",4,"night"),
("Kasba Peth",18.5196,73.8577,"Snatching",3,"night"),
("Shaniwar Wada",18.5195,73.8553,"Harassment",2,"day"),
("JM Road",18.5204,73.8446,"Theft",2,"day"),
("FC Road",18.5214,73.8410,"Snatching",3,"night"),

# ---------------- SOUTH PUNE ----------------

("Katraj",18.4575,73.8671,"Assault",4,"night"),
("Bibwewadi",18.4693,73.8765,"Theft",2,"day"),
("Kondhwa",18.4579,73.8897,"Robbery",4,"night"),
("Wanowrie",18.4865,73.8958,"Harassment",3,"night"),
("Narhe",18.4474,73.8245,"Snatching",3,"night"),
("Dhankawadi",18.4635,73.8586,"Robbery",4,"night"),
("Ambegaon",18.4691,73.8361,"Snatching",3,"night"),
("Upper Indira Nagar",18.4728,73.8609,"Theft",2,"day"),
("Padmavati",18.4972,73.8667,"Snatching",3,"night"),
("Gultekdi",18.4930,73.8737,"Harassment",2,"night"),
("Sahakar Nagar",18.4825,73.8531,"Robbery",4,"night"),
("Satara Road",18.4832,73.8656,"Snatching",3,"night"),
("Taljai",18.4804,73.8535,"Assault",4,"night"),
("Sinhagad Road",18.4990,73.8440,"Snatching",3,"night"),
("Vadgaon Budruk",18.4859,73.8325,"Harassment",2,"day"),

# ---------------- WEST PUNE ----------------

("Kothrud",18.5074,73.8077,"Theft",2,"day"),
("Karve Nagar",18.4897,73.8203,"Snatching",3,"night"),
("Warje",18.4919,73.7888,"Robbery",4,"night"),
("Bavdhan",18.5122,73.7749,"Snatching",3,"night"),
("Baner",18.5590,73.7868,"Burglary",3,"night"),
("Balewadi",18.5732,73.7666,"Assault",4,"night"),
("Pashan",18.5415,73.8037,"Theft",2,"day"),
("Aundh",18.5587,73.8070,"Snatching",3,"night"),
("University Circle",18.5530,73.8250,"Harassment",2,"day"),
("Senapati Bapat Road",18.5330,73.8290,"Theft",2,"day"),
("Model Colony",18.5284,73.8380,"Snatching",3,"night"),
("Prabhat Road",18.5158,73.8357,"Harassment",2,"night"),
("Erandwane",18.5047,73.8400,"Theft",2,"day"),
("Law College Road",18.5111,73.8365,"Snatching",3,"night"),

# ---------------- EAST / IT BELT ----------------

("Viman Nagar",18.5679,73.9143,"Theft",2,"day"),
("Kharadi",18.5536,73.9475,"Robbery",4,"night"),
("Magarpatta",18.5236,73.9346,"Snatching",3,"night"),
("Hadapsar",18.5089,73.9259,"Robbery",5,"night"),
("Mundhwa",18.5312,73.9472,"Snatching",3,"night"),
("Kalyani Nagar",18.5525,73.9015,"Harassment",2,"night"),
("Yerwada",18.5521,73.8777,"Robbery",4,"night"),
("Lohegaon",18.5940,73.9250,"Snatching",3,"night"),
("Dhanori",18.5886,73.8962,"Theft",2,"day"),
("Wagholi",18.5793,73.9700,"Robbery",4,"night"),
("Chandan Nagar",18.5560,73.9277,"Snatching",3,"night"),
("BT Kawade Road",18.5248,73.9080,"Harassment",2,"night"),

# ---------------- PCMC REGION ----------------

("Pimpri",18.6298,73.7997,"Theft",2,"day"),
("Chinchwad",18.6411,73.7995,"Assault",3,"night"),
("Wakad",18.5986,73.7640,"Robbery",4,"night"),
("Hinjewadi",18.5913,73.7389,"Burglary",3,"night"),
("Pimple Saudagar",18.5980,73.8009,"Snatching",3,"night"),
("Pimple Gurav",18.5876,73.8172,"Theft",2,"day"),
("Bhosari",18.6292,73.8478,"Robbery",4,"night"),
("Akurdi",18.6482,73.7768,"Snatching",3,"night"),
("Nigdi",18.6513,73.7680,"Harassment",2,"night"),
("Talegaon",18.7355,73.6755,"Burglary",3,"night"),

# -------- RANDOM HIGH-RISK CLUSTERS (for route variation) --------

("Bridge Area",18.5070,73.8580,"Snatching",3,"night"),
("Bus Stand",18.5050,73.8610,"Robbery",4,"night"),
("Dark Lane",18.5035,73.8570,"Harassment",3,"night"),
("Market Road",18.4990,73.8650,"Theft",2,"day"),
("Railway Crossing",18.5115,73.8750,"Snatching",3,"night"),
("Industrial Area",18.5480,73.9100,"Robbery",4,"night"),
("Service Road",18.5400,73.8950,"Snatching",3,"night"),
("Bus Depot",18.5025,73.8690,"Harassment",2,"night"),
("Parking Zone",18.5200,73.8420,"Theft",2,"day"),
("Underpass",18.4975,73.8450,"Robbery",4,"night")
]

def load_crime_data():
    db = get_db()
    count = db.execute("SELECT COUNT(*) FROM crimes").fetchone()[0]

    if count == 0:
        for c in crime_data:
            db.execute(
                """
                INSERT INTO crimes
                (area, latitude, longitude, crime_type, severity, time)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                c
            )
        db.commit()

    db.close()

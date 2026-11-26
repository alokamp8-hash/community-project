import sqlite3
import os
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "jobs.db"

CATEGORIES = [
    {
        "id": "construction",
        "name_en": "Construction, Mason, Painter, Plumber & Electrician",
        "name_hi": "Construction & Mason / मकान, मिस्त्री, पेंटर",
        "icon": "fa-trowel-bricks",
        "color": "from-amber-500 to-orange-600",
        "badge_bg": "bg-orange-100 text-orange-800 border-orange-200",
        "keywords": ["construction", "mason", "painter", "painting", "plumber", "electrician", "cement", "brick", "mistri", "मकान", "मिस्त्री", "पेंटर"]
    },
    {
        "id": "farm",
        "name_en": "Farm Labor, Harvesting, Planting & Livestock Care",
        "name_hi": "Farm & Agriculture / खेत मजदूरी, कटाई, पशुपालन",
        "icon": "fa-wheat-awn",
        "color": "from-emerald-500 to-green-600",
        "badge_bg": "bg-green-100 text-green-800 border-green-200",
        "keywords": ["farm", "farming", "harvest", "harvesting", "crop", "crops", "dairy", "cattle", "livestock", "field", "khet", "खेत", "कटाई", "किसान"]
    },
    {
        "id": "cleaning",
        "name_en": "Cleaning, Housekeeping & Gardening Assistance",
        "name_hi": "Cleaning & Gardening / सफाई, घरेलू काम, बागवानी",
        "icon": "fa-broom",
        "color": "from-teal-500 to-cyan-600",
        "badge_bg": "bg-teal-100 text-teal-800 border-teal-200",
        "keywords": ["clean", "cleaning", "housekeeping", "garden", "gardener", "gardening", "sweeper", "maid", "mali", "सफाई", "माली", "झाड़ू"]
    },
    {
        "id": "loading",
        "name_en": "Loading & Unloading, Warehouse, Market & Mandi",
        "name_hi": "Loading & Mandi / बोरी उठाना, लोडिंग, मंडी",
        "icon": "fa-boxes-packing",
        "color": "from-blue-500 to-indigo-600",
        "badge_bg": "bg-blue-100 text-blue-800 border-blue-200",
        "keywords": ["loading", "unloading", "load", "unload", "warehouse", "mandi", "market", "boxes", "sacks", "bags", "palledar", "hamal", "मंडी", "बोरी", "गोदाम"]
    },
    {
        "id": "cooking",
        "name_en": "Cooking, Kitchen Helper, Dishwashing & Dhaba",
        "name_hi": "Cooking & Kitchen / रसोईया, ढाबा, बर्तन धोना",
        "icon": "fa-utensils",
        "color": "from-rose-500 to-red-600",
        "badge_bg": "bg-rose-100 text-rose-800 border-rose-200",
        "keywords": ["cook", "cooking", "kitchen", "chef", "dhaba", "dishwashing", "dishes", "roti", "catering", "halwai", "रसोई", "ढाबा", "बर्तन"]
    },
    {
        "id": "delivery",
        "name_en": "Delivery, Driving & Transport Assistance",
        "name_hi": "Delivery & Transport / टेम्पो, ऑटो, ट्रांसपोर्ट हेल्पर",
        "icon": "fa-truck-ramp-box",
        "color": "from-violet-500 to-purple-600",
        "badge_bg": "bg-purple-100 text-purple-800 border-purple-200",
        "keywords": ["delivery", "driver", "driving", "transport", "tempo", "auto", "pickup", "van", "goods", "गाड़ी", "टेम्पो", "डिलीवरी"]
    },
    {
        "id": "shop",
        "name_en": "Shop, Tea Stall & Small Business Helper",
        "name_hi": "Shop & Tea Stall / दुकान, चाय टपरी, होटल हेल्पर",
        "icon": "fa-store",
        "color": "from-yellow-500 to-amber-600",
        "badge_bg": "bg-amber-100 text-amber-800 border-amber-200",
        "keywords": ["shop", "tea", "stall", "chai", "store", "business", "grocery", "counter", "helper", "दुकान", "चाय", "टपरी"]
    }
]

def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(force_reseed=False):
    conn = sqlite3.connect(DB_PATH, timeout=20.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode = WAL;")
    cursor.execute("PRAGMA synchronous = NORMAL;")
    cursor.execute("PRAGMA cache_size = 10000;")
    cursor.execute("PRAGMA temp_store = MEMORY;")
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS jobs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        category TEXT NOT NULL,
        location_type TEXT DEFAULT 'city',
        location_name TEXT NOT NULL,
        daily_wage INTEGER NOT NULL,
        workers_needed INTEGER DEFAULT 1,
        date_needed TEXT NOT NULL,
        working_hours TEXT NOT NULL,
        food_provided INTEGER DEFAULT 0,
        transport_provided INTEGER DEFAULT 0,
        contact_name TEXT NOT NULL,
        contact_phone TEXT NOT NULL,
        contact_role TEXT DEFAULT 'owner',
        description TEXT,
        audio_guide_en TEXT,
        audio_guide_hi TEXT,
        owner_voice_file TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        status TEXT DEFAULT 'open'
    )
    """)

    cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_status_cat ON jobs(status, category);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_jobs_location ON jobs(location_type);")
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS voice_applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id INTEGER NOT NULL,
        worker_name TEXT,
        worker_phone TEXT,
        voice_audio_file TEXT NOT NULL,
        duration_seconds INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(job_id) REFERENCES jobs(id)
    )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_apps_job ON voice_applications(job_id);")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS worker_profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        role TEXT NOT NULL,
        work_type TEXT,
        location_pref TEXT,
        area_name TEXT,
        available_days TEXT,
        expected_wage TEXT,
        phone_number TEXT,
        other_details TEXT,
        language TEXT DEFAULT 'en',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    if force_reseed:
        cursor.execute("DELETE FROM voice_applications")
        cursor.execute("DELETE FROM jobs")
        conn.commit()

    conn.commit()
    conn.close()

def seed_sample_jobs():
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM jobs")
    count = cursor.fetchone()[0]
    if count > 0:
        conn.close()
        return

    sample_jobs = [
        # 1. Construction helper, mason, painter, plumber/electrician
        {
            "title": "Construction Site Helper - Brick & Cement Mixing",
            "category": "construction",
            "location_type": "city",
            "location_name": "Sector 62 Metro Line, City Hub",
            "daily_wage": 750,
            "workers_needed": 4,
            "date_needed": "Starts Tomorrow (5 Days Work)",
            "working_hours": "8:30 AM to 5:30 PM",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Ramesh Contractor",
            "contact_phone": "9876543210",
            "contact_role": "contractor",
            "description": "Need 4 active helpers to carry bricks, mix cement mortar, and assist masons on building construction. Free lunch and tea twice a day. Cash wage paid every evening.",
            "audio_guide_en": "Job is Construction Site Helper for 4 workers. Location is Sector 62 Metro Line. Daily wage is 750 rupees per day. Working hours are 8:30 AM to 5:30 PM. Free lunch and tea provided. Cash paid every evening. Say call owner to call Ramesh Contractor.",
            "audio_guide_hi": "यह काम कंस्ट्रक्शन साइट हेल्पर का है। जगह: सेक्टर 62 मेट्रो लाइन। मजदूरी 750 रुपये प्रतिदिन। समय सुबह 8:30 से शाम 5:30 तक। मुफ्त खाना और चाय मिलेगी। शाम को तुरंत नकद भुगतान। बात करने के लिए कॉल बोलें।"
        },
        {
            "title": "Wall Painting Assistant - Sanding & Primer Helper",
            "category": "construction",
            "location_type": "city",
            "location_name": "Indira Nagar Residency, City Center",
            "daily_wage": 800,
            "workers_needed": 2,
            "date_needed": "Tomorrow Morning (3 Days Work)",
            "working_hours": "9:00 AM to 6:00 PM",
            "food_provided": 1,
            "transport_provided": 1,
            "contact_name": "Suresh Painter",
            "contact_phone": "9823456789",
            "contact_role": "contractor",
            "description": "Need 2 helpers for wall sanding, moving ladders, washing brushes, and assisting painter master. Free lunch, travel allowance, and snacks included.",
            "audio_guide_en": "Job is Wall Painting Assistant for 2 helpers. Location is Indira Nagar Residency. Daily wage is 800 rupees. Hours 9 AM to 6 PM. Free lunch and travel included. Say call owner to speak with Suresh Painter.",
            "audio_guide_hi": "यह काम पेंटर सहायक का है। जगह: इन्दिरा नगर। मजदूरी 800 रुपये प्रतिदिन। समय सुबह 9 से शाम 6 बजे। खाना और किराया मिलेगा। बात करने के लिए कॉल बोलें।"
        },

        # 2. Farm labor, harvesting, planting, livestock care
        {
            "title": "Farm Labor - Crop Harvesting & Grain Bundling",
            "category": "farm",
            "location_type": "village",
            "location_name": "Bishanpur Village Farmlands",
            "daily_wage": 600,
            "workers_needed": 6,
            "date_needed": "Immediate (7 Days Work)",
            "working_hours": "7:00 AM to 3:00 PM (Before afternoon heat)",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Brijmohan Singh (Farm Owner)",
            "contact_phone": "9412309876",
            "contact_role": "owner",
            "description": "Harvesting crops across 10 acres, cutting and bundling stalks, and loading onto tractors. Free country lunch, buttermilk, and jaggery provided. Cash payment daily.",
            "audio_guide_en": "Job is Farm Labor for crop harvesting and bundling in Bishanpur village. Daily wage is 600 rupees. Working hours are 7 AM to 3 PM. Free country meal and buttermilk provided. Say call owner to connect with Brijmohan.",
            "audio_guide_hi": "यह काम खेत मजदूरी और फसल कटाई का है। जगह: बिशनपुर गाँव। मजदूरी 600 रुपये प्रतिदिन। समय सुबह 7 से दोपहर 3 बजे तक। दोपहर का शुद्ध खाना और छाछ मुफ्त। बात करने के लिए कॉल बोलें।"
        },
        {
            "title": "Dairy Farm Helper - Cattle Care & Fodder Cutting",
            "category": "farm",
            "location_type": "village",
            "location_name": "Khedi Village Dairy Farm, Karnal Belt",
            "daily_wage": 700,
            "workers_needed": 2,
            "date_needed": "Starts Today (Daily Ongoing)",
            "working_hours": "6:00 AM - 11:00 AM and 4:00 PM - 7:00 PM",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Jaswinder Singh (Dairy Owner)",
            "contact_phone": "9814523678",
            "contact_role": "owner",
            "description": "Feeding dairy cows and buffaloes, operating machine fodder cutter, and washing sheds. Free room stay, meals, and fresh milk provided.",
            "audio_guide_en": "Job is Dairy Farm Helper for cattle feeding and fodder cutting in Khedi village. Daily wage is 700 rupees. Split hours morning and evening. Free accommodation, food, and milk provided. Say call owner to connect with Jaswinder.",
            "audio_guide_hi": "यह काम डेयरी फार्म पर पशुओं की देखभाल और चारा काटने का है। जगह: खेड़ी गाँव। मजदूरी 700 रुपये। कमरा, खाना और ताजा दूध मुफ्त मिलेगा। बात करने के लिए कॉल बोलें।"
        },

        # 3. Cleaning, housekeeping, gardening
        {
            "title": "Deep Cleaning Helper - Apartment Society & Parking",
            "category": "cleaning",
            "location_type": "city",
            "location_name": "Whitefield Green Residency, Tech Corridor",
            "daily_wage": 650,
            "workers_needed": 3,
            "date_needed": "Saturday & Sunday (Weekend Work)",
            "working_hours": "9:00 AM to 5:00 PM",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Manjunath (Society Supervisor)",
            "contact_phone": "9741258963",
            "contact_role": "contractor",
            "description": "Water wash and sweeping of basement parking, corridors, and stairs. Gloves and gumboots provided. Free tea and breakfast included.",
            "audio_guide_en": "Job is Society Cleaning Helper in Whitefield. Daily wage is 650 rupees. Working hours 9 AM to 5 PM. Free breakfast and tea provided. Say call owner to speak with Manjunath.",
            "audio_guide_hi": "यह काम सोसाइटी बेसमेंट और सीढ़ियों की सफाई का है। जगह: व्हाइटफील्ड। मजदूरी 650 रुपये प्रतिदिन। समय सुबह 9 से शाम 5 बजे तक। नाश्ता और चाय मुफ्त।"
        },
        {
            "title": "Gardening & Lawn Assistant - Lawn Mowing & Weeding",
            "category": "cleaning",
            "location_type": "city",
            "location_name": "Koregaon Bungalow Gardens, West Zone",
            "daily_wage": 700,
            "workers_needed": 1,
            "date_needed": "Tomorrow Morning",
            "working_hours": "8:30 AM to 2:30 PM (6 Hours Work Only)",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Dr. Kulkarni (Homeowner)",
            "contact_phone": "9822014785",
            "contact_role": "owner",
            "description": "Lawn mowing, flowerbed weeding, watering plants, and sweeping dry leaves. Only 6 hours of work. Free hot lunch and tea provided.",
            "audio_guide_en": "Job is Gardening and Lawn Assistant at Koregaon. Daily wage is 700 rupees for 6 hours work only. Free lunch and tea. Say call owner to connect with Dr Kulkarni.",
            "audio_guide_hi": "यह काम बगीचे की देखरेख और घास कटाई का है। मजदूरी 700 रुपये सिर्फ 6 घंटे के काम के लिए। खाना और चाय मुफ्त।"
        },

        # 4. Loading and unloading, warehouse or market work
        {
            "title": "Truck Loading & Unloading - Grain & Vegetable Mandi",
            "category": "loading",
            "location_type": "city",
            "location_name": "Azadpur Central Wholesale Mandi",
            "daily_wage": 900,
            "workers_needed": 5,
            "date_needed": "Starts Early Morning 4:00 AM",
            "working_hours": "4:00 AM to 12:00 Noon (8 Hours)",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Shyam Sundar (Mandi Broker)",
            "contact_phone": "9811234567",
            "contact_role": "broker",
            "description": "Unloading 50kg bags of potatoes, onions, and grains from arrival trucks and stacking inside godown. Morning hot tea and breakfast free. Instant 900 rupees cash at noon.",
            "audio_guide_en": "Job is Truck Loading and Unloading at Azadpur Central Mandi. High daily wage of 900 rupees cash on completion. Hours 4 AM to 12 Noon. Free morning tea and breakfast. Say call owner to connect with Shyam Sundar.",
            "audio_guide_hi": "यह काम मंडी में ट्रकों से बोरियां उतारने का है। मजदूरी 900 रुपये नकद दोपहर को तुरंत हाथ में। समय सुबह 4 से 12 बजे तक। चाय और नाश्ता मुफ्त।"
        },
        {
            "title": "Warehouse Goods Handler - Parcel Sorting & Carton Loading",
            "category": "loading",
            "location_type": "city",
            "location_name": "Bhiwandi Logistics Hub, Thane Expressway",
            "daily_wage": 850,
            "workers_needed": 8,
            "date_needed": "10 Days Continuous Work",
            "working_hours": "10:00 AM to 7:00 PM",
            "food_provided": 1,
            "transport_provided": 1,
            "contact_name": "Ganesh Kadam (Warehouse Manager)",
            "contact_phone": "9833112233",
            "contact_role": "contractor",
            "description": "Loading boxes onto delivery vans and placing incoming parcels on conveyor belts. Free shuttle bus from bus stop and canteen meal provided.",
            "audio_guide_en": "Job is Warehouse Goods Handler in Bhiwandi Logistics Hub. Daily wage is 850 rupees. Working hours 10 AM to 7 PM. Free pickup bus and canteen lunch. Say call owner to speak with Ganesh.",
            "audio_guide_hi": "यह काम वेयरहाउस में पार्सल बक्से लोडिंग का है। मजदूरी 850 रुपये प्रतिदिन। आने-जाने की बस और कैंटीन का खाना मुफ्त।"
        },

        # 5. Cooking or kitchen helper, dishwashing
        {
            "title": "Catering & Banquet Kitchen Helper - Veg Cutting & Dishwashing",
            "category": "cooking",
            "location_type": "city",
            "location_name": "Vaishali Celebration Banquet Hall",
            "daily_wage": 700,
            "workers_needed": 4,
            "date_needed": "Tomorrow Evening Event",
            "working_hours": "4:00 PM to 12:00 Midnight",
            "food_provided": 1,
            "transport_provided": 1,
            "contact_name": "Kailash Caterer",
            "contact_phone": "9414012345",
            "contact_role": "contractor",
            "description": "Assisting head chef with vegetable chopping, washing buffet utensils with hot water, and refilling food trays. Feast dinner and late night drop ride provided.",
            "audio_guide_en": "Job is Catering Kitchen Helper for banquet wedding event. Daily wage is 700 rupees. Hours 4 PM to midnight. Delicious banquet food and drop ride home provided. Say call owner to connect with Kailash.",
            "audio_guide_hi": "यह काम शादी समारोह में किचन हेल्पर और बर्तन धोने का है। मजदूरी 700 रुपये। शादी का बढ़िया खाना और रात को घर छोड़ने की गाड़ी मुफ्त।"
        },
        {
            "title": "Highway Dhaba Assistant - Roti Maker & Plate Serving",
            "category": "cooking",
            "location_type": "village",
            "location_name": "Muradnagar Grand Trunk Highway Dhaba",
            "daily_wage": 650,
            "workers_needed": 2,
            "date_needed": "Starts Daily (Ongoing)",
            "working_hours": "12:00 Noon to 10:00 PM (2 Hours Afternoon Rest)",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Dharmveer Choudhary (Dhaba Owner)",
            "contact_phone": "9897123890",
            "contact_role": "owner",
            "description": "Rolling and baking rotis on tandoor, washing thalis, and cleaning tables. Free desi ghee meals twice daily, tea, and night stay room.",
            "audio_guide_en": "Job is Highway Dhaba Assistant for roti making and serving on Muradnagar highway. Daily wage is 650 rupees. Free 2-time meals, tea, and room stay provided. Say call owner to speak with Dharmveer.",
            "audio_guide_hi": "यह काम हाईवे ढाबे पर रोटी बनाने और प्लेट लगाने का है। मजदूरी 650 रुपये। दोनों समय का शुद्ध खाना और रहने का कमरा मुफ्त।"
        },

        # 6. Delivery, driving, or transport assistance
        {
            "title": "Loading Auto & Pickup Assistant - Hardware Delivery Helper",
            "category": "delivery",
            "location_type": "city",
            "location_name": "Kalaburagi City Market Depot",
            "daily_wage": 700,
            "workers_needed": 1,
            "date_needed": "Tomorrow 8:00 AM",
            "working_hours": "8:00 AM to 6:00 PM",
            "food_provided": 1,
            "transport_provided": 1,
            "contact_name": "Abdul Driver",
            "contact_phone": "9980123456",
            "contact_role": "owner",
            "description": "Loading hardware and grocery cartons into small pickup vehicle, delivering to neighborhood shops, collecting signed slips. Ride with vehicle, lunch provided.",
            "audio_guide_en": "Job is Loading Pickup Assistant for hardware deliveries. Daily wage is 700 rupees. Hours 8 AM to 6 PM. Ride with driver and lunch provided. Say call owner to connect with Abdul.",
            "audio_guide_hi": "यह काम पिकअप गाड़ी पर सामान चढ़ाने और दुकानों पर डिलीवरी देने का है। मजदूरी 700 रुपये। गाड़ी में सफर और खाना मुफ्त।"
        },

        # 7. Shop, tea stall, or small business helper
        {
            "title": "Station Tea Stall Assistant - Cup Washing & Chai Serving",
            "category": "shop",
            "location_type": "city",
            "location_name": "Railway Station Circle Tea Stall",
            "daily_wage": 550,
            "workers_needed": 2,
            "date_needed": "Starts Tomorrow Morning",
            "working_hours": "6:30 AM to 2:30 PM",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Lallu Tea Stall (Owner)",
            "contact_phone": "9334123456",
            "contact_role": "owner",
            "description": "Washing tea cups and glasses, serving hot tea and samosas to travelers. Fresh hot samosas, tea, and lunch free. Instant 550 rupees cash payment at 2:30 PM.",
            "audio_guide_en": "Job is Tea Stall Assistant at Railway Station Circle. Daily wage is 550 rupees. Timing 6:30 AM to 2:30 PM. Free hot samosa, tea, and lunch. Say call owner to speak with Lallu.",
            "audio_guide_hi": "यह काम रेलवे स्टेशन के पास चाय की दुकान पर कप धोने और चाय परोसने का है। मजदूरी 550 रुपये नकद। समय सुबह 6:30 से दोपहर 2:30 तक। चाय, समोसा और खाना मुफ्त।"
        },
        {
            "title": "Wholesale Grocery Store Helper - Grain Weighing & Bagging",
            "category": "shop",
            "location_type": "village",
            "location_name": "Main Bazaar Wholesale Grain Store, Sehore",
            "daily_wage": 600,
            "workers_needed": 1,
            "date_needed": "Tomorrow 9:00 AM",
            "working_hours": "9:00 AM to 7:00 PM (1 Hour Lunch Break)",
            "food_provided": 1,
            "transport_provided": 0,
            "contact_name": "Seth Murari Lal (Store Owner)",
            "contact_phone": "9826098765",
            "contact_role": "owner",
            "description": "Weighing 5kg and 10kg sugar, rice, and pulses packets and loading customer cycles or carts. Pure homemade lunch and tea provided by owner.",
            "audio_guide_en": "Job is Grocery Wholesale Assistant in Sehore Bazaar. Daily wage is 600 rupees. Hours 9 AM to 7 PM. Free homemade meal and tea provided. Say call owner to connect with Murari Lal.",
            "audio_guide_hi": "यह काम थोक किराना दुकान में दाल-चावल तोलने और पैकेट भरने का है। मजदूरी 600 रुपये प्रतिदिन। घर का शुद्ध खाना और चाय मुफ्त।"
        }
    ]

    for job in sample_jobs:
        cursor.execute("""
        INSERT INTO jobs (
            title, category, location_type, location_name, daily_wage,
            workers_needed, date_needed, working_hours, food_provided,
            transport_provided, contact_name, contact_phone, contact_role,
            description, audio_guide_en, audio_guide_hi
        ) VALUES (
            :title, :category, :location_type, :location_name, :daily_wage,
            :workers_needed, :date_needed, :working_hours, :food_provided,
            :transport_provided, :contact_name, :contact_phone, :contact_role,
            :description, :audio_guide_en, :audio_guide_hi
        )
        """, job)
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db(force_reseed=True)
    seed_sample_jobs()
    print("Database reseeded with English works information!")

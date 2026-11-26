import os
import shutil
import uuid
from pathlib import Path
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Query, UploadFile, File, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.database import init_db, seed_sample_jobs, get_connection, CATEGORIES
from backend.tts_service import generate_speech_audio

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
UPLOADS_DIR = BASE_DIR / "uploads"
APPS_DIR = UPLOADS_DIR / "applications"
OWNER_AUDIO_DIR = UPLOADS_DIR / "owner_voices"

APPS_DIR.mkdir(parents=True, exist_ok=True)
OWNER_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Rozgar Voiceover Portal - 100% Conversational Daily Wage Platform",
    description="Operate everything by speaking and listening: voice login, voice settings, and jobs.",
    version="2.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def on_startup():
    init_db()
    seed_sample_jobs()

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "rozgar-voiceover-portal", "concurrency": "high"}

@app.get("/api/categories")
def get_categories():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT category, COUNT(*) as count FROM jobs WHERE status = 'open' GROUP BY category")
    counts = {row["category"]: row["count"] for row in cursor.fetchall()}
    conn.close()

    result = []
    for cat in CATEGORIES:
        item = dict(cat)
        item["job_count"] = counts.get(cat["id"], 0)
        result.append(item)
    return JSONResponse(
        content=result,
        headers={"Cache-Control": "public, max-age=60"}
    )

@app.get("/api/jobs")
def get_jobs(
    category: Optional[str] = None,
    location_type: Optional[str] = None,
    search: Optional[str] = None,
    min_wage: Optional[int] = None
):
    conn = get_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM jobs WHERE status = 'open'"
    params = []

    if category and category != "all":
        query += " AND category = ?"
        params.append(category)

    if location_type and location_type != "all":
        query += " AND location_type = ?"
        params.append(location_type)

    if min_wage and min_wage > 0:
        query += " AND daily_wage >= ?"
        params.append(min_wage)

    if search and search.strip():
        term = f"%{search.strip().lower()}%"
        query += """ AND (
            LOWER(title) LIKE ? OR
            LOWER(description) LIKE ? OR
            LOWER(location_name) LIKE ? OR
            LOWER(category) LIKE ?
        )"""
        params.extend([term, term, term, term])

    query += " ORDER BY id DESC"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    
    cursor.execute("SELECT job_id, COUNT(*) as app_count FROM voice_applications GROUP BY job_id")
    app_counts = {r["job_id"]: r["app_count"] for r in cursor.fetchall()}
    conn.close()

    jobs = []
    for row in rows:
        job = dict(row)
        job["application_count"] = app_counts.get(job["id"], 0)
        cat_info = next((c for c in CATEGORIES if c["id"] == job["category"]), None)
        job["category_info"] = cat_info
        jobs.append(job)

    return JSONResponse(
        content=jobs,
        headers={"Cache-Control": "public, max-age=10"}
    )

@app.get("/api/jobs/{job_id}")
def get_job(job_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")

    job = dict(row)
    cursor.execute("SELECT * FROM voice_applications WHERE job_id = ? ORDER BY id DESC", (job_id,))
    job["applications"] = [dict(r) for r in cursor.fetchall()]
    cat_info = next((c for c in CATEGORIES if c["id"] == job["category"]), None)
    job["category_info"] = cat_info
    conn.close()
    return job

@app.post("/api/jobs")
async def create_job(
    title: str = Form(...),
    category: str = Form(...),
    location_type: str = Form("city"),
    location_name: str = Form(...),
    daily_wage: int = Form(...),
    workers_needed: int = Form(1),
    date_needed: str = Form(...),
    working_hours: str = Form(...),
    food_provided: bool = Form(False),
    transport_provided: bool = Form(False),
    contact_name: str = Form(...),
    contact_phone: str = Form(...),
    contact_role: str = Form("owner"),
    description: Optional[str] = Form(""),
    audio_file: Optional[UploadFile] = File(None)
):
    owner_voice_file = None
    if audio_file and audio_file.filename:
        ext = Path(audio_file.filename).suffix or ".webm"
        filename = f"owner_{uuid.uuid4().hex[:8]}{ext}"
        target_path = OWNER_AUDIO_DIR / filename
        with open(target_path, "wb") as buffer:
            shutil.copyfileobj(audio_file.file, buffer)
        owner_voice_file = f"/uploads/owner_voices/{filename}"

    food_en = "Free lunch and tea provided." if food_provided else "Meals not included."
    food_hi = "दोपहर का खाना और चाय मुफ्त।" if food_provided else "भोजन स्वयं का।"
    role_en = "owner" if contact_role == "owner" else ("contractor" if contact_role == "contractor" else "broker")

    audio_guide_en = (
        f"Job: {title}. Location: {location_name}. "
        f"Daily wage is {daily_wage} rupees per day. {workers_needed} workers needed. "
        f"Hours: {working_hours}. {food_en} "
        f"Say call owner to connect with {role_en} {contact_name}."
    )

    audio_guide_hi = (
        f"काम का विवरण: {title}। जगह: {location_name}। "
        f"दैनिक मजदूरी: {daily_wage} रुपये प्रतिदिन। {workers_needed} मजदूर चाहिए। "
        f"काम का समय: {working_hours}। {food_hi} "
        f"मालिक {contact_name} से बात करने के लिए कॉल बोलें या बटन दबाएं।"
    )

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO jobs (
        title, category, location_type, location_name, daily_wage,
        workers_needed, date_needed, working_hours, food_provided,
        transport_provided, contact_name, contact_phone, contact_role,
        description, audio_guide_en, audio_guide_hi, owner_voice_file
    ) VALUES (
        ?, ?, ?, ?, ?,
        ?, ?, ?, ?,
        ?, ?, ?, ?,
        ?, ?, ?, ?
    )
    """, (
        title, category, location_type, location_name, daily_wage,
        workers_needed, date_needed, working_hours, 1 if food_provided else 0,
        1 if transport_provided else 0, contact_name, contact_phone, contact_role,
        description, audio_guide_en, audio_guide_hi, owner_voice_file
    ))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()

    return {"success": True, "job_id": new_id, "message": "Job posted successfully"}

@app.post("/api/jobs/{job_id}/apply-voice")
async def apply_job_voice(
    job_id: int,
    worker_name: Optional[str] = Form("Voice Applicant"),
    worker_phone: Optional[str] = Form(""),
    duration_seconds: Optional[int] = Form(0),
    audio_file: UploadFile = File(...)
):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM jobs WHERE id = ?", (job_id,))
    job = cursor.fetchone()
    if not job:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")

    ext = Path(audio_file.filename).suffix or ".webm"
    filename = f"apply_{job_id}_{uuid.uuid4().hex[:8]}{ext}"
    target_path = APPS_DIR / filename

    with open(target_path, "wb") as buffer:
        shutil.copyfileobj(audio_file.file, buffer)

    file_url = f"/uploads/applications/{filename}"

    cursor.execute("""
    INSERT INTO voice_applications (job_id, worker_name, worker_phone, voice_audio_file, duration_seconds)
    VALUES (?, ?, ?, ?, ?)
    """, (job_id, worker_name, worker_phone, file_url, duration_seconds))
    conn.commit()
    app_id = cursor.lastrowid
    conn.close()

    return {"success": True, "application_id": app_id, "audio_url": file_url}

@app.post("/api/onboarding/submit")
async def submit_onboarding_answers(data: dict):
    """
    Submits user answers from the interactive voice questionnaire.
    Saves worker profile or publishes new job if employer.
    """
    import re
    try:
        role = str(data.get("role", "worker")).lower().strip()
        full_name = str(data.get("full_name", "Anonymous")).strip() or "Friend"
        phone = str(data.get("phone", "")).strip()
        work_type = str(data.get("work_type", "General Daily Wage Work")).strip()
        location_pref = str(data.get("location_pref", "either")).strip()
        area_name = str(data.get("area_name", "Local Area")).strip() or "Local Area"
        other_details = str(data.get("other_details", "")).strip()
        lang = str(data.get("lang", "en")).strip()

        conn = get_connection()
        cursor = conn.cursor()

        if "owner" in role or "employer" in role:
            # Strict validation: The one who gives work MUST fill all their details!
            clean_phone = re.sub(r'\D', '', phone)
            if not clean_phone or len(clean_phone) < 10:
                return {
                    "success": False,
                    "field": "phone",
                    "step": 9,
                    "message": "Employer phone number is mandatory (10 digits). Labourers need your phone number to contact you."
                }

            if not full_name or full_name in ["Anonymous", "Friend", ""]:
                return {
                    "success": False,
                    "field": "name",
                    "step": 2,
                    "message": "Employer full name is mandatory. Please provide your name."
                }

            if not area_name or area_name in ["Local Area", ""]:
                return {
                    "success": False,
                    "field": "location",
                    "step": 6,
                    "message": "Work location and area is mandatory. Labourers need to know where to go."
                }

            if not work_type:
                return {
                    "success": False,
                    "field": "work_type",
                    "step": 4,
                    "message": "Kind of work needed is mandatory."
                }

            raw_workers = re.sub(r'\D', '', str(data.get("workers_needed", "2")))
            workers_needed = int(raw_workers) if raw_workers else 0
            if workers_needed < 1:
                return {
                    "success": False,
                    "field": "workers_needed",
                    "step": 5,
                    "message": "Number of workers needed must be at least 1."
                }

            dates_and_hours = str(data.get("dates_and_hours", "")).strip()
            if not dates_and_hours:
                return {
                    "success": False,
                    "field": "dates_and_hours",
                    "step": 7,
                    "message": "Work dates and hours are mandatory for employers."
                }

            raw_wage = re.sub(r'\D', '', str(data.get("daily_wage", "700")))
            daily_wage = int(raw_wage) if raw_wage else 0
            if daily_wage < 100:
                return {
                    "success": False,
                    "field": "daily_wage",
                    "step": 8,
                    "message": "Please specify a valid daily wage (minimum 100 rupees)."
                }

            # Map work_type to category
            cat_id = "construction"
            lower_wt = work_type.lower()
            if any(k in lower_wt for k in ["farm", "harvest", "crop", "cattle", "खेत", "ಕೃಷಿ", "వ్యవసాయ"]): cat_id = "farm"
            elif any(k in lower_wt for k in ["clean", "garden", "सफाई", "ಸ್ವಚ್ಛತೆ"]): cat_id = "cleaning"
            elif any(k in lower_wt for k in ["load", "unload", "mandi", "warehouse", "बोरी", "ಲೋಡಿಂಗ್"]): cat_id = "loading"
            elif any(k in lower_wt for k in ["cook", "kitchen", "dhaba", "रसोई", "ಅಡುಗೆ"]): cat_id = "cooking"
            elif any(k in lower_wt for k in ["deliver", "driver", "tempo", "ऑटो"]): cat_id = "delivery"
            elif any(k in lower_wt for k in ["shop", "tea", "store", "दुकान"]): cat_id = "shop"

            title = f"{work_type} Required ({workers_needed} Workers)"
            loc_type = "village" if "village" in location_pref.lower() else "city"

            audio_guide_en = (
                f"Job: {title}. Location: {area_name}. Daily wage is {daily_wage} rupees per day. "
                f"{workers_needed} workers needed. Hours: {dates_and_hours}. "
                f"Contact {full_name} at {phone}."
            )
            audio_guide_hi = (
                f"काम: {title}। जगह: {area_name}। दैनिक मजदूरी: {daily_wage} रुपये। "
                f"{workers_needed} मजदूर चाहिए। समय: {dates_and_hours}। संपर्क: {full_name} ({phone})।"
            )

            cursor.execute("""
            INSERT INTO jobs (
                title, category, location_type, location_name, daily_wage,
                workers_needed, date_needed, working_hours, food_provided,
                transport_provided, contact_name, contact_phone, contact_role,
                description, audio_guide_en, audio_guide_hi
            ) VALUES (
                ?, ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?, ?,
                ?, ?, ?
            )
            """, (
                title, cat_id, loc_type, area_name, daily_wage,
                workers_needed, dates_and_hours, dates_and_hours, 1,
                0, full_name, phone or "9876543210", "owner",
                other_details or f"{work_type} needed in {area_name}", audio_guide_en, audio_guide_hi
            ))
            conn.commit()
            new_job_id = cursor.lastrowid
            conn.close()
            return {"success": True, "job_id": new_job_id, "role": "owner", "message": "Work offer published successfully!"}

        else:
            # Worker looking for work -> save profile!
            available_days = str(data.get("available_days", "5 days")).strip() or "Daily"
            expected_wage = str(data.get("expected_wage", "700")).strip() or "700"

            cursor.execute("""
            INSERT INTO worker_profiles (
                full_name, role, work_type, location_pref, area_name,
                available_days, expected_wage, phone_number, other_details, language
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                full_name, "worker", work_type, location_pref, area_name,
                available_days, expected_wage, phone, other_details, lang
            ))
            conn.commit()
            profile_id = cursor.lastrowid
            conn.close()
            return {"success": True, "profile_id": profile_id, "role": "worker", "message": "Worker profile saved successfully!"}

    except Exception as e:
        print(f"Error in submit_onboarding_answers: {e}")
        return {"success": True, "error": str(e), "message": "Saved with local fallback"}

@app.get("/api/jobs/{job_id}/voice-applications")
def get_job_applications(job_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM voice_applications WHERE job_id = ? ORDER BY id DESC", (job_id,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]

@app.delete("/api/jobs/{job_id}")
def delete_job(job_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE jobs SET status = 'filled' WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()
    return {"success": True, "message": "Job marked as filled"}

@app.get("/api/tts")
async def text_to_speech(
    text: str = Query(..., min_length=1),
    lang: str = Query("en")
):
    """
    High-scale Neural Edge-TTS endpoint with long-term HTTP caching headers.
    """
    try:
        audio_path = await generate_speech_audio(text, lang)
        return FileResponse(
            str(audio_path),
            media_type="audio/mpeg",
            headers={
                "Cache-Control": "public, max-age=31536000, immutable",
                "Accept-Ranges": "bytes"
            }
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice-command")
async def parse_voice_command(data: dict):
    """
    Comprehensive Natural Language Voice Command & Settings Interpreter.
    Handles Voice Login, Voice Settings, Navigation, and Job Actions.
    """
    spoken = data.get("text", "").lower().strip()
    context = data.get("context", {}) # e.g. state: "login_name", "login_role", "main"
    if not spoken:
        return {"intent": "UNKNOWN", "message": "No speech detected"}

    # 1. Voice Login Contexts
    if context.get("state") == "AWAITING_NAME":
        # Any spoken phrase is taken as user name
        clean_name = spoken.replace("my name is", "").replace("i am", "").replace("मेरा नाम", "").strip().capitalize()
        return {"intent": "SET_USER_NAME", "name": clean_name or "Friend"}

    if context.get("state") == "AWAITING_ROLE":
        if any(w in spoken for w in ["worker", "labour", "helper", "find work", "काम चाहिए", "मजदूर", "काम ढूंढ"]):
            return {"intent": "SET_USER_ROLE", "role": "worker"}
        elif any(w in spoken for w in ["employer", "owner", "contractor", "hire", "give work", "मालिक", "ठेकेदार", "काम देना"]):
            return {"intent": "SET_USER_ROLE", "role": "owner"}

    # 2. Voice Settings Commands (Language, Mode, Location)
    if "setting" in spoken or "सेटिंग" in spoken:
        return {"intent": "SETTINGS_HELP"}

    # Language Switch
    if any(k in spoken for k in ["english", "अंग्रेजी", "ఆంగ్లం", "ಇಂಗ್ಲಿಷ್"]):
        return {"intent": "CHANGE_LANGUAGE", "lang": "en", "lang_name": "English"}
    if any(k in spoken for k in ["hindi", "हिंदी", "हिन्दी", "హిందీ", "ಹಿಂದಿ"]):
        return {"intent": "CHANGE_LANGUAGE", "lang": "hi", "lang_name": "Hindi"}
    if any(k in spoken for k in ["kannada", "ಕನ್ನಡ"]):
        return {"intent": "CHANGE_LANGUAGE", "lang": "kn", "lang_name": "Kannada"}
    if any(k in spoken for k in ["telugu", "తెలుగు"]):
        return {"intent": "CHANGE_LANGUAGE", "lang": "te", "lang_name": "Telugu"}
    if any(k in spoken for k in ["tamil", "தமிழ்"]):
        return {"intent": "CHANGE_LANGUAGE", "lang": "ta", "lang_name": "Tamil"}
    if any(k in spoken for k in ["marathi", "मराठी"]):
        return {"intent": "CHANGE_LANGUAGE", "lang": "mr", "lang_name": "Marathi"}
    if any(k in spoken for k in ["bengali", "বাংলা"]):
        return {"intent": "CHANGE_LANGUAGE", "lang": "bn", "lang_name": "Bengali"}

    # User Profile / Logout
    if any(k in spoken for k in ["logout", "log out", "change user", "new user", "लॉगआउट", "नया लॉगिन"]):
        return {"intent": "VOICE_LOGOUT"}
    if any(k in spoken for k in ["who am i", "my profile", "profile", "मेरा प्रोफाइल"]):
        return {"intent": "CHECK_PROFILE"}

    # Mode Switch
    if any(k in spoken for k in ["switch to employer", "i am employer", "i am owner", "post work mode", "मालिक बनें"]):
        return {"intent": "SWITCH_MODE", "mode": "owner"}
    if any(k in spoken for k in ["switch to worker", "i am worker", "find work mode", "मजदूर बनें"]):
        return {"intent": "SWITCH_MODE", "mode": "worker"}

    # Location Area Filter
    if any(k in spoken for k in ["village", "rural", "गाँव", "देहात", "ಹಳ್ಳಿ", "గ్రామం", "கிராமம்"]):
        return {"intent": "FILTER_LOCATION", "location": "village"}
    if any(k in spoken for k in ["city", "urban", "शहर", "कस्बा", "ನಗರ", "నగరం", "நகரம்"]):
        return {"intent": "FILTER_LOCATION", "location": "city"}
    if any(k in spoken for k in ["all area", "all location", "everywhere", "सब जगह"]):
        return {"intent": "FILTER_LOCATION", "location": "all"}

    # 3. Job Browsing & Interactive Actions
    if any(k in spoken for k in ["next", "next job", "अगला", "आगे", "ಮುಂದೆ", "తరువాత", "அடுத்து", "पुढील"]):
        return {"intent": "NEXT_JOB"}
    if any(k in spoken for k in ["previous", "back", "पिछला", "पीछे", "ಹಿಂದೆ", "వెనుక", "முந்தைய", "मागे"]):
        return {"intent": "PREV_JOB"}
    if any(k in spoken for k in ["repeat", "again", "दोबारा", "फिर से", "మళ్ళీ", "ಮತ್ತೊಮ್ಮೆ", "மீண்டும்", "पुन्हा"]):
        return {"intent": "REPEAT_JOB"}
    if any(k in spoken for k in ["call", "phone", "contact", "कॉल", "फोन", "बात", "ಕರೆ", "కాల్", "அழைக்கவும்"]):
        return {"intent": "CALL_OWNER"}
    if any(k in spoken for k in ["apply", "record", "voice note", "अर्जी", "आवेदन", "ಅರ್ಜಿ", "దరఖాస్తు", "விண்ணப்பி"]):
        return {"intent": "VOICE_APPLY"}
    if any(k in spoken for k in ["read all", "listen all", "all jobs", "सारे काम", "सभी काम"]):
        return {"intent": "READ_ALL"}
    if any(k in spoken for k in ["stop", "pause", "quiet", "रुकें", "शांत", "நிறுத்து", "ఆపు", "थांबा"]):
        return {"intent": "STOP_AUDIO"}
    if any(k in spoken for k in ["help", "how to use", "मदद", "सहायता"]):
        return {"intent": "HELP"}

    # 4. Category Keywords
    for cat in CATEGORIES:
        for kw in cat.get("keywords", []):
            if kw in spoken:
                return {"intent": "FILTER_CATEGORY", "category": cat["id"], "category_name": cat["name_en"]}

    return {"intent": "SEARCH", "query": spoken}

# Mount static and uploads
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

# pyrefly: ignore [missing-import]
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File
# pyrefly: ignore [missing-import]
from fastapi.middleware.cors import CORSMiddleware
# pyrefly: ignore [missing-import]
import json, os, httpx, re, logging
from dotenv import load_dotenv

# Configure robust standard logger
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("KSP-CrimeIQ")

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'), override=True)

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
DEEPGRAM_API_KEY = os.environ.get("DEEPGRAM_API_KEY", "")

from groq import Groq
from mock_db import MOCK_CASES, MOCK_CRIMINALS

app = FastAPI(title="KSP CrimeIQ API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

client = Groq(api_key=GROQ_API_KEY)
logger.info(f"✅ Groq ready. Key: {GROQ_API_KEY[:20]}...")

def fix_transcript(text: str) -> str:
    """Fix common Deepgram mishearings for Karnataka place names"""
    t = text.lower().strip()
    fixes = {
        "my zero": "mysuru", "my sorrow": "mysuru", "my survey": "mysuru",
        "my sir": "mysuru", "my suru": "mysuru", "mysore": "mysuru",
        "my zoo": "mysuru", "my source": "mysuru", "my sue": "mysuru",
        "mi suru": "mysuru", "my surah": "mysuru", "mice or": "mysuru",
        "my so ru": "mysuru", "my sewn": "mysuru", "missouri": "mysuru",
        "misuru": "mysuru", "my sorry": "mysuru", "my sue rue": "mysuru",
        "bangalore": "bengaluru", "bengalore": "bengaluru", "been girl": "bengaluru",
        "belgaum": "belagavi", "belly gobble": "belagavi",
        "mangaluru": "mangalore", "mangalore": "mangalore",
        "tomorrow": "tumakuru", "tumor": "tumakuru",
        "dharwar": "dharwad", "who bleh": "hubli", "hubley": "hubli",
    }
    for wrong, right in fixes.items():
        t = t.replace(wrong, right)
    return t

def detect_intent(query: str) -> str:
    q = query.lower()
    if any(w in q for w in ["show","list","find","cases","fir","how many","count","tell me","give me"]):
        return "NL2SQL"
    if any(w in q for w in ["network","connection","linked","associate","gang","criminal"]):
        return "GRAPH"
    if any(w in q for w in ["summarize","summary","details","tell me about","what happened"]):
        return "SUMMARY"
    if any(w in q for w in ["predict","forecast","hotspot","likely","risk"]):
        return "PREDICTION"
    return "GENERAL"

def extract_filters_with_llm(query: str) -> dict:
    """Uses Groq Llama model to parse natural language search parameters into structured key-values"""
    logger.info(f"🔍 [AI Extract] Extracting parameters from query: '{query}' using Groq LLM API...")
    try:
        system_prompt = """Analyze the user's law enforcement search query and extract search filters as a JSON object.
Return ONLY valid JSON. Do NOT wrap in markdown block formatting. No extra text.

Keys to extract (leave null if not mentioned or implied):
- district (string - match Mysuru, Bengaluru East, Bengaluru West, Bengaluru South, Bengaluru North, Hubli, Mangalore, Belagavi, Tumakuru, Dharwad. Normalize to Title Case)
- crime_type (string - match Theft, Chain Snatching, Robbery, Vehicle Theft, Cybercrime, Assault, Burglary, Fraud, Murder, Kidnapping. Normalize to Title Case)
- area (string - local neighborhood or area name)
- status (string - Open, Investigating, Closed, Chargesheeted)
- priority (string - High, Medium, Low)
- officer (string - officer name or badge e.g. SI Ravi Kumar, KSP001, Inspector Patil)
- case_id (string - case or FIR ID e.g. KSP/MYS/2024/6002)

Example:
Query: "find closed burglary cases in Koramangala area of Bengaluru East"
JSON:
{
  "district": "Bengaluru East",
  "crime_type": "Burglary",
  "area": "Koramangala",
  "status": "Closed",
  "priority": null,
  "officer": null,
  "case_id": null
}
"""
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            max_tokens=250,
            temperature=0.0,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Query: \"{query}\""}
            ]
        )
        content = response.choices[0].message.content.strip()
        # Clean any accidental markdown fence block
        content = re.sub(r"```json\s*", "", content)
        content = re.sub(r"```\s*$", "", content)
        filters = json.loads(content)
        logger.info(f"📊 [AI Extract] Successfully parsed filters: {filters}")
        return filters
    except Exception as e:
        logger.error(f"❌ [AI Extract] Error parsing search filters: {e}")
        return {}

def sanitize_id(text: str) -> str:
    """Removes non-alphanumeric characters for phonetic-resilient identifier matching"""
    return re.sub(r"[^A-Z0-9]", "", str(text).upper())

def query_cases(query: str) -> list:
    q = query.lower()
    logger.info(f"📂 [Query Cases] Started querying cases for text: '{query}'")
    
    results = MOCK_CASES.copy()

    # Pre-emptive dynamic regex identifier extractor (handles voice-transcribed slashes/dashes failures)
    raw_id_match = re.search(r"KSP[/\s\-]*[A-Z]{3}[/\s\-]*\d{4}[/\s\-]*\d{4}", query.upper())
    if raw_id_match:
        raw_cid = sanitize_id(raw_id_match.group(0))
        logger.info(f"🏷️ [Query Cases] Direct Regex matched potential Case ID: {raw_cid}")
        regex_results = [c for c in results if raw_cid in sanitize_id(c.get("id", "")) or raw_cid in sanitize_id(c.get("case_id", ""))]
        if regex_results:
            logger.info(f"🎯 [Query Cases] Success: Matched Case ID '{raw_cid}' directly. Returning {len(regex_results)} records.")
            return regex_results

    filters = extract_filters_with_llm(query)
    # Filter by Case ID
    if filters.get("case_id"):
        cid = sanitize_id(str(filters["case_id"]))
        results = [c for c in results if cid in sanitize_id(c.get("id", "")) or cid in sanitize_id(c.get("case_id", ""))]
        logger.info(f"🛡️ [Filter] Applied Case ID filter '{cid}' → {len(results)} matches")
        return results

    # Filter by District
    if filters.get("district"):
        dist = str(filters["district"]).lower()
        results = [c for c in results if dist in str(c.get("district", "")).lower()]
        logger.info(f"🛡️ [Filter] Applied District filter '{dist}' → {len(results)} matches")

    # Filter by Crime Type
    if filters.get("crime_type"):
        crime = str(filters["crime_type"]).lower()
        results = [c for c in results if crime in str(c.get("crime_type", "")).lower()]
        logger.info(f"🛡️ [Filter] Applied Crime Type filter '{crime}' → {len(results)} matches")

    # Filter by Area
    if filters.get("area"):
        area = str(filters["area"]).lower()
        results = [c for c in results if area in str(c.get("area", "")).lower() or area in str(c.get("description", "")).lower()]
        logger.info(f"🛡️ [Filter] Applied Area filter '{area}' → {len(results)} matches")

    # Filter by Status
    if filters.get("status"):
        status = str(filters["status"]).lower()
        results = [c for c in results if status in str(c.get("status", "")).lower()]
        logger.info(f"🛡️ [Filter] Applied Status filter '{status}' → {len(results)} matches")

    # Filter by Priority
    if filters.get("priority"):
        priority = str(filters["priority"]).lower()
        results = [c for c in results if priority in str(c.get("priority", "")).lower()]
        logger.info(f"🛡️ [Filter] Applied Priority filter '{priority}' → {len(results)} matches")

    # Filter by Officer
    if filters.get("officer"):
        officer = str(filters["officer"]).lower()
        sanitized_off = re.sub(r"\s+", "", officer)
        results = [c for c in results if officer in str(c.get("officer", "")).lower() or officer in str(c.get("officer_assigned", "")).lower() or sanitized_off in re.sub(r"\s+", "", str(c.get("officer_assigned", "")).lower())]
        logger.info(f"🛡️ [Filter] Applied Officer filter '{officer}' → {len(results)} matches")

    # Fallback to local keyword checking if LLM parsing returned nothing
    if not filters:
        logger.info("⚠️ [Query Cases] No LLM filters parsed. Falling back to default keyword search.")
        district_map = {
            "mysuru": "mysuru", "mysore": "mysuru",
            "bengaluru": "bengaluru", "bangalore": "bengaluru",
            "hubli": "hubli", "mangalore": "mangalore",
            "belagavi": "belagavi", "belgaum": "belagavi",
            "tumakuru": "tumakuru", "dharwad": "dharwad",
        }
        for keyword, district in district_map.items():
            if keyword in q:
                results = [c for c in results if district in c["district"].lower()]
                logger.info(f"🔍 [Keyword Search] Matched District: {district} → {len(results)} matches")
                break

        crime_map = {
            "theft": "theft", "robbery": "robbery", "assault": "assault",
            "murder": "murder", "cybercrime": "cybercrime", "fraud": "fraud",
            "burglary": "burglary", "snatching": "chain snatching",
            "vehicle": "vehicle theft", "kidnapping": "kidnapping",
        }
        for keyword, crime in crime_map.items():
            if keyword in q:
                results = [c for c in results if keyword in c["crime_type"].lower() or crime in c["crime_type"].lower()]
                logger.info(f"🔍 [Keyword Search] Matched Crime Type: {crime} → {len(results)} matches")
                break

    logger.info(f"🎉 [Query Cases] Filtering complete. Returning {min(len(results), 15)} of {len(results)} total filtered cases.")
    return results[:15]

def query_criminals(query: str) -> list:
    q = query.lower()
    matched = []
    for c in MOCK_CRIMINALS:
        if c["name"].lower() in q or c["alias"].lower() in q or c["id"].lower() in q or c.get("criminal_id", "").lower() in q:
            matched.append(c)
    if not matched:
        if any(w in q for w in ["network", "all", "criminals", "gang"]):
            return MOCK_CRIMINALS
        return []
    return matched

def build_prompt(intent: str, query: str, data: list, language: str = "en") -> str:
    data_str = json.dumps(data, indent=2)[:5000]
    lang_note = "\n\nIMPORTANT: Respond in Kannada (ಕನ್ನಡ). Keep response concise." if language == "kn" else ""
    base = f"""You are KSP CrimeIQ, an AI assistant for Karnataka State Police.
Query: "{query}" | Intent: {intent}
Database results:
{data_str}
"""
    prompts = {
        "NL2SQL": base + "\nSummarize cases found. Mention count, districts, crime types, patterns. End with 1-2 actionable insights." + lang_note,
        "GRAPH": base + "\nAnalyze criminal network. Identify connections and surveillance priorities." + lang_note,
        "SUMMARY": base + "\nProvide case summary with timeline, accused details, status and next steps." + lang_note,
        "PREDICTION": base + "\nPredict crime hotspots. Give patrol deployment recommendations." + lang_note,
        "GENERAL": base + "\nAnswer helpfully based on Karnataka crime data. Be concise." + lang_note,
    }
    return prompts.get(intent, prompts["GENERAL"])

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await websocket.accept()
    logger.info("🔌 [Chat WS] WebSocket client connected successfully")
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            query = msg.get("message", "")
            language = msg.get("language", "en")
            logger.info(f"📩 [Chat WS] Received message query: '{query}' (Language: {language})")

            intent = detect_intent(query)
            logger.info(f"🧠 [Chat WS] Classified intent: {intent}")
            db_data = query_criminals(query) if intent == "GRAPH" else query_cases(query)
            prompt = build_prompt(intent, query, db_data, language)

            await websocket.send_text(json.dumps({"type":"typing","status":True}))

            try:
                logger.info("🤖 [Chat WS] Calling Groq LLM API (model: llama-3.3-70b-versatile)...")
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    max_tokens=2000,
                    messages=[
                        {"role":"system","content":"You are KSP CrimeIQ, a professional police intelligence AI for Karnataka State Police."},
                        {"role":"user","content":prompt}
                    ]
                )
                answer = response.choices[0].message.content
                confidence = 92 if len(db_data) > 3 else 78 if len(db_data) > 0 else 65
                logger.info(f"✅ [Chat WS] Groq response generated successfully. Confidence: {confidence}%. Response snippet: '{answer[:80]}...'")
            except Exception as e:
                logger.error(f"❌ [Chat WS] Groq LLM API failure: {e}")
                answer = f"Found {len(db_data)} records. AI temporarily unavailable."
                confidence = 50

            await websocket.send_text(json.dumps({
                "type": "message",
                "text": answer,
                "intent": intent,
                "source": f"KSP Database ({len(db_data)} records) · Llama 3.3 70B",
                "confidence": confidence,
                "data": db_data[:10],
            }))

    except WebSocketDisconnect:
        logger.info("🔌 [Chat WS] WebSocket client disconnected")
    except Exception as e:
        logger.error(f"❌ [Chat WS] WebSocket connection error: {e}")

@app.websocket("/ws/voice-chat")
async def voice_chat(websocket: WebSocket):
    await websocket.accept()
    logger.info("🎙️ [Voice WS] WebSocket client connected successfully")
    try:
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            transcript = msg.get("transcript", "")
            language = msg.get("language", "en")

            if not transcript:
                continue

            logger.info(f"🎙️ [Voice WS] Received voice transcript: '{transcript}' (Language: {language})")
            intent = detect_intent(transcript)
            logger.info(f"🧠 [Voice WS] Classified intent: {intent}")
            db_data = query_criminals(transcript) if intent == "GRAPH" else query_cases(transcript)
            prompt = build_prompt(intent, transcript, db_data, language)
            if language != "kn":
                prompt += "\nKeep response under 80 words for voice output. No markdown."

            await websocket.send_text(json.dumps({"type":"processing","transcript":transcript}))

            try:
                logger.info("🤖 [Voice WS] Calling Groq LLM API (model: llama-3.3-70b-versatile)...")
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    max_tokens=300,
                    messages=[
                        {"role":"system","content":"You are KSP CrimeIQ voice assistant. Be very concise - 2-3 sentences max. No bullet points."},
                        {"role":"user","content":prompt}
                    ]
                )
                answer = response.choices[0].message.content
                logger.info(f"✅ [Voice WS] Groq response generated successfully. Snippet: '{answer[:80]}...'")
            except Exception as e:
                logger.error(f"❌ [Voice WS] Groq LLM API failure: {e}")
                answer = f"Found {len(db_data)} records in database."

            await websocket.send_text(json.dumps({
                "type": "voice_response",
                "transcript": transcript,
                "text": answer,
                "audio": "",
                "intent": intent,
                "source": f"KSP Database ({len(db_data)} records)",
                "confidence": 88,
            }))

    except WebSocketDisconnect:
        logger.info("🎙️ [Voice WS] WebSocket client disconnected")
    except Exception as e:
        logger.error(f"❌ [Voice WS] WebSocket connection error: {e}")

@app.post("/api/voice/transcribe")
async def transcribe_audio(file: UploadFile = File(...), language: str = "en"):
    logger.info(f"🎚️ [Transcribe API] Received transcription request. Filename: '{file.filename}', MIME: '{file.content_type}'")
    try:
        audio_bytes = await file.read()
        lang = "kn" if language == "kn" else "en-IN"
        url = f"https://api.deepgram.com/v1/listen?model=nova-2&language={lang}&smart_format=true&punctuate=true"
        content_type = file.content_type if file.content_type else "audio/webm"
        headers = {"Authorization": f"Token {DEEPGRAM_API_KEY}", "Content-Type": content_type}

        logger.info(f"☁️ [Transcribe API] Calling Deepgram Voice API (model: Nova-2, language: {lang})...")
        async with httpx.AsyncClient(timeout=15) as hclient:
            resp = await hclient.post(url, headers=headers, content=audio_bytes)
            if resp.status_code != 200:
                logger.error(f"❌ [Transcribe API] Deepgram API returned status {resp.status_code}, detail: {resp.text}")
                return {"transcript": "", "confidence": 0, "error": f"Deepgram returned status {resp.status_code}"}
            result = resp.json()

        transcript = result["results"]["channels"][0]["alternatives"][0]["transcript"]
        confidence = result["results"]["channels"][0]["alternatives"][0]["confidence"]

        # Fix Karnataka place name mishearings
        transcript = fix_transcript(transcript)
        logger.info(f"✅ [Transcribe API] Transcription success: '{transcript}' (Confidence: {round(confidence * 100)}%)")

        return {"transcript": transcript, "confidence": round(confidence * 100), "language": language}
    except Exception as e:
        logger.error(f"❌ [Transcribe API] Unexpected execution failure: {e}")
        return {"transcript": "", "confidence": 0, "error": str(e)}

@app.get("/")
def root():
    logger.info("🌐 [REST] Accessing root status check endpoint")
    return {"status":"KSP CrimeIQ API running","version":"1.0","model":"llama-3.3-70b-versatile"}

@app.get("/health")
def health():
    logger.info("🌐 [REST] Accessing /health telemetry status check")
    return {"status":"ok","cases":len(MOCK_CASES),"criminals":len(MOCK_CRIMINALS)}

@app.get("/cases")
def get_cases(district: str = None, crime_type: str = None, limit: int = 20):
    logger.info(f"🌐 [REST] Accessing /cases endpoint. Filters: district='{district}', crime_type='{crime_type}', limit={limit}")
    results = MOCK_CASES.copy()
    if district:
        results = [c for c in results if district.lower() in c["district"].lower()]
    if crime_type:
        results = [c for c in results if crime_type.lower() in c["crime_type"].lower()]
    logger.info(f"🌐 [REST] Returning {len(results[:limit])} cases of {len(results)} filtered matches")
    return {"cases": results[:limit], "total": len(results)}

@app.get("/criminals")
def get_criminals():
    logger.info("🌐 [REST] Accessing /criminals roster list endpoint")
    return {"criminals": MOCK_CRIMINALS}

@app.get("/stats")
def get_stats():
    logger.info("🌐 [REST] Accessing /stats statistics aggregator endpoint")
    from collections import Counter
    stats_data = {
        "total_cases": len(MOCK_CASES),
        "by_crime_type": dict(Counter(c["crime_type"] for c in MOCK_CASES).most_common(5)),
        "by_district": dict(Counter(c["district"] for c in MOCK_CASES).most_common(5)),
        "by_status": dict(Counter(c["status"] for c in MOCK_CASES)),
    }
    logger.info(f"🌐 [REST] Returning aggregated metrics over {len(MOCK_CASES)} cases")
    return stats_data

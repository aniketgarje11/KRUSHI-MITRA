import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from ai_assistant import ask
from disease import analyze as analyze_image
from planner import plan
from weather import get_weather

BASE = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "krushi_mitra.db"
UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
with (BASE / "crops.json").open(encoding="utf-8") as f:
    CROPS = json.load(f)
with (BASE / "crop_plans.json").open(encoding="utf-8") as f:
    CROP_PLANS = json.load(f)

@contextmanager
def db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

def init_db():
    with db() as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS farmer_profile (id INTEGER PRIMARY KEY CHECK (id = 1), profile_json TEXT NOT NULL)")
        # One-time migration of the prototype's JSON profile into SQLite.
        legacy = BASE / "farmer_data.json"
        exists = connection.execute("SELECT 1 FROM farmer_profile WHERE id=1").fetchone()
        if not exists and legacy.exists():
            try:
                old_profile = json.loads(legacy.read_text(encoding="utf-8"))
                crop_plan = CROP_PLANS.get(old_profile.get("crop"), {})
                valid_stages = [item[0] for item in crop_plan.get("stages", [])]
                if old_profile.get("crop_stage") not in valid_stages and valid_stages:
                    old_profile["crop_stage"] = valid_stages[0]
                connection.execute("INSERT INTO farmer_profile(id, profile_json) VALUES(1, ?)", (json.dumps(old_profile),))
            except (OSError, json.JSONDecodeError):
                pass

init_db()
app = FastAPI(title="KRUSHI MITRA API", version="5.0.0")
origins = list(dict.fromkeys(
    [x.strip() for x in os.getenv("CORS_ORIGINS", "").split(",") if x.strip()]
    + [
        "https://krushi-mitra1.netlify.app",
        "http://localhost:5500",
        "http://127.0.0.1:5500"
    ]
))

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"]
)
Level = Literal["low", "medium", "high"]
Soil = Literal["black soil", "loamy soil", "sandy loam"]
class Farm(BaseModel):
    location: str = Field(min_length=2, max_length=120)
    soil_type: Soil
    ph: float = Field(ge=0, le=14)
    nitrogen: Level
    phosphorus: Level
    potassium: Level
    water: Level
    crop: str = Field(min_length=1, max_length=60)
    reference_region: str = Field(min_length=2, max_length=100)
class Profile(Farm):
    farmer_name: str = Field(min_length=1, max_length=100)
    crop_stage: str = Field(min_length=1, max_length=80)
class Chat(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

def get_profile():
    with db() as connection:
        row = connection.execute("SELECT profile_json FROM farmer_profile WHERE id=1").fetchone()
    return json.loads(row["profile_json"]) if row else None

def find_crop(name):
    return next((crop for crop in CROPS if crop["name"].casefold() == name.casefold()), None)

@app.get("/")
def home():
    return {"message": "KRUSHI MITRA API is running", "version": "5.0.0"}

@app.get("/health")
def health():
    return {"success": True, "status": "running"}

@app.get("/crops")
def crops():
    return {"crops": [item["name"] for item in CROPS]}

@app.post("/analyze")
def analyze_farm(data: Farm):
    crop = find_crop(data.crop)
    if not crop:
        raise HTTPException(status_code=404, detail="Crop not found.")
    ph_score = 25 if crop["ph_min"] <= data.ph <= crop["ph_max"] else 10
    soil_score = 15 if data.soil_type.casefold() in [s.casefold() for s in crop["soil_types"]] else 5
    water_score = 15 if data.water == crop["water"] else 8
    region_score = 15 if data.reference_region.casefold() in [r.casefold() for r in crop["reference_regions"]] else 8
    def nutrient_score(actual, required):
        levels = {"low": 1, "medium": 2, "high": 3}
        difference = levels[actual] - levels[required]
        return 10 if difference >= 0 else 6 if difference == -1 else 2
    score = ph_score + soil_score + water_score + region_score + nutrient_score(data.nitrogen, crop["n"]) + nutrient_score(data.phosphorus, crop["p"]) + nutrient_score(data.potassium, crop["k"])
    status = "Potentially Suitable" if score >= 70 else "Conditionally Suitable" if score >= 40 else "Not Recommended"
    constraints, recommendations = [], []
    if ph_score < 25:
        constraints.append("Soil pH is outside the preferred range.")
        recommendations.append("Use soil-test-based pH correction and consult a local agriculture expert.")
    if soil_score < 15:
        constraints.append("Soil type is not an ideal match in this prototype dataset.")
        recommendations.append("Check soil structure and drainage before selecting the crop.")
    if water_score < 15:
        constraints.append("Water availability does not exactly match the crop reference.")
        recommendations.append("Plan irrigation using crop stage, soil moisture and weather.")
    for label, actual, required in (("Nitrogen", data.nitrogen, crop["n"]), ("Phosphorus", data.phosphorus, crop["p"]), ("Potassium", data.potassium, crop["k"])):
        if nutrient_score(actual, required) < 10:
            constraints.append(f"{label} availability is below the crop reference level.")
            recommendations.append(f"Review {label.lower()} management using a soil test.")
    return {"success": True, "crop": crop["name"], "reference_region": data.reference_region, "score": score, "status": status, "constraints": constraints, "recommendations": recommendations}

@app.post("/adaptation-plan")
def adaptation(data: Farm):
    result = plan(data.crop, data.soil_type, data.ph, data.nitrogen, data.phosphorus, data.potassium, data.water)
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])
    return result

@app.post("/farmer-profile")
def save_profile(data: Profile):
    crop = find_crop(data.crop)
    if not crop:
        raise HTTPException(status_code=422, detail="Select a crop from the crop list.")
    plan_data = CROP_PLANS.get(crop["name"], {})
    valid_stages = [item[0] for item in plan_data.get("stages", [])]
    if data.crop_stage not in valid_stages:
        raise HTTPException(status_code=422, detail=f"Invalid stage for {crop['name']}. Choose one of: {', '.join(valid_stages)}")
    profile = data.model_dump()
    with db() as connection:
        connection.execute("INSERT INTO farmer_profile(id, profile_json) VALUES(1, ?) ON CONFLICT(id) DO UPDATE SET profile_json=excluded.profile_json", (json.dumps(profile),))
    return {"success": True, "profile": profile}

@app.get("/farmer-profile")
def read_profile():
    profile = get_profile()
    return {"success": True, "profile": profile} if profile else {"success": False, "message": "Farmer profile not found."}

@app.get("/weather")
def weather(location: str = Query(min_length=2, max_length=120)):
    try:
        return get_weather(location)
    except Exception as exc:
        return {"success": False, "message": f"Weather service unavailable: {exc}"}

@app.post("/ai-chat")
def chat(data: Chat):
    profile = get_profile()
    if not profile:
        raise HTTPException(status_code=400, detail="Save farmer profile first.")
    try:
        weather_data = get_weather(profile["location"])
    except Exception:
        weather_data = None
    return ask(data.question, profile, weather_data)

@app.post("/disease-analysis")
async def disease_analysis(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=415, detail="Please upload an image file.")
    profile = get_profile()
    if not profile:
        raise HTTPException(status_code=400, detail="Save farmer profile before image analysis.")
    content = await file.read(10 * 1024 * 1024 + 1)
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image is too large. Maximum size is 10 MB.")
    suffix = Path(file.filename or "crop.jpg").suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}:
        suffix = ".jpg"
    path = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"
    try:
        path.write_bytes(content)
        return analyze_image(str(path), profile.get("crop", ""), profile.get("crop_stage", ""))
    finally:
        path.unlink(missing_ok=True)

@app.get("/crop-stages")
def crop_stages(crop: str):
    data = CROP_PLANS.get(crop)
    if not data:
        raise HTTPException(status_code=404, detail="Crop plan not found.")
    return {"success": True, "crop": crop, "stages": [item[0] for item in data["stages"]]}

@app.get("/crop-stage")
def stage(crop: str, stage: str):
    data = CROP_PLANS.get(crop)
    if not data:
        raise HTTPException(status_code=404, detail="Crop not found.")
    stages = [{"stage": item[0], "tasks": item[1]} for item in data["stages"]]
    current = next((item for item in stages if item["stage"].casefold() == stage.casefold()), None)
    if not current:
        raise HTTPException(status_code=422, detail=f"Unknown stage for {crop}. Valid stages: {', '.join(x['stage'] for x in stages)}")
    return {"success": True, "crop": crop, "current_stage": current["stage"], "current_tasks": current["tasks"], "all_stages": stages}

@app.get("/personalized-alerts")
def personalized_alerts():
    profile = get_profile()
    if not profile:
        return {"success": False, "message": "Save farmer profile first.", "alerts": []}
    alerts = [{"title": "Crop Stage", "message": f"Monitor {profile['crop']} during {profile['crop_stage']}."}, {"title": "Soil", "message": "Review soil-test results before major nutrient or pH corrections."}]
    try:
        weather_data = get_weather(profile["location"])
        if weather_data.get("success"):
            alerts.extend({"title": "Weather", "message": item["message"]} for item in weather_data.get("alerts", []))
    except Exception:
        pass
    return {"success": True, "alerts": alerts}


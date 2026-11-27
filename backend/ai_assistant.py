import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

def ask(question, profile, weather):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return {"success": False, "message": "AI assistant is not configured. Add GEMINI_API_KEY to the backend environment variables."}
    from google import genai
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    prompt = f"""You are KRUSHI MITRA, a simple farmer-support assistant.
Use this context: Farmer={profile.get('farmer_name')}, Location={profile.get('location')}, Soil={profile.get('soil_type')}, pH={profile.get('ph')}, N={profile.get('nitrogen')}, P={profile.get('phosphorus')}, K={profile.get('potassium')}, Water={profile.get('water')}, Crop={profile.get('crop')}, Reference region={profile.get('reference_region')}, Stage={profile.get('crop_stage')}, Weather={weather}.
Answer in simple English with short headings and bullets. Do not invent values, guarantee yield, or give exact pesticide doses. Tell the farmer to verify chemical advice with product label/local expert.
Question: {question}"""
    try:
        response = genai.Client(api_key=key).models.generate_content(model=model, contents=prompt)
        return {"success": True, "answer": response.text or "The AI service returned an empty response. Please try again."}
    except Exception as exc:
        return {"success": False, "message": f"AI service error: {exc}"}

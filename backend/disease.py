import mimetypes
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

def analyze(path, crop, stage):
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return {"success": False, "message": "Image analysis is not configured. Add GEMINI_API_KEY to backend environment variables."}
    try:
        from google import genai
        from google.genai import types
        image_path = Path(path)
        mime = mimetypes.guess_type(image_path.name)[0] or "image/jpeg"
        if not mime.startswith("image/"):
            return {"success": False, "message": "Unsupported image format."}
        image_bytes = image_path.read_bytes()
        prompt = f"""Analyze this {crop} crop image for KRUSHI MITRA. Crop stage: {stage}.
Give observed symptoms, possible issue/disease, confidence (Low/Medium/High), immediate safe steps, and what to check next. Do not claim a definitive diagnosis from one image and do not give exact pesticide doses."""
        response = genai.Client(api_key=key).models.generate_content(model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"), contents=[prompt, types.Part.from_bytes(data=image_bytes, mime_type=mime)])
        return {"success": True, "analysis": response.text or "No analysis was returned. Please try another clear image."}
    except Exception as exc:
        return {"success": False, "message": f"Image analysis failed: {exc}"}

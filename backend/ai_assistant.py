import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv(Path(__file__).resolve().parent / ".env")


def ask(question, profile, weather):

    # Get Gemini API key
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return {
            "success": False,
            "message": "Gemini API key is missing. Please configure GEMINI_API_KEY in Render."
        }

    # Gemini model
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # Farming assistant prompt
    prompt = f"""
You are KRUSHI MITRA, an intelligent farming assistant.

FARMER INFORMATION:
Farmer Name: {profile.get('farmer_name')}
Location: {profile.get('location')}
Soil Type: {profile.get('soil_type')}
Soil pH: {profile.get('ph')}
Nitrogen: {profile.get('nitrogen')}
Phosphorus: {profile.get('phosphorus')}
Potassium: {profile.get('potassium')}
Water Availability: {profile.get('water')}
Crop: {profile.get('crop')}
Crop Stage: {profile.get('crop_stage')}

WEATHER INFORMATION:
{weather}

FARMER QUESTION:
{question}

INSTRUCTIONS:
1. Answer in simple English.
2. Use short headings and bullet points.
3. Give practical farming suggestions.
4. Consider the farmer's crop and soil conditions.
5. Never invent weather information.
6. Never guarantee crop yield.
7. Never provide exact pesticide doses.
8. Recommend consulting a local agriculture expert for chemical advice.
"""

    client = None

    try:
        # Create Gemini client
        client = genai.Client(api_key=api_key)

        # Generate AI response
        response = client.models.generate_content(
            model=model,
            contents=prompt
        )

        answer = response.text

        if not answer:
            return {
                "success": False,
                "message": "Gemini returned an empty response. Please try again."
            }

        return {
            "success": True,
            "answer": answer
        }

    except Exception as error:
        return {
            "success": False,
            "message": f"Gemini AI error: {str(error)}"
        }

    finally:
        # Close client after request
        if client is not None:
            client.close()

import json
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
with (BASE / "crop_plans.json").open(encoding="utf-8") as f:
    PLANS = json.load(f)

def plan(crop, soil, ph, n, p, k, water):
    data = PLANS.get(crop)
    if not data:
        return {"success": False, "message": "Crop plan not found."}
    low, high = map(float, data["ph"].split("-"))
    constraints, changes = [], []
    if not low <= ph <= high:
        constraints.append("Soil pH is outside the prototype target range.")
        changes.append("Plan pH correction only after a soil test and local expert advice.")
    else:
        changes.append("Soil pH is within the prototype target range.")
    nutrients = {"nitrogen": n.title(), "phosphorus": p.title(), "potassium": k.title()}
    for name, value in (("Nitrogen", n), ("Phosphorus", p), ("Potassium", k)):
        if value.lower() == "low":
            constraints.append(f"{name} availability is reported as low.")
            changes.append(f"Review {name.lower()} requirement using a soil test and local agronomist advice.")
    if water.lower() != data["water"].lower():
        constraints.append("Water availability does not exactly match the crop reference requirement.")
        changes.append("Adjust irrigation using crop stage, soil moisture and local weather.")
    changes.append("Confirm soil structure, drainage and nutrient status through soil testing.")
    return {
        "success": True, "crop": crop,
        "adaptation_summary": {"constraints": constraints, "required_changes": changes},
        "soil_plan": {"ph_target": data["ph"], "drainage": "Maintain good drainage.", "organic_matter": "Maintain suitable organic matter."},
        "nutrient_plan": {**nutrients, "recommendation": "These are the entered availability levels, not fertilizer doses. Use soil-test-based nutrient management."},
        "irrigation_plan": {"requirement": data["water"], "method": data["method"], "recommendation": "Adjust irrigation according to crop stage, soil moisture and local weather."},
        "crop_stage_plan": [{"stage": stage, "tasks": tasks} for stage, tasks in data["stages"]]
    }

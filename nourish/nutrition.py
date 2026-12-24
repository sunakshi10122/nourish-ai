"""Responsible nutrition-target estimation (Mifflin-St Jeor) + plan arithmetic."""
from __future__ import annotations

from .models import DayPlan, Targets, UserProfile
from .recipes import Catalog

ACTIVITY = {"sedentary": 1.2, "light": 1.375, "moderate": 1.55, "active": 1.725}
GOAL_ADJ = {"deficit": -0.15, "maintain": 0.0, "surplus": 0.10}
PROTEIN_PER_KG = {"deficit": 1.5, "maintain": 1.2, "surplus": 1.4}
CAL_FLOOR = {"male": 1500, "female": 1200, "other": 1350}


def bmr(p: UserProfile) -> float:
    base = 10 * p.weight_kg + 6.25 * p.height_cm - 5 * p.age
    return base + {"male": 5, "female": -161, "other": -78}[p.sex]


def compute_targets(p: UserProfile) -> Targets:
    b = bmr(p)
    tdee = b * ACTIVITY[p.activity]
    cal = tdee * (1 + GOAL_ADJ[p.goal])
    notes: list[str] = []
    floor = CAL_FLOOR[p.sex]
    if cal < floor:
        cal = floor
        notes.append(f"Calories raised to a safe minimum of {floor} kcal - NOURISH never plans crash diets.")
    cal = round(cal / 10) * 10
    protein = min(PROTEIN_PER_KG[p.goal] * p.weight_kg, 2.0 * p.weight_kg, cal * 0.30 / 4)
    fat = cal * 0.25 / 9
    carbs = max(cal - protein * 4 - fat * 9, 0) / 4
    notes.append("Estimates only - not medical advice. Consult a doctor/dietitian for medical conditions.")
    return Targets(bmr=round(b), tdee=round(tdee), calories=cal, protein_g=round(protein),
                   carbs_g=round(carbs), fat_g=round(fat), notes=notes)


def meal_totals(recipe, portion: float) -> dict:
    return {k: getattr(recipe, k) * portion for k in ("calories", "protein", "carbs", "fat", "fibre", "cost")}


def day_totals(day: DayPlan, catalog: Catalog) -> dict:
    tot = {k: 0.0 for k in ("calories", "protein", "carbs", "fat", "fibre", "cost")}
    for m in day.meals:
        for k, v in meal_totals(catalog.get(m.recipe_id), m.portion).items():
            tot[k] += v
    return tot

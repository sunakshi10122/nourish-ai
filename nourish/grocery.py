"""Aggregate a weekly plan into a grocery list and cost summary."""
from __future__ import annotations

from collections import defaultdict

from .models import UserProfile, WeekPlan
from .nutrition import day_totals
from .recipes import Catalog


def grocery_list(plan: WeekPlan, profile: UserProfile, catalog: Catalog) -> list[dict]:
    agg: dict[tuple, float] = defaultdict(float)
    for d in plan.days:
        for m in d.meals:
            for ing in catalog.get(m.recipe_id).ingredients:
                agg[(ing.name, ing.unit)] += ing.qty * m.portion * profile.people
    rows = []
    for (name, unit), qty in sorted(agg.items()):
        in_pantry = any(p.lower().strip() and (p.lower().strip() in name or name in p.lower().strip())
                        for p in profile.pantry)
        rows.append({"ingredient": name, "quantity": round(qty, 1), "unit": unit,
                     "in_pantry": in_pantry})
    return rows


def cost_summary(plan: WeekPlan, profile: UserProfile, catalog: Catalog) -> dict:
    weekly = sum(day_totals(d, catalog)["cost"] for d in plan.days) * profile.people
    return {"weekly_cost": round(weekly), "budget": profile.weekly_budget,
            "remaining": round(profile.weekly_budget - weekly),
            "per_person_per_day": round(weekly / profile.people / 7, 1)}

"""Constraint-aware weekly planner (deterministic core, no LLM needed).

Pipeline per slot:  hard filters (diet/allergy/dislike/time)  ->  soft scoring
(calorie fit, protein density, cost, likes, pantry, variety)  ->  pick from top-3
-> per-day portion scaling to hit the calorie target.
"""
from __future__ import annotations

import random
from collections import Counter

from .models import DAYS, SLOTS, DayPlan, PlannedMeal, Recipe, Targets, UserProfile, WeekPlan
from .nutrition import day_totals
from .recipes import Catalog

# recipe.diet values: veg | egg | pesc (fish) | nonveg
ALLOWED = {"veg": {"veg"}, "egg": {"veg", "egg"}, "pesc": {"veg", "egg", "pesc"},
           "nonveg": {"veg", "egg", "pesc", "nonveg"}}
SHARE = {"breakfast": 0.25, "lunch": 0.33, "snack": 0.12, "dinner": 0.30, "dessert": 0.08}


def _text(r: Recipe) -> str:
    return (r.name + " " + " ".join(i.name for i in r.ingredients) + " " + r.protein_source).lower()


def eligible(profile: UserProfile, catalog: Catalog, relax_time: bool = False) -> list[Recipe]:
    allergies = {a.lower() for a in profile.allergies}
    dislikes = [d.lower().strip() for d in profile.dislikes if d.strip()]
    out = []
    for r in catalog.recipes:
        if r.diet not in ALLOWED[profile.diet]:
            continue
        if allergies & set(r.allergens):
            continue
        if any(d in _text(r) for d in dislikes):
            continue
        if not relax_time and r.time_min > profile.max_cook_minutes:
            continue
        out.append(r)
    return out


def pantry_fraction(r: Recipe, pantry: list[str]) -> float:
    if not pantry:
        return 0.0
    have = sum(any(p.lower() in i.name.lower() or i.name.lower() in p.lower() for p in pantry) for i in r.ingredients)
    return have / len(r.ingredients)


def likes_bonus(r: Recipe, likes: list[str]) -> float:
    t = _text(r) + " " + r.cuisine.lower() + " " + " ".join(r.tags)
    return 0.8 if any(l.lower().strip() and l.lower().strip() in t for l in likes) else 0.0


class Planner:
    def __init__(self, profile: UserProfile, targets: Targets, catalog: Catalog,
                 seed: int = 0, budget_w: float = 1.0, protein_w: float = 1.0):
        self.p, self.t, self.c = profile, targets, catalog
        self.rng = random.Random(seed)
        self.seed, self.budget_w, self.protein_w = seed, budget_w, protein_w
        self.slots = [s for s in SLOTS if s in profile.slots]
        tot = sum(SHARE[s] for s in self.slots)
        self.share = {s: SHARE[s] / tot for s in self.slots}
        self.daily_budget = profile.weekly_budget / 7 / profile.people
        self.pool = eligible(profile, catalog)

    # ---- candidate scoring ------------------------------------------------
    def candidates(self, slot: str, pool=None) -> list[Recipe]:
        pool = pool if pool is not None else self.pool
        cands = [r for r in pool if slot in r.slots]
        if not cands:  # relax the time filter before giving up
            cands = [r for r in eligible(self.p, self.c, relax_time=True) if slot in r.slots]
        return cands

    def score(self, r: Recipe, slot: str, recent_ids: set, week_ids: Counter,
              week_src: Counter, day_src: set) -> float:
        tgt = self.share[slot] * self.t.calories
        s = -2.0 * abs(r.calories - tgt) / max(tgt, 1)
        s += self.protein_w * 0.35 * (r.protein / max(r.calories, 1) * 100)
        s -= self.budget_w * 1.5 * r.cost / max(self.daily_budget * self.share[slot], 1)
        s += likes_bonus(r, self.p.likes) + 0.6 * pantry_fraction(r, self.p.pantry)
        if r.id in recent_ids:
            s -= 6
        s -= 1.5 * week_ids[r.id]
        if r.protein_source in day_src:
            s -= 1.2
        s -= 0.5 * max(0, week_src[r.protein_source] - 2)
        return s + self.rng.uniform(0, 0.8)

    def pick(self, slot, recent_ids, week_ids, week_src, day_src, exclude=()) -> Recipe | None:
        cands = [r for r in self.candidates(slot) if r.id not in exclude]
        if not cands:
            return None
        ranked = sorted(cands, key=lambda r: self.score(r, slot, recent_ids, week_ids, week_src, day_src),
                        reverse=True)
        return self.rng.choice(ranked[:3])

    # ---- plan generation ----------------------------------------------------
    def plan(self, locked: dict | None = None) -> WeekPlan:
        """locked: {(day_index, slot): recipe_id} meals to keep unchanged."""
        locked = locked or {}
        days: list[DayPlan] = []
        week_ids: Counter = Counter()
        week_src: Counter = Counter()
        issues: list[str] = []
        for di, dname in enumerate(DAYS):
            recent = {m.recipe_id for d in days[-3:] for m in d.meals}
            meals, day_src = [], set()
            for slot in self.slots:
                rid = locked.get((di, slot))
                r = self.c.get(rid) if rid else self.pick(slot, recent, week_ids, week_src, day_src)
                if r is None:
                    issues.append(f"NOOPTION: no recipe fits {slot} with your constraints.")
                    continue
                meals.append(PlannedMeal(slot=slot, recipe_id=r.id))
                week_ids[r.id] += 1
                week_src[r.protein_source] += 1
                day_src.add(r.protein_source)
            day = DayPlan(day=dname, meals=meals)
            self._scale(day)
            days.append(day)
        return WeekPlan(days=days, seed=self.seed, issues=issues)

    def _scale(self, day: DayPlan) -> None:
        total = sum(self.c.get(m.recipe_id).calories for m in day.meals)
        if not total:
            return
        s = min(max(self.t.calories / total, 0.7), 1.4)
        for m in day.meals:
            m.portion = round(s * 20) / 20

    # ---- single-meal swap ---------------------------------------------------
    def swap(self, plan: WeekPlan, day_idx: int, slot: str) -> WeekPlan:
        day = plan.days[day_idx]
        current = next(m for m in day.meals if m.slot == slot)
        others_ids = {m.recipe_id for d in plan.days for m in d.meals if m is not current}
        week_ids = Counter(m.recipe_id for d in plan.days for m in d.meals if m is not current)
        week_src = Counter(self.c.get(m.recipe_id).protein_source
                           for d in plan.days for m in d.meals if m is not current)
        day_src = {self.c.get(m.recipe_id).protein_source for m in day.meals if m is not current}
        new = self.pick(slot, others_ids, week_ids, week_src, day_src, exclude={current.recipe_id})
        if new:
            current.recipe_id = new.id
            self._scale(day)
        return plan


# ---- validation -----------------------------------------------------------------
def validate(plan: WeekPlan, profile: UserProfile, targets: Targets, catalog: Catalog) -> list[str]:
    issues = [i for i in plan.issues if i.startswith("NOOPTION")]
    totals = [day_totals(d, catalog) for d in plan.days]
    n = len(totals)
    bad_cal = [d.day for d, t in zip(plan.days, totals) if abs(t["calories"] - targets.calories) > 0.12 * targets.calories]
    if bad_cal:
        issues.append(f"CALORIES: {', '.join(bad_cal)} outside +/-12% of target.")
    avg_p = sum(t["protein"] for t in totals) / n
    if avg_p < 0.85 * targets.protein_g:
        issues.append(f"PROTEIN: average {avg_p:.0f}g/day is below 85% of the {targets.protein_g:.0f}g target.")
    weekly_cost = sum(t["cost"] for t in totals) * profile.people
    if weekly_cost > 1.05 * profile.weekly_budget:
        issues.append(f"BUDGET: estimated Rs {weekly_cost:.0f} exceeds budget Rs {profile.weekly_budget:.0f}.")
    return issues

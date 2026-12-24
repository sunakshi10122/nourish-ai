"""LangGraph workflow:

 targets -> preferences -> generate -> validate --(issues & attempts left)--> generate (repair)
                                          |--(ok / out of attempts)--> explain -> END

The validate node classifies issues (BUDGET / PROTEIN / CALORIES) and the repair loop
re-weights the planner accordingly and re-seeds - an agentic "generate -> critique -> fix" cycle.
"""
from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from .grocery import cost_summary
from .llm import explain_plan, parse_preferences
from .models import Targets, UserProfile, WeekPlan
from .nutrition import compute_targets, day_totals
from .planner import Planner, validate
from .recipes import load_catalog

MAX_ATTEMPTS = 4


class PlanState(TypedDict, total=False):
    profile: UserProfile
    free_text: str
    targets: Targets
    seed: int
    attempt: int
    budget_w: float
    protein_w: float
    plan: WeekPlan
    issues: list
    best_plan: WeekPlan
    best_issues: list
    explanation: str
    trace: list  # human-readable log shown in the UI / viva demo


def n_targets(s: PlanState) -> dict:
    t = compute_targets(s["profile"])
    return {"targets": t, "attempt": 0, "budget_w": 1.0, "protein_w": 1.0, "best_issues": None,
            "trace": [f"Targets: {t.calories:.0f} kcal, {t.protein_g:.0f} g protein"]}


def n_preferences(s: PlanState) -> dict:
    text = s.get("free_text", "")
    if not text.strip():
        return {}
    upd = parse_preferences(text)
    p = s["profile"].model_copy(deep=True)
    p.dislikes = sorted(set(p.dislikes) | set(upd.add_dislikes))
    p.likes = sorted(set(p.likes) | set(upd.add_likes))
    p.allergies = sorted(set(p.allergies) | set(upd.add_allergies))
    if upd.max_cook_minutes:
        p.max_cook_minutes = upd.max_cook_minutes
    if upd.weekly_budget:
        p.weekly_budget = upd.weekly_budget
    return {"profile": p, "trace": s["trace"] + [f"Parsed preferences from text -> {upd.model_dump(exclude_none=True)}"]}


def n_generate(s: PlanState) -> dict:
    planner = Planner(s["profile"], s["targets"], load_catalog(), seed=s["seed"] + s["attempt"],
                      budget_w=s["budget_w"], protein_w=s["protein_w"])
    plan = planner.plan()
    return {"plan": plan, "trace": s["trace"] + [f"Attempt {s['attempt'] + 1}: generated plan "
            f"(budget_w={s['budget_w']:.1f}, protein_w={s['protein_w']:.1f})"]}


def n_validate(s: PlanState) -> dict:
    issues = validate(s["plan"], s["profile"], s["targets"], load_catalog())
    out: dict = {"issues": issues, "attempt": s["attempt"] + 1}
    best = s.get("best_issues")
    if best is None or len(issues) <= len(best):
        out.update(best_plan=s["plan"], best_issues=issues)
    log = f"Validation: {'all checks passed' if not issues else '; '.join(issues)}"
    if any(i.startswith("BUDGET") for i in issues):
        out["budget_w"] = s["budget_w"] * 2
    if any(i.startswith("PROTEIN") for i in issues):
        out["protein_w"] = s["protein_w"] * 2
    out["trace"] = s["trace"] + [log]
    return out


def route(s: PlanState) -> str:
    return "generate" if s["issues"] and s["attempt"] < MAX_ATTEMPTS else "explain"


def n_explain(s: PlanState) -> dict:
    cat = load_catalog()
    plan = s["best_plan"]
    plan.issues = s["best_issues"]
    tots = [day_totals(d, cat) for d in plan.days]
    cs = cost_summary(plan, s["profile"], cat)
    ids = {m.recipe_id for d in plan.days for m in d.meals}
    summary = {"avg_calories": round(sum(t["calories"] for t in tots) / 7),
               "avg_protein": round(sum(t["protein"] for t in tots) / 7),
               "target_calories": s["targets"].calories, "target_protein": s["targets"].protein_g,
               "weekly_cost": cs["weekly_cost"], "budget": s["profile"].weekly_budget,
               "unique_recipes": len(ids), "unique_sources": len({cat.get(i).protein_source for i in ids}),
               "issues": [i.split(": ", 1)[-1] for i in s["best_issues"]]}
    return {"explanation": explain_plan(summary), "plan": plan}


def build_graph():
    g = StateGraph(PlanState)
    g.add_node("targets", n_targets)
    g.add_node("preferences", n_preferences)
    g.add_node("generate", n_generate)
    g.add_node("validate", n_validate)
    g.add_node("explain", n_explain)
    g.set_entry_point("targets")
    g.add_edge("targets", "preferences")
    g.add_edge("preferences", "generate")
    g.add_edge("generate", "validate")
    g.add_conditional_edges("validate", route, {"generate": "generate", "explain": "explain"})
    g.add_edge("explain", END)
    return g.compile()


def run_pipeline(profile: UserProfile, seed: int = 0, free_text: str = "") -> PlanState:
    return build_graph().invoke({"profile": profile, "seed": seed, "free_text": free_text})

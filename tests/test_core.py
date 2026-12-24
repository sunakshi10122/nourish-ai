import pytest

from nourish.graph import run_pipeline
from nourish.grocery import cost_summary, grocery_list
from nourish.llm import parse_preferences_rules
from nourish.models import UserProfile
from nourish.nutrition import compute_targets, day_totals
from nourish.planner import ALLOWED, Planner, eligible
from nourish.recipes import load_catalog

CAT = load_catalog()


def test_catalog_loads_and_macros_are_sane():
    assert len(CAT.recipes) >= 40
    for r in CAT.recipes:
        kcal = r.protein * 4 + r.carbs * 4 + r.fat * 9
        assert abs(kcal - r.calories) / r.calories < 0.25, f"{r.id}: macros vs kcal mismatch"


def test_targets_never_below_safe_floor():
    p = UserProfile(sex="female", weight_kg=45, height_cm=150, age=25, activity="sedentary", goal="deficit")
    assert compute_targets(p).calories >= 1200


def test_protein_scales_with_weight():
    a = compute_targets(UserProfile(weight_kg=50)).protein_g
    b = compute_targets(UserProfile(weight_kg=80)).protein_g
    assert b > a


@pytest.mark.parametrize("diet", ["veg", "egg", "pesc", "nonveg"])
def test_diet_and_allergy_respected(diet):
    p = UserProfile(diet=diet, allergies=["peanut", "dairy"])
    for r in eligible(p, CAT):
        assert r.diet in ALLOWED[diet]
        assert not {"peanut", "dairy"} & set(r.allergens)


def test_dislike_excluded_everywhere():
    s = run_pipeline(UserProfile(), free_text="I hate paneer and soya")
    for d in s["plan"].days:
        for m in d.meals:
            r = CAT.get(m.recipe_id)
            assert "paneer" not in r.name.lower() and r.protein_source != "soy"


def test_plan_has_7_days_and_variety():
    s = run_pipeline(UserProfile(weekly_budget=1500), seed=3)
    plan = s["plan"]
    assert len(plan.days) == 7
    mains = [m.recipe_id for d in plan.days for m in d.meals if m.slot in ("lunch", "dinner")]
    assert len(set(mains)) >= 8  # not the same dal every day
    for a, b in zip(plan.days, plan.days[1:]):  # no same recipe on consecutive days
        assert not {m.recipe_id for m in a.meals} & {m.recipe_id for m in b.meals}


def test_calories_close_to_target():
    s = run_pipeline(UserProfile(weekly_budget=1500))
    for d in s["plan"].days:
        assert abs(day_totals(d, CAT)["calories"] - s["targets"].calories) < 0.15 * s["targets"].calories


def test_swap_changes_only_that_meal_and_keeps_rules():
    p = UserProfile(diet="veg")
    s = run_pipeline(p)
    plan = s["plan"]
    before = [[m.recipe_id for m in d.meals] for d in plan.days]
    Planner(s["profile"], s["targets"], CAT, seed=99).swap(plan, 2, "dinner")
    after = [[m.recipe_id for m in d.meals] for d in plan.days]
    diffs = [(i, j) for i in range(7) for j in range(len(before[i])) if before[i][j] != after[i][j]]
    assert diffs == [(2, 3)]


def test_impossible_budget_is_reported_not_hidden():
    s = run_pipeline(UserProfile(weekly_budget=300))
    assert any(i.startswith("BUDGET") for i in s["plan"].issues)


def test_grocery_scales_with_people_and_pantry():
    s = run_pipeline(UserProfile(people=1, pantry=["rice"]))
    two = s["profile"].model_copy(update={"people": 2})
    a = {r["ingredient"]: r for r in grocery_list(s["plan"], s["profile"], CAT)}
    b = {r["ingredient"]: r for r in grocery_list(s["plan"], two, CAT)}
    assert b["onion"]["quantity"] == pytest.approx(2 * a["onion"]["quantity"], rel=0.01)
    assert a["rice"]["in_pantry"] is True
    assert cost_summary(s["plan"], two, CAT)["weekly_cost"] == pytest.approx(
        2 * cost_summary(s["plan"], s["profile"], CAT)["weekly_cost"], abs=2)


def test_rule_based_preference_parser():
    u = parse_preferences_rules("I hate mushrooms and love millet. Keep it under 30 minutes, budget Rs 900")
    assert "mushrooms" in u.add_dislikes and "millet" in u.add_likes
    assert u.max_cook_minutes == 30 and u.weekly_budget == 900

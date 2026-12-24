# Architecture & Design Decisions

## Hybrid design: rules for correctness, AI for intelligence
LLMs are unreliable at arithmetic (calories, cost) and can hallucinate recipes. NOURISH therefore keeps **nutrition, budget and safety in deterministic code** (verifiable, testable) and uses the LLM only where language understanding adds value (free-text preferences, explanations). With no API key, the same graph runs using regex/template fallbacks.

## LangGraph workflow (`nourish/graph.py`)
| Node | Responsibility |
|---|---|
| `targets` | Mifflin-St Jeor → calories, protein, carbs, fat (+ safety floor) |
| `preferences` | Parse free text into `PrefUpdate` (LLM structured output → regex fallback) and merge into profile |
| `generate` | Run `Planner` with current weights and seed |
| `validate` | Check calories ±12 %, protein ≥ 85 %, weekly cost ≤ 105 % budget, no empty slots |
| conditional edge | Issues and attempts < 4 → back to `generate`; else → `explain` |
| `explain` | Friendly summary (LLM or template); returns the best attempt seen |

**Repair policy:** BUDGET issue → `budget_w ×2` (cheaper recipes win); PROTEIN issue → `protein_w ×2`; seed changes each attempt for different candidates. If constraints are infeasible (e.g. ₹300/week), the best plan is returned **with the issue shown to the user** instead of hiding it.

## Planner (`nourish/planner.py`)
1. **Hard filters**: diet hierarchy, allergens, dislikes (substring over name+ingredients+protein source), cooking time (relaxed if a slot would be empty).
2. **Soft score** = calorie-fit − cost pressure + protein density + likes + pantry − variety penalties (+ small random jitter).
3. **Variety**: −6 if used in last 3 days, −1.5 per use this week, −1.2 same protein source earlier that day, extra penalty beyond 2 uses of a protein source per week.
4. Choose randomly among **top-3** → different plans on each regenerate, still high quality.
5. **Portion scaling** per day (0.7-1.4×, step 0.05) to hit the calorie target; cost scales too.
6. **Swap**: re-pick one slot with the rest of the week as context (excludes the current recipe).

## Nutrition safety
Calorie floors (1500 M / 1200 F / 1350 other), ±15 % adjustments only, protein capped at 2 g/kg and 30 % of calories, adults 18+ only, medical disclaimer.

## Data
`scripts/build_recipes.py` holds the editable recipe table and generates `recipes.json`. Each recipe: slots, diet, cuisine, time, macros per serving, ₹ cost per serving, ingredients (g/ml/pcs), steps, allergens, tags, protein source.

## Limitations (be honest in viva)
Recipe DB is curated (41 items), macros/prices are approximations, no regional price variation, single-user session (no DB), micronutrients not modelled.

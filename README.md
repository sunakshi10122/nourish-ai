# 🍛 NOURISH - AI-Powered Indian Meal Planner

> Affordable, nutritionally balanced, delicious **weekly Indian meal plans** that respect your budget, diet, allergies, time and pantry.

MCA (AI) practical project · Python · LangGraph · LangChain (optional LLM) · Streamlit

![CI](https://github.com/<your-username>/nourish-ai/actions/workflows/ci.yml/badge.svg)

## Features
- **3-step progressive onboarding** (about you → food & budget → taste & kitchen) with sensible defaults; edit anytime.
- **Responsible targets**: Mifflin-St Jeor BMR/TDEE, gentle ±15 % goal adjustment, **hard calorie floors** (no crash diets), protein from g/kg.
- **7-day plan** (breakfast / lunch / snack / dinner / optional dessert) with ingredients, method, kcal, protein, carbs, fat, fibre, time and ₹ cost per meal.
- **Variety engine**: no recipe repeats within 3 days, protein-source rotation (paneer ≠ every dinner), likes/pantry bonuses.
- **One-click swap** of any meal and **full regenerate**; nutrition, cost and grocery list recalculate instantly.
- **41 recipes**: soya parathas, besan chillas, paneer biryani, rajma/chana bowls, millet khichdi, burrito bowls, wraps, burgers, pasta, Indo-Chinese, millet pizza, protein shakes, mousse, air-fryer brownies, ragi pudding...
- **Agentic LangGraph pipeline** with a *generate → validate → repair* loop (budget / protein / calorie checks).
- **AI layer (optional)**: free-text preferences ("I hate mushrooms, under 30 min") parsed with LLM structured output; plan explanation in friendly language. **Works fully offline** with rule-based fallbacks.
- **Grocery list** (scaled for household size, pantry-aware) with CSV export.

## Quick start
```bash
git clone https://github.com/<your-username>/nourish-ai.git && cd nourish-ai
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
**Enable the LLM (optional):** `pip install langchain-anthropic` (or `langchain-openai` / `langchain-google-genai`), copy `.env.example` → set a key and export it (`export ANTHROPIC_API_KEY=...`). The sidebar shows *LLM connected* vs *Offline mode*.

**Tests:** `pip install -r requirements-dev.txt && pytest -q`

## Architecture
```
Streamlit UI (app.py)
   │
   ▼
LangGraph pipeline (nourish/graph.py)
   targets ─► preferences (LLM / regex) ─► generate ─► validate ──issues?──► generate (re-weighted)
                                                          │ ok / max attempts
                                                          ▼
                                                      explain (LLM / template) ─► END
   │
   ├─ planner.py   hard filters → soft scoring → top-3 pick → portion scaling
   ├─ nutrition.py BMR/TDEE/targets + safety floors
   ├─ grocery.py   aggregation, pantry, cost
   ├─ llm.py       provider auto-detect, structured output, fallbacks
   └─ data/recipes.json   41 recipes (built from scripts/build_recipes.py)
```
Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) · Viva prep: [docs/VIVA.md](docs/VIVA.md)

## Project layout
```
app.py                 Streamlit UI
nourish/               models, recipes, nutrition, planner, grocery, llm, graph
scripts/build_recipes.py   recipe table → JSON
tests/test_core.py     14 tests (diet, allergy, variety, swap, budget, grocery...)
docs/                  architecture + viva notes
```

## Disclaimer
Nutrition values are approximate estimates for general wellness and are **not medical advice**. Prices are indicative Indian-market averages (₹/serving). Consult a doctor or registered dietitian for medical conditions.

## Roadmap
Regional price profiles · RAG over a larger recipe corpus · LLM-generated recipes validated by the rule engine · SQLite user accounts · weekly leftovers planning · PDF export.

## License
MIT
"# nourish-ai" 

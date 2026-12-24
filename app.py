"""NOURISH - Streamlit front-end.  Run:  streamlit run app.py"""
import pandas as pd
import streamlit as st

from nourish.graph import run_pipeline
from nourish.grocery import cost_summary, grocery_list
from nourish.llm import llm_status
from nourish.models import ALLERGENS, DAYS, SLOTS, UserProfile
from nourish.nutrition import compute_targets, day_totals
from nourish.planner import Planner
from nourish.recipes import load_catalog

st.set_page_config(page_title="NOURISH", page_icon="🍛", layout="wide")
catalog = load_catalog()
ss = st.session_state
ss.setdefault("step", 1)
ss.setdefault("draft", {})
ss.setdefault("seed", 0)
d = ss.draft


# ------------------------------------------------------------------ helpers
def csv(text: str) -> list[str]:
    return [x.strip().lower() for x in text.split(",") if x.strip()]


def build_profile() -> UserProfile:
    return UserProfile(**d)


def generate(free_text: str = ""):
    result = run_pipeline(build_profile(), seed=ss.seed, free_text=free_text)
    ss.result = result
    ss.profile = result["profile"]
    ss.plan = result["plan"]
    ss.targets = result["targets"]


def do_swap(day_idx: int, slot: str):
    pl = Planner(ss.profile, ss.targets, catalog, seed=ss.seed + day_idx * 7 + len(slot) + ss.get("swaps", 0))
    ss.swaps = ss.get("swaps", 0) + 1
    ss.plan = pl.swap(ss.plan, day_idx, slot)


# ------------------------------------------------------------------ onboarding
def onboarding():
    st.title("🍛 NOURISH")
    st.caption("Affordable, balanced, delicious Indian meal plans - powered by AI.")
    step = ss.step
    st.progress(step / 3, text=f"Step {step} of 3")

    if step == 1:
        st.subheader("About you")
        c1, c2 = st.columns(2)
        d["name"] = c1.text_input("Name", d.get("name", ""), placeholder="Optional") or "Friend"
        d["sex"] = c2.selectbox("Sex (for calorie formula)", ["male", "female", "other"],
                                ["male", "female", "other"].index(d.get("sex", "male")))
        c1, c2, c3 = st.columns(3)
        d["age"] = c1.number_input("Age", 18, 80, d.get("age", 22))
        d["height_cm"] = c2.number_input("Height (cm)", 130, 220, int(d.get("height_cm", 170)))
        d["weight_kg"] = c3.number_input("Weight (kg)", 35, 200, int(d.get("weight_kg", 65)))
        acts = ["sedentary", "light", "moderate", "active"]
        d["activity"] = st.select_slider("Activity level", acts, d.get("activity", "light"))
        goals = {"deficit": "Gentle fat loss", "maintain": "Maintain", "surplus": "Lean gain"}
        d["goal"] = st.radio("Goal", list(goals), format_func=goals.get, horizontal=True,
                             index=list(goals).index(d.get("goal", "maintain")))
        if st.button("Next →", type="primary"):
            ss.step = 2
            st.rerun()

    elif step == 2:
        st.subheader("Food & budget")
        diets = {"veg": "Vegetarian", "egg": "Eggetarian", "pesc": "Pescatarian", "nonveg": "Non-vegetarian"}
        d["diet"] = st.radio("Diet", list(diets), format_func=diets.get, horizontal=True,
                             index=list(diets).index(d.get("diet", "veg")))
        c1, c2 = st.columns(2)
        d["weekly_budget"] = c1.slider("Weekly grocery budget (₹, whole household)", 500, 5000,
                                       int(d.get("weekly_budget", 1200)), 50)
        d["people"] = c2.number_input("People eating", 1, 8, d.get("people", 1))
        d["slots"] = st.multiselect("Meals you want", SLOTS, d.get("slots", ["breakfast", "lunch", "snack", "dinner"]))
        d["allergies"] = st.multiselect("Allergies / intolerances", ALLERGENS, d.get("allergies", []),
                                        help="Lactose intolerance → dairy; celiac/gluten → gluten")
        c1, c2 = st.columns(2)
        if c1.button("← Back"):
            ss.step = 1
            st.rerun()
        if c2.button("Next →", type="primary", disabled=not d["slots"]):
            ss.step = 3
            st.rerun()

    else:
        st.subheader("Taste & kitchen")
        d["likes"] = csv(st.text_input("Foods/cuisines you love (comma-separated)", ", ".join(d.get("likes", [])),
                                       placeholder="chilla, burrito, millet"))
        d["dislikes"] = csv(st.text_input("Foods you dislike", ", ".join(d.get("dislikes", [])),
                                          placeholder="paneer, mushroom"))
        d["pantry"] = csv(st.text_input("Already in your pantry", ", ".join(d.get("pantry", [])),
                                        placeholder="rice, besan, oats"))
        d["max_cook_minutes"] = st.slider("Max cooking time per meal (min)", 10, 90, d.get("max_cook_minutes", 45), 5)
        free = st.text_area("Anything else? (AI reads this)", placeholder="e.g. I hate mushrooms and want more millet. Keep it under 30 minutes.")
        c1, c2 = st.columns(2)
        if c1.button("← Back"):
            ss.step = 2
            st.rerun()
        if c2.button("✨ Generate my plan", type="primary"):
            with st.spinner("Planning, validating and repairing..."):
                generate(free)
            st.rerun()


# ------------------------------------------------------------------ main view
def main_view():
    prof, tg, plan = ss.profile, ss.targets, ss.plan
    with st.sidebar:
        st.header(f"Hi {prof.name} 👋")
        st.metric("Daily calories", f"{tg.calories:.0f} kcal")
        st.metric("Daily protein", f"{tg.protein_g:.0f} g")
        st.caption(f"Carbs ≈ {tg.carbs_g:.0f} g · Fat ≈ {tg.fat_g:.0f} g")
        for n in tg.notes:
            st.caption("ℹ️ " + n)
        st.divider()
        if st.button("🔄 Regenerate whole plan", width="stretch"):
            ss.seed += 1
            with st.spinner("Regenerating..."):
                generate()
            st.rerun()
        if st.button("✏️ Edit preferences", width="stretch"):
            ss.step = 1
            for k in ("plan", "profile", "targets", "result"):
                ss.pop(k, None)
            st.rerun()
        st.caption(f"🤖 {llm_status()}")

    st.title("🍛 Your week")
    st.info(ss.result["explanation"])
    for i in plan.issues:
        st.warning(i)

    t_plan, t_groc, t_nut, t_how = st.tabs(["📅 Weekly plan", "🛒 Grocery list", "📊 Nutrition & budget", "🧠 How the AI decided"])

    with t_plan:
        tabs = st.tabs(DAYS)
        for di, (tab, day) in enumerate(zip(tabs, plan.days)):
            with tab:
                tot = day_totals(day, catalog)
                c = st.columns(5)
                c[0].metric("kcal", f"{tot['calories']:.0f}")
                c[1].metric("Protein", f"{tot['protein']:.0f} g")
                c[2].metric("Carbs", f"{tot['carbs']:.0f} g")
                c[3].metric("Fat", f"{tot['fat']:.0f} g")
                c[4].metric("Cost/person", f"₹{tot['cost']:.0f}")
                for m in day.meals:
                    r = catalog.get(m.recipe_id)
                    p = m.portion
                    with st.expander(f"**{m.slot.title()}** - {r.name}  ·  {r.calories * p:.0f} kcal · "
                                     f"{r.protein * p:.0f} g protein · ₹{r.cost * p:.0f} · {r.time_min} min"):
                        left, right = st.columns([3, 2])
                        with left:
                            st.markdown("**Ingredients (per person)**")
                            for ing in r.ingredients:
                                q = ing.qty * p
                                st.write(f"- {ing.name}: {q:g} {ing.unit}")
                            st.markdown("**Method**")
                            for n, step in enumerate(r.steps, 1):
                                st.write(f"{n}. {step}")
                        with right:
                            st.write(f"Portion ×{p:.2f} · {r.cuisine}")
                            st.write(f"Carbs {r.carbs * p:.0f} g · Fat {r.fat * p:.0f} g · Fibre {r.fibre * p:.0f} g")
                            st.caption(" · ".join(f"#{t}" for t in r.tags))
                            st.button("🔁 Swap this meal", key=f"swap_{di}_{m.slot}",
                                      on_click=do_swap, args=(di, m.slot))

    with t_groc:
        rows = grocery_list(plan, prof, catalog)
        df = pd.DataFrame(rows)
        cs = cost_summary(plan, prof, catalog)
        c = st.columns(3)
        c[0].metric("Estimated weekly cost", f"₹{cs['weekly_cost']}")
        c[1].metric("Budget left", f"₹{cs['remaining']}")
        c[2].metric("Per person / day", f"₹{cs['per_person_per_day']}")
        st.dataframe(df, width="stretch", hide_index=True)
        st.download_button("⬇️ Download CSV", df.to_csv(index=False), "nourish_grocery.csv", "text/csv")

    with t_nut:
        tot = pd.DataFrame([day_totals(d_, catalog) for d_ in plan.days], index=DAYS)
        st.subheader("Calories vs target")
        st.bar_chart(tot[["calories"]])
        st.subheader("Protein (g) vs target")
        st.bar_chart(tot[["protein"]])
        st.caption(f"Targets: {tg.calories:.0f} kcal and {tg.protein_g:.0f} g protein per day.")
        st.subheader("Daily cost per person (₹)")
        st.bar_chart(tot[["cost"]])
        used = pd.Series([catalog.get(m.recipe_id).protein_source for d_ in plan.days for m in d_.meals]).value_counts()
        st.subheader("Protein-source variety")
        st.bar_chart(used)

    with t_how:
        st.markdown("**LangGraph execution trace**")
        for line in ss.result["trace"]:
            st.write("• " + line)


if "plan" in ss:
    main_view()
else:
    onboarding()

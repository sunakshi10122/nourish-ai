# Viva Cheat-Sheet

**One-line pitch:** An agentic meal planner that turns budget, diet and goals into a validated weekly Indian meal plan, grocery list and cost estimate.

**Q: Where is the AI?**
LangGraph agent workflow with a critique-and-repair loop; LLM structured output (Pydantic) for preference extraction; LLM explanation; score-based recommender with variety/personalisation. Offline fallbacks keep the demo reliable.

**Q: Why not let the LLM generate the whole plan?**
Hallucinated nutrition numbers, unreliable arithmetic, no cost guarantees, non-deterministic, hard to test. Hybrid design = LLM for language, code for guarantees.

**Q: How are targets computed?** Mifflin-St Jeor BMR × activity factor, ±15 % for goal, floors for safety, protein 1.2-1.5 g/kg.

**Q: How do you avoid repetition?** Recency penalty, weekly-use penalty, protein-source rotation, randomised top-3 choice.

**Q: What happens if the budget is impossible?** Validator flags BUDGET, repair loop re-weights toward cheap recipes (4 attempts), best plan is returned with an honest warning.

**Q: How do you test it?** `pytest` - 14 tests: macro/kcal consistency, calorie floor, diet & allergy filters, dislike enforcement, variety, swap isolation, grocery scaling, impossible budget, parser.

**Q: Limitations / future work?** See ARCHITECTURE.md (limitations) and README roadmap (RAG, regional prices, LLM-generated recipes validated by rules).

**Demo script (3 min):** onboarding → generate (veg, ₹1200, deficit) → show "How the AI decided" trace → swap a dinner → grocery CSV → lower budget to ₹700 to show the repair loop and warning → type "I hate paneer, under 30 min" in Regenerate flow.

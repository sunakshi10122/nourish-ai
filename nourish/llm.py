"""Optional LLM layer (LangChain). Every function has an offline fallback, so the
app runs - and can be demoed - without any API key.

Provider auto-detect (first key found):
  ANTHROPIC_API_KEY -> ChatAnthropic   (model: NOURISH_MODEL or claude-sonnet-4-5)
  OPENAI_API_KEY    -> ChatOpenAI      (model: NOURISH_MODEL or gpt-4o-mini)
  GOOGLE_API_KEY    -> ChatGoogleGenerativeAI (model: NOURISH_MODEL or gemini-2.0-flash)
"""
from __future__ import annotations

import os
import re
from functools import lru_cache

from .models import ALLERGENS, PrefUpdate


@lru_cache(maxsize=1)
def get_llm():
    """Return a LangChain chat model or None when no key/package is available."""
    model = os.getenv("NOURISH_MODEL")
    try:
        if os.getenv("ANTHROPIC_API_KEY"):
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(model=model or "claude-sonnet-4-5", temperature=0.3, max_tokens=700)
        if os.getenv("OPENAI_API_KEY"):
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(model=model or "gpt-4o-mini", temperature=0.3)
        if os.getenv("GOOGLE_API_KEY"):
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(model=model or "gemini-2.0-flash", temperature=0.3)
    except Exception:  # missing optional package, bad key format, etc.
        return None
    return None


def llm_status() -> str:
    return "LLM connected" if get_llm() else "Offline mode (rule-based fallback)"


# ---------------------------------------------------------------- preference parsing
_DISLIKE = re.compile(r"(?:no|hate|avoid|without|don'?t (?:like|want)|dislike|skip)\s+([a-z ,&]+?)(?:\.|;| and i | but |$)", re.I)
_LIKE = re.compile(r"(?:love|like|want more|add more|crave|prefer)\s+([a-z ,&]+?)(?:\.|;| but |$)", re.I)
_TIME = re.compile(r"(?:under|within|max|less than|<)\s*(\d{2,3})\s*(?:min|minutes)", re.I)
_BUDGET = re.compile(r"(?:rs\.?|inr|₹)\s*(\d{3,5})", re.I)


def _split(s: str) -> list[str]:
    return [x.strip().lower() for x in re.split(r",| and |&", s) if 2 < len(x.strip()) < 30]


def parse_preferences_rules(text: str) -> PrefUpdate:
    upd = PrefUpdate()
    for m in _DISLIKE.finditer(text):
        upd.add_dislikes += _split(m.group(1))
    for m in _LIKE.finditer(text):
        upd.add_likes += _split(m.group(1))
    upd.add_allergies = [a for a in ALLERGENS if a in text.lower() and "allerg" in text.lower()]
    if (m := _TIME.search(text)):
        upd.max_cook_minutes = int(m.group(1))
    if (m := _BUDGET.search(text)):
        upd.weekly_budget = float(m.group(1))
    return upd


def parse_preferences(text: str) -> PrefUpdate:
    """LLM structured output when available; regex fallback otherwise."""
    llm = get_llm()
    if llm is None or not text.strip():
        return parse_preferences_rules(text)
    try:
        chain = llm.with_structured_output(PrefUpdate)
        prompt = ("Extract meal-planning preference changes from the user's message. Use ingredient/dish "
                  f"keywords only (lowercase). Allergies must be among {ALLERGENS}.\nMessage: {text}")
        return chain.invoke(prompt)
    except Exception:
        return parse_preferences_rules(text)


# ---------------------------------------------------------------- plan explanation
def explain_plan(summary: dict) -> str:
    """summary: compact dict (targets, averages, cost, variety, issues)."""
    llm = get_llm()
    if llm is not None:
        try:
            prompt = ("You are NOURISH, a friendly Indian nutrition companion (not a doctor). In 4-5 short "
                      "sentences explain this weekly plan: how it fits the budget and protein goal, one "
                      "highlight of variety, and one practical tip. No medical claims. Data:\n" + str(summary))
            out = llm.invoke(prompt)
            return out.content if hasattr(out, "content") else str(out)
        except Exception:
            pass
    s = summary
    txt = (f"Your plan averages {s['avg_calories']} kcal and {s['avg_protein']} g protein per day "
           f"(targets: {s['target_calories']} kcal / {s['target_protein']} g). Estimated spend is "
           f"Rs {s['weekly_cost']} against your Rs {s['budget']} budget. It uses {s['unique_recipes']} different "
           f"recipes across {s['unique_sources']} protein sources to keep things interesting.")
    if s["issues"]:
        txt += " Heads-up: " + " ".join(s["issues"])
    else:
        txt += " Tip: batch-cook dal or chana on Sunday to save time on busy weekdays."
    return txt

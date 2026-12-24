"""Pydantic data models shared by every layer of the app."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Diet = Literal["veg", "egg", "pesc", "nonveg"]
Goal = Literal["deficit", "maintain", "surplus"]
Activity = Literal["sedentary", "light", "moderate", "active"]
Sex = Literal["male", "female", "other"]

SLOTS = ["breakfast", "lunch", "snack", "dinner", "dessert"]
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
ALLERGENS = ["dairy", "gluten", "peanut", "soy", "egg", "fish"]


class Ingredient(BaseModel):
    name: str
    qty: float
    unit: str


class Recipe(BaseModel):
    id: str
    name: str
    slots: list[str]
    diet: str
    cuisine: str
    time_min: int
    calories: float
    protein: float
    carbs: float
    fat: float
    fibre: float
    cost: float  # Rs per serving
    ingredients: list[Ingredient]
    steps: list[str]
    allergens: list[str] = []
    tags: list[str] = []
    protein_source: str = ""


class UserProfile(BaseModel):
    name: str = "Friend"
    sex: Sex = "male"
    age: int = Field(22, ge=18, le=80)
    weight_kg: float = Field(65, ge=35, le=200)
    height_cm: float = Field(170, ge=130, le=220)
    activity: Activity = "light"
    goal: Goal = "maintain"
    diet: Diet = "veg"
    weekly_budget: float = Field(1200, ge=300)  # Rs, for the whole household
    people: int = Field(1, ge=1, le=8)
    slots: list[str] = ["breakfast", "lunch", "snack", "dinner"]
    allergies: list[str] = []
    dislikes: list[str] = []
    likes: list[str] = []
    max_cook_minutes: int = Field(45, ge=10, le=120)
    pantry: list[str] = []


class Targets(BaseModel):
    bmr: float
    tdee: float
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    notes: list[str] = []


class PlannedMeal(BaseModel):
    slot: str
    recipe_id: str
    portion: float = 1.0


class DayPlan(BaseModel):
    day: str
    meals: list[PlannedMeal]


class WeekPlan(BaseModel):
    days: list[DayPlan]
    seed: int = 0
    issues: list[str] = []


class PrefUpdate(BaseModel):
    """Structured output of the free-text preference parser."""
    add_dislikes: list[str] = []
    add_likes: list[str] = []
    add_allergies: list[str] = []
    max_cook_minutes: int | None = None
    weekly_budget: float | None = None

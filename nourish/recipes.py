"""Recipe catalogue loader."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from .models import Recipe

DATA = Path(__file__).parent / "data" / "recipes.json"


class Catalog:
    def __init__(self, recipes: list[Recipe]):
        self.recipes = recipes
        self.by_id = {r.id: r for r in recipes}

    def get(self, rid: str) -> Recipe:
        return self.by_id[rid]


@lru_cache(maxsize=1)
def load_catalog() -> Catalog:
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    return Catalog([Recipe(**r) for r in raw])

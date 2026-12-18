"""Classify a menu JSON file with the screening rules."""
import argparse
import json
import os
import re

from src.rules import classify

HIDDEN_BY_DEFAULT = {"EXCLUDE", "DONT_WASTE_THE_CLICK"}
ORDER = ["ADAPTABLE", "REVIEW", "UNCLASSIFIED", "DONT_WASTE_THE_CLICK", "EXCLUDE"]

CALENDAR_URL = "https://www.homechef.com/account/calendar?mealId={meal_id}&menuSlug={slug}"
_DATE_RE = re.compile(r"\d{1,2}-[a-z]{3}-\d{4}", re.IGNORECASE)


def menu_slug_from_path(path):
    """Pull the menu date (like '14-dec-2026') out of the file name, or None."""
    name = os.path.basename(str(path).replace("\\", "/"))
    match = _DATE_RE.search(name)
    return match.group(0).lower() if match else None


def meal_url(meal, slug):
    """Link to the meal on the account calendar. Falls back to recipe_url, then the id."""
    meal_id = meal.get("id")
    if meal_id and slug:
        return CALENDAR_URL.format(meal_id=meal_id, slug=slug)
    return meal.get("recipe_url") or str(meal_id)


def load_meals(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["meals"] if isinstance(data, dict) else data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("path")
    parser.add_argument("--all", action="store_true",
                        help="also show EXCLUDE and DONT_WASTE_THE_CLICK meals with evidence")
    args = parser.parse_args()

    meals = load_meals(args.path)
    slug = menu_slug_from_path(args.path)
    results = [(m, classify(m)) for m in meals]

    shown = 0
    for status in ORDER:
        if status in HIDDEN_BY_DEFAULT and not args.all:
            continue
        group = [(m, r) for m, r in results if r["status"] == status]
        if not group:
            continue
        # Fewest flagged items first, then fewest swaps. Ties keep menu order.
        group.sort(key=lambda pair: (len(pair[1].get("flags", [])), len(pair[1]["adaptations"])))
        print(f"\n== {status} ({len(group)}) ==")
        for m, r in group:
            shown += 1
            print(f"{meal_url(m, slug)}  {m.get('name')}  ({m.get('tier')}, {m.get('servings')} servings)")
            for a in r["adaptations"]:
                print(f"    adapt: {a}")
            if status in HIDDEN_BY_DEFAULT or status == "REVIEW":
                reasons = r.get("flags") or [e[:80] for e in r["evidence"]]
                for reason in reasons:
                    print(f"    because: {reason}")

    hidden = len(results) - shown
    print(f"\n{shown} shown, {hidden} hidden (use --all to see them)")
    print("These are screening results, not a medical safety determination.")


if __name__ == "__main__":
    main()

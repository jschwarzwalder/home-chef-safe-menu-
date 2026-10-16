"""Classify a menu JSON file with the screening rules."""
import argparse
import json

from src.rules import classify

HIDDEN_BY_DEFAULT = {"EXCLUDE", "DONT_WASTE_THE_CLICK"}
ORDER = ["ADAPTABLE", "REVIEW", "UNCLASSIFIED", "DONT_WASTE_THE_CLICK", "EXCLUDE"]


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
    results = [(m, classify(m)) for m in meals]

    shown = 0
    for status in ORDER:
        if status in HIDDEN_BY_DEFAULT and not args.all:
            continue
        group = [(m, r) for m, r in results if r["status"] == status]
        if not group:
            continue
        print(f"\n== {status} ({len(group)}) ==")
        for m, r in group:
            shown += 1
            print(f"{m.get('id')}  {m.get('name')}  ({m.get('tier')}, {m.get('servings')} servings)")
            for a in r["adaptations"]:
                print(f"    adapt: {a}")
            if status in HIDDEN_BY_DEFAULT or status == "REVIEW":
                for e in r["evidence"]:
                    print(f"    because: {e[:80]}")

    hidden = len(results) - shown
    print(f"\n{shown} shown, {hidden} hidden (use --all to see them)")
    print("These are screening results, not a medical safety determination.")


if __name__ == "__main__":
    main()
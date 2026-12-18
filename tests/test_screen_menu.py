import json

import pytest

from tools.screen_menu import main, meal_url, menu_slug_from_path

BLACK_GARLIC = "Black Garlic Seasoning (FERMENTED BLACK GARLIC, DEHYDRATED VEGETABLES (GARLIC, RED BELL PEPPERS, PARSLEY), SUGAR, SALT, NATURAL BUTTER FLAVOR (MILK), CITRIC ACID, SILICON DIOXIDE (TO PREVENT CAKING), LEMON OIL)"
CREAM = "Cream Sauce Base (LIGHT CREAM, WATER, FOOD STARCH-MODIFIED (CORN))"


def meal(*ingredients):
    return {"id": "t1", "name": "Test Meal", "ingredients": list(ingredients)}


def run_screen(tmp_path, monkeypatch, capsys, filename, *meals, extra=()):
    path = tmp_path / filename
    path.write_text(json.dumps({"meals": list(meals)}), encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["screen_menu", str(path), *extra])
    main()
    return capsys.readouterr().out


def test_meal_url_is_calendar_link():
    assert meal_url(meal(), "14-dec-2026") == (
        "https://www.homechef.com/account/calendar?mealId=t1&menuSlug=14-dec-2026"
    )


def test_meal_url_without_date_falls_back_to_recipe_url():
    m = meal()
    m["recipe_url"] = "https://www.homechef.com/meals/test-meal"
    assert meal_url(m, None) == "https://www.homechef.com/meals/test-meal"


def test_meal_url_without_date_or_recipe_url_falls_back_to_id():
    assert meal_url(meal(), None) == "t1"


@pytest.mark.parametrize("path, slug", [
    ("data/14-dec-2026-clean.json", "14-dec-2026"),
    ("data\\14-dec-2026-clean.json", "14-dec-2026"),
    ("data/12-oct-2026-culinary-clean.json", "12-oct-2026"),
    ("data/something-else.json", None),
])
def test_menu_slug_from_path(path, slug):
    assert menu_slug_from_path(path) == slug


def test_output_shows_a_link_instead_of_the_id(tmp_path, monkeypatch, capsys):
    out = run_screen(tmp_path, monkeypatch, capsys, "14-dec-2026-clean.json", meal("Chicken", BLACK_GARLIC))
    assert "mealId=t1&menuSlug=14-dec-2026" in out
    assert "t1  Test Meal" not in out


def test_review_reason_is_not_cut_off(tmp_path, monkeypatch, capsys):
    # The old output cut this evidence off at 80 characters, before RED BELL PEPPERS.
    out = run_screen(tmp_path, monkeypatch, capsys, "14-dec-2026-clean.json", meal("Chicken", BLACK_GARLIC))
    assert "== REVIEW (1) ==" in out
    assert "because: Black Garlic Seasoning: bell pepper" in out


def test_dont_waste_the_click_is_hidden_unless_all(tmp_path, monkeypatch, capsys):
    m = meal("Chicken", CREAM)
    out = run_screen(tmp_path, monkeypatch, capsys, "14-dec-2026-clean.json", m)
    assert "mealId=t1" not in out
    assert "1 hidden" in out


def test_all_shows_dont_waste_the_click(tmp_path, monkeypatch, capsys):
    m = meal("Chicken", CREAM)
    out = run_screen(tmp_path, monkeypatch, capsys, "14-dec-2026-clean.json", m, extra=("--all",))
    assert "== DONT_WASTE_THE_CLICK (1) ==" in out
    assert "mealId=t1&menuSlug=14-dec-2026" in out


PESTO = "Basil Pesto (BASIL, CANOLA OIL, GARLIC)"
BBQ = "BBQ Sauce (WATER, SUGAR, VINEGAR)"
MARINARA = "Marinara Sauce (TOMATO PUREE, GARLIC)"
MAYO = "Mayonnaise  (SOYBEAN OIL, WATER, EGGS, VINEGAR, PAPRIKA, NATURAL FLAVOR)"
MASHED = "Mashed Potatoes (COOKED POTATOES (POTATOES, WATER), WHOLE MILK, BLACK PEPPER)"


def named(name, *ingredients):
    m = meal(*ingredients)
    m["name"] = name
    m["id"] = name.replace(" ", "-")
    return m


def test_review_meals_with_fewest_flags_come_first(tmp_path, monkeypatch, capsys):
    three = named("Three Flags", PESTO, BBQ, MARINARA)
    one = named("One Flag", PESTO)
    two = named("Two Flags", PESTO, BBQ)
    out = run_screen(tmp_path, monkeypatch, capsys, "14-dec-2026-clean.json", three, one, two)
    assert out.index("One Flag") < out.index("Two Flags") < out.index("Three Flags")


def test_equal_flags_with_fewer_swaps_come_first(tmp_path, monkeypatch, capsys):
    swaps = named("Needs Swaps", PESTO, MAYO, MASHED)
    clean = named("No Swaps", PESTO)
    out = run_screen(tmp_path, monkeypatch, capsys, "14-dec-2026-clean.json", swaps, clean)
    assert out.index("No Swaps") < out.index("Needs Swaps")


def test_ties_keep_menu_order(tmp_path, monkeypatch, capsys):
    first = named("First Meal", PESTO)
    second = named("Second Meal", BBQ)
    out = run_screen(tmp_path, monkeypatch, capsys, "14-dec-2026-clean.json", first, second)
    assert out.index("First Meal") < out.index("Second Meal")
